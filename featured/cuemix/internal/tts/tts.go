// Package tts 用 Windows 自带的 SAPI 语音引擎离线合成编导提示语音。
//
// 选择 SAPI 而不是在线 TTS 的原因：
//   - 舞台现场经常没有网络，编导口令必须离线可用；
//   - 合成结果是 WAV，可以精确地只送进左声道耳返母线，而浏览器
//     的 speechSynthesis 无法做声道路由。
//
// 通过 -EncodedCommand 传参，避免 PowerShell 的引号与中文编码陷阱。
package tts

import (
	"crypto/sha1"
	"encoding/base64"
	"encoding/hex"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"unicode/utf16"

	"cuemix/internal/audio"
	"cuemix/internal/winexec"
)

// Voice 描述一个可用的系统语音。
type Voice struct {
	Name    string `json:"name"`
	Culture string `json:"culture"`
	Gender  string `json:"gender"`
}

// Request 是一次合成请求。
type Request struct {
	Text       string `json:"text"`
	Voice      string `json:"voice"`
	Rate       int    `json:"rate"` // -10..10
	Volume     int    `json:"volume"`
	SampleRate int    `json:"sampleRate"`
}

// Engine 负责语音合成，并带一层磁盘缓存。
type Engine struct {
	cacheDir string
	mu       sync.Mutex
	person   string // SAPI 人格标识（本机用户名），个人化提示音
}

// NewEngine 创建合成器。cacheDir 为缓存目录。
func NewEngine(cacheDir string) *Engine {
	_ = os.MkdirAll(cacheDir, 0o755)
	return &Engine{cacheDir: cacheDir}
}

// Available 检测当前系统能否使用 SAPI 合成。
func (e *Engine) Available() bool {
	_, err := runPowerShell(voicesScript)
	return err == nil
}

// ListVoices 列出系统已安装的中文优先语音。永远返回空切片而不是 nil，
// 避免 JSON null 传到前端。
func (e *Engine) ListVoices() []Voice {
	out, err := runPowerShell(voicesScript)
	if err != nil {
		return []Voice{}
	}
	voices := []Voice{}
	for _, line := range strings.Split(strings.TrimSpace(out), "\n") {
		line = strings.TrimSpace(line)
		if line == "" {
			continue
		}
		parts := strings.Split(line, "|")
		v := Voice{Name: parts[0]}
		if len(parts) > 1 {
			v.Culture = parts[1]
		}
		if len(parts) > 2 {
			v.Gender = parts[2]
		}
		voices = append(voices, v)
	}
	// 中文语音排在前面，方便编导提示默认选中
	sortVoicesByChinese(voices)
	return voices
}

func sortVoicesByChinese(v []Voice) {
	score := func(x Voice) int {
		if strings.HasPrefix(x.Culture, "zh") {
			return 0
		}
		if strings.HasPrefix(x.Culture, "en") {
			return 2
		}
		return 1
	}
	for i := 1; i < len(v); i++ {
		for j := i; j > 0 && score(v[j]) < score(v[j-1]); j-- {
			v[j], v[j-1] = v[j-1], v[j]
		}
	}
}

// CachePath 返回某个请求对应的缓存文件路径。
func (e *Engine) CachePath(req Request) string {
	h := sha1.Sum([]byte(fmt.Sprintf("%s|%s|%d|%d", req.Text, req.Voice, req.Rate, req.Volume)))
	return filepath.Join(e.cacheDir, "cue_"+hex.EncodeToString(h[:8])+".wav")
}

// Synthesize 合成语音并返回解码后的缓冲。命中缓存时直接读取，延迟 <5ms。
func (e *Engine) Synthesize(req Request) (*audio.Buffer, error) {
	if strings.TrimSpace(req.Text) == "" {
		return nil, fmt.Errorf("提示文本为空")
	}
	if req.Rate < -10 {
		req.Rate = -10
	}
	if req.Rate > 10 {
		req.Rate = 10
	}
	if req.Volume <= 0 {
		req.Volume = 100
	}

	out := e.CachePath(req)
	if _, err := os.Stat(out); err == nil {
		if buf, err := audio.ReadWAV(out); err == nil && buf.Frames() > 0 {
			return e.postProcess(buf, req.SampleRate), nil
		}
	}

	e.mu.Lock()
	defer e.mu.Unlock()

	// 双检：并发请求同一句话时避免重复合成
	if _, err := os.Stat(out); err == nil {
		if buf, err := audio.ReadWAV(out); err == nil && buf.Frames() > 0 {
			return e.postProcess(buf, req.SampleRate), nil
		}
	}

	textFile, err := os.CreateTemp(e.cacheDir, "cue_text_*.txt")
	if err != nil {
		return nil, err
	}
	textPath := textFile.Name()
	// 以 UTF-8 无 BOM 写入；PS 侧显式按 UTF8 读取
	if _, err := textFile.WriteString(req.Text); err != nil {
		textFile.Close()
		os.Remove(textPath)
		return nil, err
	}
	textFile.Close()
	defer os.Remove(textPath)

	script := buildSpeakScript(textPath, out, req.Voice, req.Rate, req.Volume)
	if _, err := runPowerShell(script); err != nil {
		return nil, fmt.Errorf("语音合成失败（系统可能缺少中文语音包）: %w", err)
	}
	if _, err := os.Stat(out); err != nil {
		return nil, fmt.Errorf("语音合成未产出文件")
	}
	buf, err := audio.ReadWAV(out)
	if err != nil {
		return nil, fmt.Errorf("读取合成语音失败: %w", err)
	}
	return e.postProcess(buf, req.SampleRate), nil
}

// postProcess 统一成单声道并重采样到目标采样率，便于直接混入耳返母线。
func (e *Engine) postProcess(buf *audio.Buffer, targetRate int) *audio.Buffer {
	if buf.Channels > 1 {
		buf = buf.ToChannels(1)
	}
	if targetRate > 0 && buf.SampleRate != targetRate {
		buf = audio.Resample(buf, targetRate)
	}
	// 去掉尾部静音，避免提示音之间的间隙被拉长
	trimTrailingSilence(buf, 0.002)
	return buf
}

func trimTrailingSilence(buf *audio.Buffer, threshold float32) {
	n := len(buf.Data)
	i := n - 1
	for i >= 0 {
		v := buf.Data[i]
		if v < 0 {
			v = -v
		}
		if v > threshold {
			break
		}
		i--
	}
	// 保留 30ms 尾巴让收尾自然
	keep := i + 1 + buf.SampleRate*3/100
	if keep < len(buf.Data) {
		buf.Data = buf.Data[:keep]
	}
}

// 列出已安装语音的 PowerShell 脚本。
const voicesScript = `Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.GetInstalledVoices() | ForEach-Object {
  $i = $_.VoiceInfo
  Write-Output ($i.Name + '|' + $i.Culture.Name + '|' + $i.Gender)
}
$s.Dispose()`

func buildSpeakScript(textPath, outPath, voice string, rate, volume int) string {
	esc := func(p string) string { return strings.ReplaceAll(p, "'", "''") }
	var sel strings.Builder
	if strings.TrimSpace(voice) != "" {
		sel.WriteString("try { $s.SelectVoice('" + esc(voice) + "') } catch { }\n")
	}
	return `Add-Type -AssemblyName System.Speech
$ErrorActionPreference = 'Stop'
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = ` + strconv.Itoa(rate) + `
$s.Volume = ` + strconv.Itoa(volume) + `
` + sel.String() + `$text = [IO.File]::ReadAllText('` + esc(textPath) + `', [Text.Encoding]::UTF8)
$s.SetOutputToWaveFile('` + esc(outPath) + `')
$s.Speak($text)
$s.Dispose()
Write-Output 'OK'`
}

// runPowerShell 用 Windows PowerShell 5.1 执行脚本。
// 走 -EncodedCommand（UTF-16LE + Base64），彻底规避引号与中文乱码问题。
func runPowerShell(script string) (string, error) {
	encoded := encodeCommand(script)
	// winexec：GUI 进程里调用 powershell.exe 必须隐藏窗口，否则黑框闪烁
	cmd := winexec.Command("powershell.exe",
		"-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
		"-EncodedCommand", encoded,
	)
	var stdout, stderr strings.Builder
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		msg := strings.TrimSpace(stderr.String())
		if msg == "" {
			msg = strings.TrimSpace(stdout.String())
		}
		if len(msg) > 300 {
			msg = msg[:300]
		}
		return stdout.String(), fmt.Errorf("%v: %s", err, msg)
	}
	return stdout.String(), nil
}

func encodeCommand(script string) string {
	u := utf16.Encode([]rune(script))
	b := make([]byte, 0, len(u)*2)
	for _, r := range u {
		b = append(b, byte(r), byte(r>>8))
	}
	return base64.StdEncoding.EncodeToString(b)
}

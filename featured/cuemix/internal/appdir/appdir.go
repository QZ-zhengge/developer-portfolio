// Package appdir 负责应用的数据目录自举与配置持久化。
//
// 需求要求「运行后同步创建一个文件夹」，因此 Bootstrap 在 main 里
// 最先被调用：它会在 exe 同目录建立 CueMixData 工作区并返回全部子路径。
// 若 exe 所在目录不可写（例如装在 Program Files），自动降级到
// %LOCALAPPDATA%\CueMix 并把降级原因带回给界面提示。
package appdir

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"time"
)

// DirName 是默认的数据文件夹名。
const DirName = "CueMixData"

// Paths 汇总所有工作目录。
type Paths struct {
	Root      string `json:"root"`
	Media     string `json:"media"`    // 播放与分离用的工作音频
	Output    string `json:"output"`   // 导出成品
	Projects  string `json:"projects"` // 编导提示表 / 工程文件
	Cache     string `json:"cache"`    // 解码中间产物、SAPI 临时文件
	Webview   string `json:"webview"`  // WebView2 用户数据，集中收纳避免生成到别处
	Logs      string `json:"logs"`
	Fallback  bool   `json:"fallback"`  // true 表示没能写在 exe 同目录
	RootCause string `json:"rootCause"` // 降级原因
}

// Bootstrap 建立（或复用）数据目录。这是程序启动的第一件事。
func Bootstrap(exePath string) (*Paths, error) {
	exeDir := filepath.Dir(exePath)
	root := filepath.Join(exeDir, DirName)

	p := &Paths{Root: root}
	if err := p.ensure(); err != nil {
		// 回落到用户目录，保证程序永远能用
		base, lerr := os.UserCacheDir()
		if lerr != nil {
			return nil, fmt.Errorf("创建数据目录失败(%v)，且无法获取用户目录(%v)", err, lerr)
		}
		root = filepath.Join(base, "CueMix", DirName)
		p = &Paths{Root: root, Fallback: true, RootCause: err.Error()}
		if err := p.ensure(); err != nil {
			return nil, fmt.Errorf("回落目录依然不可写: %w", err)
		}
	}
	return p, nil
}

func (p *Paths) ensure() error {
	subs := []struct {
		field *string
		name  string
	}{
		{&p.Media, "media"},
		{&p.Output, "output"},
		{&p.Projects, "projects"},
		{&p.Cache, "cache"},
		{&p.Webview, "webview"},
		{&p.Logs, "logs"},
	}
	for _, s := range subs {
		*s.field = filepath.Join(p.Root, s.name)
		if err := os.MkdirAll(*s.field, 0o755); err != nil {
			return err
		}
	}
	// 写权限探测：某些目录能创建子目录但无法写文件（只读挂载等）
	probe := filepath.Join(p.Root, ".write_test")
	if err := os.WriteFile(probe, []byte("ok"), 0o644); err != nil {
		return err
	}
	_ = os.Remove(probe)

	readme := filepath.Join(p.Root, "说明.txt")
	if _, err := os.Stat(readme); os.IsNotExist(err) {
		_ = os.WriteFile(readme, []byte(readmeText), 0o644)
	}
	return nil
}

const readmeText = `CueMix 数据目录
================

media/     正在处理的音频（导入的原曲、分离出的伴奏与人声、节拍器）
output/    导出的成品（双声道 WAV、MP3 等）
projects/  编导提示表与工程文件（.cuemix.json）
cache/     解码与语音合成产生的中间文件，可随时清空
logs/      运行日志
webview/   WebView2 用户数据（浏览器内核缓存）

目录结构说明：
  左声道 = 耳返母线（麦克风人声 + 节拍器 + 编导提示 + 人声参考）
  右声道 = 伴奏（人声剥离后的配乐）

删除整个 CueMixData 目录即可彻底重置本工具。
`

// ---------------------------------------------------------------
// 配置
// ---------------------------------------------------------------

// Config 是持久化到 config.json 的用户设置。
type Config struct {
	Version int `json:"version"`

	// 输出设备
	OutputDeviceID string `json:"outputDeviceId"` // WebView2 的 deviceId，"default" 表示系统默认
	OutputDevice   string `json:"outputDevice"`   // 记录人类可读名字，设备拔出时可以提示

	// 单声道设备的降级策略: instrumental | iem | downmix
	MonoPolicy string `json:"monoPolicy"`

	// 分离引擎: dsp-stft | dsp-fast | demucs | spleeter | custom | http
	Engine string `json:"engine"`

	// 内置引擎的剥离强度 0.5 - 1.0
	SepStrength float64 `json:"sepStrength"`

	// 外挂 AI 后端配置
	PythonPath   string `json:"pythonPath"`
	DemucsModel  string `json:"demucsModel"`
	CustomCmd    string `json:"customCmd"`    // 支持 {in} {out} {name} 占位符
	HTTPEndpoint string `json:"httpEndpoint"` // 形如 https://host/separate

	// 外部工具
	FFmpegPath string `json:"ffmpegPath"`

	// 音频
	SampleRate       int     `json:"sampleRate"`
	ExportBitDepth   int     `json:"exportBitDepth"`
	MasterGain       float64 `json:"masterGain"`
	InstGain         float64 `json:"instGain"`
	MicGain          float64 `json:"micGain"`
	ClickGain        float64 `json:"clickGain"`
	CueGain          float64 `json:"cueGain"`
	VocalMonitorGain float64 `json:"vocalMonitorGain"`

	// 耳返开关
	EnableMic     bool `json:"enableMic"`
	EnableClick   bool `json:"enableClick"`
	EnableCue     bool `json:"enableCue"`
	EnableVocal   bool `json:"enableVocal"`
	MicDirectOnly bool `json:"micDirectOnly"` // 仅直通不做处理，追求最低延迟

	// 节拍器
	BPM         float64 `json:"bpm"`
	BeatsPerBar int     `json:"beatsPerBar"`
	Subdivision int     `json:"subdivision"`
	AccentFirst bool    `json:"accentFirst"`

	// 语音合成（编导提示）
	VoiceName string `json:"voiceName"`
	VoiceRate int    `json:"voiceRate"` // -10..10，对应 SAPI 语速

	// 兼容性
	AllowMonoSilence bool `json:"allowMonoSilence"` // 单声道设备下允许继续（否则只提示）

	// 渲染兜底：个别显卡驱动下 WebView2 硬件合成会输出黑屏，
	// 打开后改用软件渲染。正常情况下不要开。
	DisableGPU bool `json:"disableGpu"`
}

// DefaultConfig 返回一份可直接用的默认配置。
func DefaultConfig() *Config {
	return &Config{
		Version:          1,
		OutputDeviceID:   "default",
		MonoPolicy:       "instrumental",
		Engine:           "dsp-stft",
		SepStrength:      0.92,
		DemucsModel:      "htdemucs",
		SampleRate:       44100,
		ExportBitDepth:   16,
		MasterGain:       0.85,
		InstGain:         0.9,
		MicGain:          0.8,
		ClickGain:        0.45,
		CueGain:          0.9,
		VocalMonitorGain: 0.6,
		EnableMic:        true,
		EnableClick:      true,
		EnableCue:        true,
		EnableVocal:      false,
		MicDirectOnly:    true,
		BPM:              100,
		BeatsPerBar:      4,
		Subdivision:      1,
		AccentFirst:      true,
		VoiceRate:        0,
	}
}

// ConfigPath 返回配置文件路径。
func (p *Paths) ConfigPath() string { return filepath.Join(p.Root, "config.json") }

// Load 读取配置，文件不存在或损坏时回落到默认值（不覆盖坏文件，便于排查）。
func LoadConfig(p *Paths) *Config {
	cfg := DefaultConfig()
	data, err := os.ReadFile(p.ConfigPath())
	if err != nil {
		return cfg
	}
	var loaded Config
	if err := json.Unmarshal(data, &loaded); err != nil {
		// 备份坏文件后使用默认值
		_ = os.WriteFile(p.ConfigPath()+".bad-"+time.Now().Format("20060102-150405"), data, 0o644)
		return cfg
	}
	mergeDefaults(&loaded, cfg)
	return &loaded
}

// Save 落盘配置。写成临时文件再改名，避免断电写坏配置。
func (c *Config) Save(p *Paths) error {
	data, err := json.MarshalIndent(c, "", "  ")
	if err != nil {
		return err
	}
	tmp := p.ConfigPath() + ".tmp"
	if err := os.WriteFile(tmp, data, 0o644); err != nil {
		return err
	}
	return os.Rename(tmp, p.ConfigPath())
}

// 补齐缺失字段，同时把非法值拉回合法区间。
func mergeDefaults(c *Config, d *Config) {
	if c.Version == 0 {
		c.Version = d.Version
	}
	if c.MonoPolicy == "" {
		c.MonoPolicy = d.MonoPolicy
	}
	if c.Engine == "" {
		c.Engine = d.Engine
	}
	if c.SepStrength <= 0 {
		c.SepStrength = d.SepStrength
	}
	if c.SampleRate <= 0 {
		c.SampleRate = d.SampleRate
	}
	if c.BPM <= 0 {
		c.BPM = d.BPM
	}
	if c.BeatsPerBar <= 0 {
		c.BeatsPerBar = d.BeatsPerBar
	}
	if c.Subdivision <= 0 {
		c.Subdivision = d.Subdivision
	}
	if c.DemucsModel == "" {
		c.DemucsModel = d.DemucsModel
	}
}

// SampleRate2 占位字段，保留未来扩展（多采样率导出）。当前恒为 0。
func (c *Config) SampleRate2() int { return 0 }

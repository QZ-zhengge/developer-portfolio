package audio

import (
	"bytes"
	"encoding/binary"
	"fmt"
	"io"
	"math"
	"os"
	"os/exec"

	"github.com/hajimehoshi/go-mp3"
	"github.com/jfreymuth/oggvorbis"
	"github.com/mewkiz/flac"

	"cuemix/internal/winexec"
)

// 内置纯 Go 解码器封装。统一产出 float32 交错 Buffer。
// 这几个库都是纯 Go 实现，保证 CGO_ENABLED=0 下依然能编出单 exe。

func decodeMP3(path string) (*Buffer, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	dec, err := mp3.NewDecoder(f)
	if err != nil {
		return nil, fmt.Errorf("MP3 解码器初始化失败: %w", err)
	}
	rate := dec.SampleRate()
	if rate == 0 {
		rate = 44100
	}
	// go-mp3 固定输出 16bit 小端、双声道交错 PCM（单声道源会被铺成两声道）
	const ch = 2

	raw, err := io.ReadAll(dec)
	if err != nil && err != io.EOF {
		return nil, fmt.Errorf("MP3 解码失败: %w", err)
	}
	n := len(raw) / 2
	buf := &Buffer{SampleRate: rate, Channels: ch, Data: make([]float32, n)}
	for i := 0; i < n; i++ {
		buf.Data[i] = float32(int16(binary.LittleEndian.Uint16(raw[i*2:]))) / 32768.0
	}
	if rem := len(buf.Data) % buf.Channels; rem != 0 {
		buf.Data = buf.Data[:len(buf.Data)-rem]
	}
	return buf, nil
}

func decodeFLAC(path string) (*Buffer, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	stream, err := flac.New(f)
	if err != nil {
		return nil, fmt.Errorf("FLAC 解析失败: %w", err)
	}
	info := stream.Info
	if info == nil {
		return nil, fmt.Errorf("FLAC 缺少流信息")
	}
	rate := int(info.SampleRate)
	ch := int(info.NChannels)
	bits := int(info.BitsPerSample)
	if rate == 0 {
		rate = 44100
	}
	if ch <= 0 {
		ch = 2
	}
	if bits <= 0 || bits > 32 {
		bits = 16
	}
	scale := float64(int64(1) << uint(bits-1))

	var data []float32
	for {
		fr, err := stream.ParseNext()
		if err != nil {
			if err == io.EOF {
				break
			}
			return nil, fmt.Errorf("FLAC 帧解析失败: %w", err)
		}
		subs := fr.Subframes
		n := 0
		if len(subs) > 0 {
			n = len(subs[0].Samples)
			if n == 0 {
				n = subs[0].NSamples
			}
		}
		for i := 0; i < n; i++ {
			for c := 0; c < ch; c++ {
				if c < len(subs) && i < len(subs[c].Samples) {
					data = append(data, float32(float64(subs[c].Samples[i])/scale))
				} else {
					data = append(data, 0)
				}
			}
		}
	}
	return &Buffer{SampleRate: rate, Channels: ch, Data: data}, nil
}

func decodeOggVorbis(path string) (*Buffer, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	r, err := oggvorbis.NewReader(f)
	if err != nil {
		return nil, fmt.Errorf("OGG/Vorbis 解析失败: %w", err)
	}
	rate := r.SampleRate()
	ch := r.Channels()
	if rate == 0 {
		rate = 44100
	}
	if ch <= 0 {
		ch = 2
	}

	var data []float32
	const blockFrames = 4096
	// Read 接受并返回「交错采样点」数量，因此缓冲必须是声道数的整数倍
	scratch := make([]float32, blockFrames*ch)
	for {
		n, err := r.Read(scratch)
		if n > 0 {
			data = append(data, scratch[:n]...)
		}
		if err != nil {
			if err == io.EOF {
				break
			}
			return nil, fmt.Errorf("Vorbis 解码失败: %w", err)
		}
		if n == 0 {
			break
		}
	}
	if rem := len(data) % ch; rem != 0 {
		data = data[:len(data)-rem]
	}
	return &Buffer{SampleRate: rate, Channels: ch, Data: data}, nil
}

func maxInt(a, b int) int {
	if a > b {
		return a
	}
	return b
}

func float32frombits(u uint32) float32 { return math.Float32frombits(u) }

// runFFmpeg 执行 ffmpeg 并返回 stdout，stderr 用于错误信息。
func runFFmpeg(ffmpegPath string, args ...string) ([]byte, error) {
	cmd := winexec.Command(ffmpegPath, args...)
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		msg := stderr.String()
		if len(msg) > 400 {
			msg = msg[:400]
		}
		return stdout.Bytes(), fmt.Errorf("%v: %s", err, msg)
	}
	return stdout.Bytes(), nil
}

// ProbeFFmpeg 检测给定路径是否为可用的 ffmpeg。
func ProbeFFmpeg(path string) bool {
	if path == "" {
		return false
	}
	if _, err := os.Stat(path); err != nil {
		return false
	}
	out, err := runFFmpeg(path, "-version")
	if err != nil {
		return false
	}
	return bytes.Contains(out, []byte("ffmpeg version"))
}

// FindFFmpeg 在常见位置和 PATH 中寻找 ffmpeg。
func FindFFmpeg() string {
	// LookPath 只搜 PATH 不创建进程，不会弹窗口
	if p, err := exec.LookPath("ffmpeg"); err == nil {
		return p
	}
	for _, c := range []string{
		`C:\ffmpeg\bin\ffmpeg.exe`,
		`C:\Program Files\ffmpeg\bin\ffmpeg.exe`,
		`C:\ProgramData\chocolatey\bin\ffmpeg.exe`,
	} {
		if ProbeFFmpeg(c) {
			return c
		}
	}
	return ""
}

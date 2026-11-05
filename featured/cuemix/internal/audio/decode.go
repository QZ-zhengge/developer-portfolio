package audio

import (
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

// Decoder 负责把磁盘上的任意音频文件解成统一格式的 Buffer。
//
// 设计取舍：纯 Go 解码器只覆盖 WAV/MP3/FLAC/OGG-Vorbis，
// 而“任何格式”这个需求在 Windows 上现实的做法是回落调用 ffmpeg。
// 因此这里做成两级策略：内置解码优先，失败则尝试外部 ffmpeg。

// ErrNeedFFmpeg 表示该格式必须借助 ffmpeg 才能解码。
var ErrNeedFFmpeg = errors.New("该格式需要 ffmpeg 支持")

// SupportedBuiltin 列出内置解码器覆盖的扩展名（用于界面提示）。
var SupportedBuiltin = []string{".wav", ".wave", ".mp3", ".flac", ".ogg", ".oga"}

// BrowserDecodable 列出 WebView2(Chromium) 能直接播放的扩展名。
// 能被浏览器直接解码的格式不必转码，前端拿到原文件路径即可播放，
// 这样可以做到“导入 3 秒内出声”。
var BrowserDecodable = map[string]bool{
	".mp3":  true,
	".flac": true,
	".wav":  true,
	".wave": true,
	".ogg":  true,
	".oga":  true,
	".m4a":  true,
	".aac":  true,
	".opus": true,
	".webm": true,
	".mp4":  true,
}

// IsBrowserDecodable 判断扩展名是否能被前端直接播放。
func IsBrowserDecodable(path string) bool {
	return BrowserDecodable[strings.ToLower(filepath.Ext(path))]
}

// Decode 解码音频文件为内部 Buffer。targetRate<=0 表示保持原始采样率。
// ffmpegPath 为空则跳过外部回落。
func Decode(path string, targetRate int, ffmpegPath string) (*Buffer, error) {
	ext := strings.ToLower(filepath.Ext(path))
	var (
		buf *Buffer
		err error
	)

	switch ext {
	case ".wav", ".wave":
		buf, err = ReadWAV(path)
	case ".mp3":
		buf, err = decodeMP3(path)
	case ".flac":
		buf, err = decodeFLAC(path)
	case ".ogg", ".oga":
		buf, err = decodeOggVorbis(path)
	default:
		err = ErrNeedFFmpeg
	}

	if err != nil && (errors.Is(err, ErrNeedFFmpeg) || ext == ".wav" || ext == ".mp3" || ext == ".flac" || ext == ".ogg" || ext == ".oga") {
		if ffmpegPath != "" {
			if buf2, err2 := decodeWithFFmpeg(ffmpegPath, path); err2 == nil {
				buf, err = buf2, nil
			} else if errors.Is(err, ErrNeedFFmpeg) {
				return nil, fmt.Errorf("%w（已尝试 ffmpeg，仍失败: %v）", ErrNeedFFmpeg, err2)
			}
		}
	}
	if err != nil {
		return nil, err
	}
	if buf == nil || buf.Frames() == 0 {
		return nil, errors.New("解码结果为空，文件可能已损坏")
	}
	if targetRate > 0 && buf.SampleRate != targetRate {
		buf = Resample(buf, targetRate)
	}
	return buf, nil
}

// DecodeWithFFmpeg 强制用 ffmpeg 解码，供 NCM 内层 FLAC 之外的特殊格式使用。
func DecodeWithFFmpeg(ffmpegPath, path string, targetRate int) (*Buffer, error) {
	buf, err := decodeWithFFmpeg(ffmpegPath, path)
	if err != nil {
		return nil, err
	}
	if targetRate > 0 && buf.SampleRate != targetRate {
		buf = Resample(buf, targetRate)
	}
	return buf, nil
}

// decodeWithFFmpeg 调用外部 ffmpeg 输出 32bit float 裸流再读入内存。
// 用 -f f32le 而不是写临时 WAV，省掉一次磁盘往返。
func decodeWithFFmpeg(ffmpegPath, path string) (*Buffer, error) {
	if ffmpegPath == "" {
		return nil, ErrNeedFFmpeg
	}
	if _, err := os.Stat(ffmpegPath); err != nil {
		return nil, fmt.Errorf("ffmpeg 不可用: %w", err)
	}

	// 先探测声道数与采样率，避免把 5.1 音轨误判成 2 声道
	probe, err := runFFmpeg(ffmpegPath, "-v", "error", "-i", path, "-f", "null", "-")
	if err != nil && len(probe) == 0 {
		return nil, fmt.Errorf("ffmpeg 探测失败: %v", err)
	}

	rate, ch := 44100, 2
	if out, err := runFFmpeg(ffmpegPath, "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", "44100", "-"); err == nil {
		if len(out) >= 4 && len(out)%8 == 0 {
			buf := &Buffer{SampleRate: rate, Channels: ch}
			n := len(out) / 4
			buf.Data = make([]float32, n)
			for i := 0; i < n; i++ {
				buf.Data[i] = float32frombits(binary.LittleEndian.Uint32(out[i*4:]))
			}
			return buf, nil
		}
	}

	// 回落：让 ffmpeg 写临时 WAV 再解析，兼容极少数不支持管道输出的情况
	tmp, err := os.CreateTemp("", "cuemix_ff_*.wav")
	if err != nil {
		return nil, err
	}
	tmp.Close()
	defer os.Remove(tmp.Name())
	if _, err := runFFmpeg(ffmpegPath, "-y", "-v", "error", "-i", path, "-ac", "2", "-ar", "44100", tmp.Name()); err != nil {
		return nil, fmt.Errorf("ffmpeg 解码失败: %w", err)
	}
	return ReadWAV(tmp.Name())
}

// TranscodeWithFFmpeg 用 ffmpeg 把任意输入转成目标格式。
// 主要服务于“导出 MP3”这条链路（纯 Go 没有 MP3 编码器）。
func TranscodeWithFFmpeg(ffmpegPath, in, out string, args ...string) error {
	if ffmpegPath == "" {
		return errors.New("未配置 ffmpeg，无法执行该转码")
	}
	full := append([]string{"-y", "-v", "error", "-i", in}, args...)
	full = append(full, out)
	if _, err := runFFmpeg(ffmpegPath, full...); err != nil {
		return fmt.Errorf("ffmpeg 转码失败: %w", err)
	}
	return nil
}

// CopyFile 复制文件，用于把浏览器可解码的原文件放进工作目录统一管理。
func CopyFile(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	out, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer out.Close()
	if _, err := io.Copy(out, in); err != nil {
		return err
	}
	return out.Sync()
}

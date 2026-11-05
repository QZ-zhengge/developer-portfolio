package ncm

import (
	"bytes"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"unicode/utf16"
)

// Export 把解密结果写成目标格式。
//
// format 支持:
//
//	"mp3"  内层是 mp3 时直接落盘（无损、秒级、不重新编码）；内层是 flac 时按需调用 ffmpeg
//	"flac" 内层是 flac 时直接落盘
//	"wav"  解码后写 16bit WAV（纯 Go，无需任何外部程序）
//	"orig" 原样导出内层音频流
//
// writeTags 为 true 时会写入 ID3v2.3 标签（标题/艺术家/专辑/内嵌封面）。
// 返回实际写出的文件路径。
func (f *File) Export(outDir, baseName, format string, writeTags bool, ffmpegPath string, decodeToWAV func(audio []byte, ext string) error) (string, error) {
	if err := os.MkdirAll(outDir, 0o755); err != nil {
		return "", err
	}
	format = strings.ToLower(format)
	if format == "" {
		format = f.Format
	}

	switch format {
	case "orig":
		format = f.Format
	}

	dst := filepath.Join(outDir, baseName+"."+format)

	switch format {
	case "mp3":
		if f.Format == "mp3" {
			data := f.Audio
			if writeTags {
				data = BuildID3v2(f, data)
			}
			return dst, os.WriteFile(dst, data, 0o644)
		}
		// 内层不是 mp3（flac / ogg / m4a / aac），需要真正编码
		if ffmpegPath == "" {
			return "", fmt.Errorf("内层为 %s 音源，转 MP3 需要 ffmpeg；请在设置里指定 ffmpeg 路径，或改存为 .%s",
				strings.ToUpper(f.Format), f.Format)
		}
		tmp, err := os.CreateTemp("", "cuemix_ncm_*."+f.Format)
		if err != nil {
			return "", err
		}
		tmp.Close()
		defer os.Remove(tmp.Name())
		if err := os.WriteFile(tmp.Name(), f.Audio, 0o644); err != nil {
			return "", err
		}
		// 先让 ffmpeg 产出 mp3，再补标签
		tmpMP3 := dst + ".tmp.mp3"
		if err := runFFmpegFile(ffmpegPath, tmp.Name(), tmpMP3); err != nil {
			return "", err
		}
		raw, err := os.ReadFile(tmpMP3)
		if err != nil {
			return "", err
		}
		os.Remove(tmpMP3)
		if writeTags {
			raw = BuildID3v2(f, raw)
		}
		return dst, os.WriteFile(dst, raw, 0o644)

	case "flac":
		if f.Format != "flac" {
			if ffmpegPath == "" {
				return "", fmt.Errorf("内层为 %s，转 FLAC 需要 ffmpeg（重编码不会增加音质）", strings.ToUpper(f.Format))
			}
			tmp, err := os.CreateTemp("", "cuemix_ncm_*."+f.Format)
			if err != nil {
				return "", err
			}
			tmp.Close()
			defer os.Remove(tmp.Name())
			if err := os.WriteFile(tmp.Name(), f.Audio, 0o644); err != nil {
				return "", err
			}
			if err := runFFmpegFile(ffmpegPath, tmp.Name(), dst); err != nil {
				return "", err
			}
			return dst, nil
		}
		return dst, os.WriteFile(dst, f.Audio, 0o644)

	case "wav":
		if decodeToWAV == nil {
			return "", fmt.Errorf("内部错误：缺少 WAV 导出回调")
		}
		if err := decodeToWAV(f.Audio, f.Format); err != nil {
			return "", err
		}
		return dst, nil

	default:
		return "", fmt.Errorf("不支持的导出格式: %s", format)
	}
}

// SaveCover 把内嵌封面导出为图片文件，返回路径（无封面返回空字符串）。
func (f *File) SaveCover(outDir, baseName string) (string, error) {
	if len(f.Cover) == 0 {
		return "", nil
	}
	if err := os.MkdirAll(outDir, 0o755); err != nil {
		return "", err
	}
	ext := ".jpg"
	switch f.CoverMIME {
	case "image/png":
		ext = ".png"
	case "image/webp":
		ext = ".webp"
	}
	p := filepath.Join(outDir, baseName+ext)
	return p, os.WriteFile(p, f.Cover, 0o644)
}

// ---------------------------------------------------------------
// ID3v2.3 标签写入
// ---------------------------------------------------------------

// BuildID3v2 在 MP3 数据前插入 ID3v2.3 标签。
// 若原数据已带 ID3v2 标签会先剥离，避免出现双重标签导致播放器读到旧信息。
func BuildID3v2(f *File, mp3 []byte) []byte {
	body := stripID3v2(mp3)

	var frames bytes.Buffer
	title, artist, album := "", "", ""
	if f.Meta != nil {
		title = f.Meta.MusicName
		artist = f.Meta.ArtistNames()
		album = f.Meta.Album
	}
	if title != "" {
		frames.Write(textFrame("TIT2", title))
	}
	if artist != "" {
		frames.Write(textFrame("TPE1", artist))
	}
	if album != "" {
		frames.Write(textFrame("TALB", album))
	}
	frames.Write(textFrame("TSSE", "CueMix ncm export"))
	if len(f.Cover) > 0 {
		frames.Write(apicFrame(f.Cover, f.CoverMIME))
	}

	if frames.Len() == 0 {
		return body
	}

	var out bytes.Buffer
	out.WriteString("ID3")
	out.WriteByte(0x03) // 主版本 3 -> ID3v2.3
	out.WriteByte(0x00) // 修订号
	out.WriteByte(0x00) // 标志位
	size := frames.Len()
	out.Write([]byte{
		byte(size>>21) & 0x7F,
		byte(size>>14) & 0x7F,
		byte(size>>7) & 0x7F,
		byte(size) & 0x7F,
	}) // synchsafe 长度
	out.Write(frames.Bytes())
	out.Write(body)
	return out.Bytes()
}

// 文本帧使用 UTF-16LE + BOM（编码字节 0x01），这是 ID3v2.3 下兼容性最好的方案。
func textFrame(id, text string) []byte {
	enc := utf16.Encode([]rune(text))
	payload := make([]byte, 0, 3+len(enc)*2)
	payload = append(payload, 0x01) // 编码: UTF-16 with BOM
	payload = append(payload, 0xFF, 0xFE)
	for _, u := range enc {
		payload = append(payload, byte(u), byte(u>>8))
	}

	var buf bytes.Buffer
	buf.WriteString(id)
	hdr := make([]byte, 4)
	binary.BigEndian.PutUint32(hdr, uint32(len(payload)))
	buf.Write(hdr)
	buf.Write([]byte{0x00, 0x00}) // 帧标志
	buf.Write(payload)
	return buf.Bytes()
}

func apicFrame(img []byte, mime string) []byte {
	if mime == "" {
		mime = "image/jpeg"
	}
	var payload bytes.Buffer
	payload.WriteByte(0x00) // 编码: ISO-8859-1
	payload.WriteString(mime)
	payload.WriteByte(0x00)
	payload.WriteByte(0x03) // 图片类型: 封面
	payload.WriteByte(0x00) // 描述为空
	payload.Write(img)

	var buf bytes.Buffer
	buf.WriteString("APIC")
	hdr := make([]byte, 4)
	binary.BigEndian.PutUint32(hdr, uint32(payload.Len()))
	buf.Write(hdr)
	buf.Write([]byte{0x00, 0x00})
	buf.Write(payload.Bytes())
	return buf.Bytes()
}

// stripID3v2 去掉已有的 ID3v2 头。
func stripID3v2(data []byte) []byte {
	if len(data) < 10 || !bytes.Equal(data[0:3], []byte("ID3")) {
		return data
	}
	size := int(data[6]&0x7F)<<21 | int(data[7]&0x7F)<<14 | int(data[8]&0x7F)<<7 | int(data[9]&0x7F)
	total := 10 + size
	if total >= len(data) {
		return data
	}
	return data[total:]
}

func runFFmpegFile(ffmpegPath, in, out string) error {
	// 交给 audio 包执行会引入循环依赖，这里直接调用
	return execFFmpeg(ffmpegPath, in, out)
}

// jsonUnmarshalLoose 容忍元数据里可能混入的尾随字节。
func jsonUnmarshalLoose(data []byte, v interface{}) error {
	if i := bytes.LastIndexByte(data, '}'); i >= 0 && i+1 < len(data) {
		data = data[:i+1]
	}
	return json.Unmarshal(data, v)
}

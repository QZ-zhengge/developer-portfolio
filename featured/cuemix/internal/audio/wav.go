package audio

import (
	"bytes"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
)

// WAV 读写实现。刻意手写而不是引入第三方库，原因:
//   - 需要支持 WAVE_FORMAT_EXTENSIBLE(0xFFFE) 与 24bit PCM，歌库来源很杂；
//   - 需要精确控制 16bit / float32 两种导出格式，方便交付给其他 DAW。

const (
	wavFormatPCM        = 0x0001
	wavFormatFloat      = 0x0003
	wavFormatExtensible = 0xFFFE
)

// ReadWAV 解析 WAV 文件。支持 PCM 8/16/24/32-bit 与 IEEE float 32/64-bit。
func ReadWAV(path string) (*Buffer, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	fi, err := f.Stat()
	if err != nil {
		return nil, err
	}
	return decodeWAV(io.NewSectionReader(f, 0, fi.Size()))
}

// ReadWAVBytes 从内存读取 WAV，用于处理 SAPI 生成在缓存目录的语音片段。
func ReadWAVBytes(data []byte) (*Buffer, error) {
	return decodeWAV(bytes.NewReader(data))
}

func decodeWAV(r io.ReaderAt) (*Buffer, error) {
	// RIFF header
	head := make([]byte, 12)
	if _, err := r.ReadAt(head, 0); err != nil {
		return nil, fmt.Errorf("读取 WAV 头失败: %w", err)
	}
	if string(head[0:4]) != "RIFF" || string(head[8:12]) != "WAVE" {
		return nil, errors.New("不是合法的 WAV 文件（缺少 RIFF/WAVE 标识）")
	}

	var (
		fmtFound  bool
		formatTag uint16
		channels  uint16
		sampleRt  uint32
		bitsPer   uint16
		dataOff   int64 = -1
		dataLen   int64
	)

	offset := int64(12)
	for offset+8 <= headerSize(r) {
		hdr := make([]byte, 8)
		if _, err := r.ReadAt(hdr, offset); err != nil {
			break
		}
		id := string(hdr[0:4])
		size := int64(binary.LittleEndian.Uint32(hdr[4:8]))
		body := offset + 8
		if size < 0 {
			break
		}

		switch id {
		case "fmt ":
			buf := make([]byte, size)
			if _, err := r.ReadAt(buf, body); err != nil {
				return nil, fmt.Errorf("读取 fmt 块失败: %w", err)
			}
			if len(buf) < 16 {
				return nil, errors.New("fmt 块长度异常")
			}
			formatTag = binary.LittleEndian.Uint16(buf[0:2])
			channels = binary.LittleEndian.Uint16(buf[2:4])
			sampleRt = binary.LittleEndian.Uint32(buf[4:8])
			bitsPer = binary.LittleEndian.Uint16(buf[14:16])
			if formatTag == wavFormatExtensible && len(buf) >= 26 {
				// WAVE_FORMAT_EXTENSIBLE: 真实的 format tag 藏在 SubFormat 的前两字节
				formatTag = binary.LittleEndian.Uint16(buf[24:26])
			}
			fmtFound = true
		case "data":
			dataOff = body
			dataLen = size
		}
		offset = body + size
		if size%2 == 1 { // RIFF 规定块按偶数字节对齐
			offset++
		}
	}

	if !fmtFound {
		return nil, errors.New("WAV 缺少 fmt 块")
	}
	if dataOff < 0 {
		return nil, errors.New("WAV 缺少 data 块")
	}
	if channels == 0 || sampleRt == 0 {
		return nil, errors.New("WAV 声道数或采样率非法")
	}
	if dataOff+dataLen > headerSize(r) {
		dataLen = headerSize(r) - dataOff
	}
	if dataLen <= 0 {
		return dataLen0(dataLen, sampleRt, channels)
	}

	raw := make([]byte, dataLen)
	if _, err := r.ReadAt(raw, dataOff); err != nil && err != io.EOF {
		return nil, fmt.Errorf("读取 data 块失败: %w", err)
	}

	buf := &Buffer{SampleRate: int(sampleRt), Channels: int(channels)}
	switch {
	case formatTag == wavFormatFloat && bitsPer == 32:
		n := len(raw) / 4
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			buf.Data[i] = math.Float32frombits(binary.LittleEndian.Uint32(raw[i*4:]))
		}
	case formatTag == wavFormatFloat && bitsPer == 64:
		n := len(raw) / 8
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			buf.Data[i] = float32(math.Float64frombits(binary.LittleEndian.Uint64(raw[i*8:])))
		}
	case formatTag == wavFormatPCM && bitsPer == 16:
		n := len(raw) / 2
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			buf.Data[i] = float32(int16(binary.LittleEndian.Uint16(raw[i*2:]))) / 32768.0
		}
	case formatTag == wavFormatPCM && bitsPer == 24:
		n := len(raw) / 3
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			u := uint32(raw[i*3]) | uint32(raw[i*3+1])<<8 | uint32(raw[i*3+2])<<16
			v := int32(u << 8)
			buf.Data[i] = float32(v>>8) / 8388608.0
		}
	case formatTag == wavFormatPCM && bitsPer == 32:
		n := len(raw) / 4
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			buf.Data[i] = float32(int32(binary.LittleEndian.Uint32(raw[i*4:]))) / 2147483648.0
		}
	case formatTag == wavFormatPCM && bitsPer == 8:
		n := len(raw)
		buf.Data = make([]float32, n)
		for i := 0; i < n; i++ {
			// 8bit WAV 是无符号的，中心点 128
			buf.Data[i] = (float32(raw[i]) - 128) / 128.0
		}
	default:
		return nil, fmt.Errorf("暂不支持的 WAV 编码: format=%d bits=%d", formatTag, bitsPer)
	}

	// 裁掉可能存在的半帧尾巴
	if rem := len(buf.Data) % buf.Channels; rem != 0 {
		buf.Data = buf.Data[:len(buf.Data)-rem]
	}
	return buf, nil
}

func dataLen0(dataLen int64, sampleRt uint32, channels uint16) (*Buffer, error) {
	if dataLen == 0 {
		return &Buffer{SampleRate: int(sampleRt), Channels: int(channels)}, nil
	}
	return nil, errors.New("WAV data 块长度为负")
}

// WriteWAV16 写出 16bit PCM WAV。用于交付给播放器/DAW 的成品。
func WriteWAV16(path string, b *Buffer) error {
	if b == nil {
		return errors.New("音频缓冲为空")
	}
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()

	ch := b.Channels
	if ch <= 0 {
		ch = 1
	}
	byteRate := b.SampleRate * ch * 2
	dataSize := len(b.Data) * 2

	hdr := make([]byte, 44)
	copy(hdr[0:4], "RIFF")
	binary.LittleEndian.PutUint32(hdr[4:8], uint32(36+dataSize))
	copy(hdr[8:12], "WAVE")
	copy(hdr[12:16], "fmt ")
	binary.LittleEndian.PutUint32(hdr[16:20], 16)
	binary.LittleEndian.PutUint16(hdr[20:22], wavFormatPCM)
	binary.LittleEndian.PutUint16(hdr[22:24], uint16(ch))
	binary.LittleEndian.PutUint32(hdr[24:28], uint32(b.SampleRate))
	binary.LittleEndian.PutUint32(hdr[28:32], uint32(byteRate))
	binary.LittleEndian.PutUint16(hdr[32:34], uint16(ch*2))
	binary.LittleEndian.PutUint16(hdr[34:36], 16)
	copy(hdr[36:40], "data")
	binary.LittleEndian.PutUint32(hdr[40:44], uint32(dataSize))
	if _, err := f.Write(hdr); err != nil {
		return err
	}

	// 分块写入，避免为上千万采样点再分配一大块内存
	const chunkFrames = 1 << 15
	chunk := make([]byte, 0, chunkFrames*ch*2)
	frames := b.Frames()
	for start := 0; start < frames; start += chunkFrames {
		end := start + chunkFrames
		if end > frames {
			end = frames
		}
		chunk = chunk[:0]
		for i := start * ch; i < end*ch; i++ {
			v := b.Data[i]
			if v > 1 {
				v = 1
			} else if v < -1 {
				v = -1
			}
			s := int16(v * 32767)
			chunk = append(chunk, byte(s), byte(s>>8))
		}
		if _, err := f.Write(chunk); err != nil {
			return err
		}
	}
	return f.Sync()
}

// WriteWAV32F 写出 32bit float WAV。分离引擎的中间产物用这个格式，
// 避免多次 16bit 量化造成累计误差。
func WriteWAV32F(path string, b *Buffer) error {
	if b == nil {
		return errors.New("音频缓冲为空")
	}
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()

	ch := b.Channels
	if ch <= 0 {
		ch = 1
	}
	byteRate := b.SampleRate * ch * 4
	dataSize := len(b.Data) * 4

	hdr := make([]byte, 44)
	copy(hdr[0:4], "RIFF")
	binary.LittleEndian.PutUint32(hdr[4:8], uint32(36+dataSize))
	copy(hdr[8:12], "WAVE")
	copy(hdr[12:16], "fmt ")
	binary.LittleEndian.PutUint32(hdr[16:20], 16)
	binary.LittleEndian.PutUint16(hdr[20:22], wavFormatFloat)
	binary.LittleEndian.PutUint16(hdr[22:24], uint16(ch))
	binary.LittleEndian.PutUint32(hdr[24:28], uint32(b.SampleRate))
	binary.LittleEndian.PutUint32(hdr[28:32], uint32(byteRate))
	binary.LittleEndian.PutUint16(hdr[32:34], uint16(ch*4))
	binary.LittleEndian.PutUint16(hdr[34:36], 32)
	copy(hdr[36:40], "data")
	binary.LittleEndian.PutUint32(hdr[40:44], uint32(dataSize))
	if _, err := f.Write(hdr); err != nil {
		return err
	}

	const chunkFrames = 1 << 15
	chunk := make([]byte, 0, chunkFrames*ch*4)
	frames := b.Frames()
	for start := 0; start < frames; start += chunkFrames {
		end := start + chunkFrames
		if end > frames {
			end = frames
		}
		chunk = chunk[:0]
		for i := start * ch; i < end*ch; i++ {
			var tmp [4]byte
			binary.LittleEndian.PutUint32(tmp[:], math.Float32bits(b.Data[i]))
			chunk = append(chunk, tmp[:]...)
		}
		if _, err := f.Write(chunk); err != nil {
			return err
		}
	}
	return f.Sync()
}

// headerSize 归一化 io.ReaderAt 的可用长度。SectionReader / bytes.Reader 都实现 Size()。
func headerSize(r io.ReaderAt) int64 {
	if s, ok := r.(interface{ Size() int64 }); ok {
		return s.Size()
	}
	return math.MaxInt64
}

// Package ncm 实现网易云音乐 .ncm 加密容器的解密与导出。
//
// 算法还原自社区广泛使用的 ncmdump 思路，全部用标准库实现（crypto/aes、encoding/base64），
// 不引入任何第三方依赖，保证单 exe 可离线完成「ncm → mp3」。
//
// 容器结构：
//
//	"CTENFDAM" | 2字节 | key长度(uint32LE) | key密文 | 元数据长度(uint32LE) | 元数据密文
//	| crc32(uint32LE) | 5字节 | 封面长度(uint32LE) | 封面数据 | RC4变体加密的音频流
package ncm

import (
	"bytes"
	"crypto/aes"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

const (
	// 网易云固定的两把 AES-128 密钥（十六进制）
	keyBoxSeed = "687A4852416D736F356B496E62617857" // hzHRAmso5kInbaxW
	metaSeed   = "2331346C6A6B5F215C5D2630553C2728" // #14ljk_!\]&0U<'(
)

// magic 是 ncm 文件头。
var magic = []byte("CTENFDAM")

// Meta 是从容器中还原出的歌曲元数据。
type Meta struct {
	MusicID   int64           `json:"musicId"`
	MusicName string          `json:"musicName"`
	Artist    [][]interface{} `json:"artist"`
	Album     string          `json:"album"`
	AlbumPic  string          `json:"albumPic"`
	Bitrate   int             `json:"bitrate"`
	Duration  int             `json:"duration"`
	Format    string          `json:"format"`
}

// ArtistNames 把 JSON 里嵌套的歌手结构拍平成可读字符串。
func (m Meta) ArtistNames() string {
	var names []string
	for _, a := range m.Artist {
		if len(a) > 0 {
			if s, ok := a[0].(string); ok && s != "" {
				names = append(names, s)
			}
		}
	}
	if len(names) == 0 {
		return "未知艺术家"
	}
	return strings.Join(names, " / ")
}

// File 是解密后的结果。
type File struct {
	Audio      []byte // 明文音频数据（MP3 或 FLAC）
	Format     string // "mp3" / "flac"
	Meta       *Meta
	Cover      []byte // 封面原图，可能为空
	CoverMIME  string
	SourcePath string
}

// IsNCM 通过文件头判断是否为 ncm 容器。
func IsNCM(path string) bool {
	f, err := os.Open(path)
	if err != nil {
		return false
	}
	defer f.Close()
	head := make([]byte, 8)
	if _, err := f.Read(head); err != nil {
		return false
	}
	return bytes.Equal(head, magic)
}

// Diag 记录一次 ncm 解密尝试的容器级事实。
//
// 解密失败时把它写进日志并回传界面，用户只要发来这一行，
// 就能判断是「容器版本变了」「密钥变了」还是「文件本身损坏」，
// 不用把整首歌发出来。
type Diag struct {
	Size        int    `json:"size"`
	Version     int    `json:"version"`
	KeyLen      int    `json:"keyLen"`
	KeyPrefix   string `json:"keyPrefix"` // 解密后 key box 的可读前缀，正常应为 neteasecloudmusic
	MetaLen     int    `json:"metaLen"`
	MetaOK      bool   `json:"metaOK"`
	CoverLen    int    `json:"coverLen"`
	AudioOffset int    `json:"audioOffset"`
	AudioBytes  int    `json:"audioBytes"`
	SyncOffset  int    `json:"syncOffset"` // 重同步后音频实际起点与标准位置的差
	Format      string `json:"format"`
	AudioHead   string `json:"audioHead"` // 解密后音频前 16 字节（十六进制）
	Verdict     string `json:"verdict"`
}

func (d Diag) String() string {
	b, err := json.Marshal(d)
	if err != nil {
		return fmt.Sprintf("ncm 诊断: size=%d keyLen=%d metaLen=%d coverLen=%d verdict=%s",
			d.Size, d.KeyLen, d.MetaLen, d.CoverLen, d.Verdict)
	}
	return string(b)
}

// Decrypt 解开 ncm 容器，返回明文音频与元数据。
func Decrypt(path string) (*File, error) {
	f, _, err := DecryptWithDiag(path)
	return f, err
}

// DecryptWithDiag 与 Decrypt 相同，但即使失败也会返回诊断信息。
func DecryptWithDiag(path string) (*File, *Diag, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, nil, err
	}
	if len(raw) < 16 || !bytes.Equal(raw[0:8], magic) {
		return nil, &Diag{Size: len(raw), Verdict: "缺少 CTENFDAM 标识，不是 ncm 容器（可能下载未完成或被改名）"},
			fmt.Errorf("不是有效的 ncm 文件（缺少 CTENFDAM 标识）")
	}

	d := &Diag{Size: len(raw)}

	pos := 8
	// 2 字节版本/保留位
	if pos+2 > len(raw) {
		return nil, d, fmt.Errorf("ncm 文件被截断")
	}
	d.Version = int(binary.LittleEndian.Uint16(raw[pos : pos+2]))
	pos += 2

	// ---- 读取并解密 RC4 密钥 ----
	if pos+4 > len(raw) {
		return nil, d, fmt.Errorf("ncm 文件被截断（密钥长度）")
	}
	keyLen := int(binary.LittleEndian.Uint32(raw[pos : pos+4]))
	d.KeyLen = keyLen
	pos += 4
	if keyLen < 0 || pos+keyLen > len(raw) {
		d.Verdict = fmt.Sprintf("密钥段长度非法: %d（文件可能损坏）", keyLen)
		return nil, d, fmt.Errorf("ncm 密钥长度非法: %d", keyLen)
	}
	keyCipher := make([]byte, keyLen)
	copy(keyCipher, raw[pos:pos+keyLen])
	pos += keyLen

	// 逐字节异或 0x64，再 AES-128-ECB 解密
	for i := range keyCipher {
		keyCipher[i] ^= 0x64
	}
	aesKey, err := aesECBDecrypt(hexDecode(keyBoxSeed), keyCipher)
	if err != nil {
		d.Verdict = "密钥段 AES 解密失败，疑似新版容器"
		return nil, d, fmt.Errorf("密钥解密失败: %w", err)
	}
	if len(aesKey) <= 17 {
		d.Verdict = fmt.Sprintf("密钥段解密后仅 %d 字节，格式不符", len(aesKey))
		return nil, d, fmt.Errorf("密钥长度异常: %d", len(aesKey))
	}
	// 去掉前缀 "neteasecloudmusic"（17 字节）
	d.KeyPrefix = printablePrefix(aesKey, 17)
	rc4Key := aesKey[17:]

	// ---- 读取并解密元数据 ----
	out := &File{SourcePath: path}
	if pos+4 > len(raw) {
		d.Verdict = "元数据段被截断"
		return nil, d, fmt.Errorf("ncm 文件被截断（元数据长度）")
	}
	metaLen := int(binary.LittleEndian.Uint32(raw[pos : pos+4]))
	d.MetaLen = metaLen
	pos += 4
	if metaLen > 0 {
		if pos+metaLen > len(raw) {
			d.Verdict = "元数据段长度越界"
			return nil, d, fmt.Errorf("ncm 元数据长度非法: %d", metaLen)
		}
		metaCipher := make([]byte, metaLen)
		copy(metaCipher, raw[pos:pos+metaLen])
		pos += metaLen

		for i := range metaCipher {
			metaCipher[i] ^= 0x63
		}
		if b64, err := base64.StdEncoding.DecodeString(string(metaCipher)); err == nil {
			const prefix = "163 key(Don't modify):"
			if len(b64) > len(prefix) {
				if dec, err := aesECBDecrypt(hexDecode(metaSeed), b64[len(prefix):]); err == nil {
					body := dec
					if len(body) > 6 && string(body[:6]) == "music:" {
						body = body[6:]
					}
					var m Meta
					if err := jsonUnmarshalLoose(body, &m); err == nil {
						out.Meta = &m
						d.MetaOK = true
					}
				}
			}
		}
	}

	// ---- 跳过 CRC 与保留位 ----
	if pos+4 > len(raw) {
		d.Verdict = "CRC 段被截断"
		return nil, d, fmt.Errorf("ncm 文件被截断（CRC）")
	}
	pos += 4
	if pos+5 > len(raw) {
		d.Verdict = "保留位被截断"
		return nil, d, fmt.Errorf("ncm 文件被截断（保留位）")
	}
	pos += 5

	// ---- 读取封面 ----
	if pos+4 > len(raw) {
		d.Verdict = "封面长度段被截断"
		return nil, d, fmt.Errorf("ncm 文件被截断（封面长度）")
	}
	imgLen := int(binary.LittleEndian.Uint32(raw[pos : pos+4]))
	d.CoverLen = imgLen
	pos += 4
	if imgLen > 0 {
		if pos+imgLen > len(raw) {
			d.Verdict = fmt.Sprintf("封面段长度越界: %d", imgLen)
			return nil, d, fmt.Errorf("封面长度非法: %d", imgLen)
		}
		out.Cover = make([]byte, imgLen)
		copy(out.Cover, raw[pos:pos+imgLen])
		out.CoverMIME = sniffImageMIME(out.Cover)
		pos += imgLen
	}

	d.AudioOffset = pos
	if pos >= len(raw) {
		d.Verdict = "容器里没有音频数据（文件被截断）"
		return nil, d, fmt.Errorf("ncm 中不含音频数据")
	}
	d.AudioBytes = len(raw) - pos

	// ---- RC4 变体流解密音频 ----
	//
	// 标准容器里音频紧跟在封面之后，但真实世界出现过头部字段多几个字节的变体。
	// RC4 是流密码，起点差一个字节整条音频都会报废，所以这里做一次
	// 小范围起点搜索：只要密钥正确，就能把「只是位置没对上」的文件救回来。
	audio, syncAt := decryptAudioAt(rc4Key, raw, pos)
	shift := syncAt - pos
	if audio == nil {
		// 兜底：再试标准起点，至少把结果留给诊断
		audio = rc4KSA(rc4Key, raw[pos:])
	}
	d.SyncOffset = shift
	d.AudioHead = headHex(audio, 16)
	out.Audio = audio
	out.Format = sniffAudioFormat(audio)

	// 解密流开头若有零星杂字节，后面才是真正的音频，顺手切掉
	if out.Format == "" {
		if off := findAudioSync(audio, 0, 1<<20); off > 0 {
			out.Audio = audio[off:]
			out.Format = sniffAudioFormat(out.Audio)
			d.SyncOffset = shift + off
			d.AudioHead = headHex(out.Audio, 16)
		}
	}

	if out.Format == "" {
		d.Verdict = verdictOf(d)
		return nil, d, fmt.Errorf("%s", d.Verdict)
	}
	if d.SyncOffset != 0 {
		d.Verdict = fmt.Sprintf("容器头部与标准结构差 %d 字节，已自动重同步", d.SyncOffset)
	} else {
		d.Verdict = "解密成功"
	}
	return out, d, nil
}

// decryptAudioAt 在标准起点附近搜索正确的音频起始位置。
// 返回解密后的音频与命中的起点；找不到时返回 nil。
func decryptAudioAt(key, raw []byte, pos int) ([]byte, int) {
	const window = 512
	// 先按标准位置试（绝大多数文件一次命中）
	if a := rc4KSA(key, raw[pos:]); sniffAudioFormat(a) != "" {
		return a, pos
	}
	// 起点可能偏前（头部字段更短）或偏后（多出未知字段）
	for delta := 1; delta <= window; delta++ {
		if p := pos + delta; p < len(raw) {
			if a := rc4KSA(key, raw[p:]); sniffAudioFormat(a) != "" {
				return a, p
			}
		}
		if p := pos - delta; p >= 0 {
			if a := rc4KSA(key, raw[p:]); sniffAudioFormat(a) != "" {
				return a, p
			}
		}
	}
	return nil, pos
}

// verdictOf 把诊断翻译成一句能指导下一步的中文结论。
func verdictOf(d *Diag) string {
	if d.KeyPrefix != "" && !strings.HasPrefix(d.KeyPrefix, "neteasecloudmusic") {
		return fmt.Sprintf("密钥段解密后的前缀是 %q，不是 neteasecloudmusic：网易云换了新容器格式，需要更新解密密钥表", d.KeyPrefix)
	}
	if d.AudioBytes < 4096 {
		return fmt.Sprintf("音频数据只有 %d 字节，文件像是没下载完", d.AudioBytes)
	}
	return fmt.Sprintf("RC4 解密后仍找不到音频同步字（密钥或容器结构已变）｜keyLen=%d metaLen=%d coverLen=%d audioOffset=%d audioBytes=%d head=%s",
		d.KeyLen, d.MetaLen, d.CoverLen, d.AudioOffset, d.AudioBytes, d.AudioHead)
}

func headHex(data []byte, n int) string {
	if len(data) < n {
		n = len(data)
	}
	if n <= 0 {
		return ""
	}
	return hex.EncodeToString(data[:n])
}

// printablePrefix 返回解密后密钥的可打印前缀，用于判断密钥表是否匹配。
func printablePrefix(data []byte, n int) string {
	if len(data) > n {
		data = data[:n]
	}
	var sb strings.Builder
	for _, c := range data {
		if c >= 0x20 && c < 0x7F {
			sb.WriteByte(c)
		} else {
			sb.WriteByte('.')
		}
	}
	return sb.String()
}

// findAudioSync 在 data 的 [from, to) 范围内寻找音频同步字，返回偏移；未找到返回 -1。
func findAudioSync(data []byte, from, to int) int {
	if to > len(data) {
		to = len(data)
	}
	for i := from; i < to; i++ {
		if sniffAudioFormat(data[i:]) != "" {
			return i
		}
	}
	return -1
}

// aesECBDecrypt 做 AES-ECB 解密并去除 PKCS7 填充。
// ECB 本身不安全，但这是网易云既有格式的规定，此处只做兼容。
func aesECBDecrypt(key, data []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	bs := block.BlockSize()
	if len(data) == 0 || len(data)%bs != 0 {
		return nil, fmt.Errorf("密文长度 %d 不是块大小 %d 的整数倍", len(data), bs)
	}
	out := make([]byte, len(data))
	for i := 0; i < len(data); i += bs {
		block.Decrypt(out[i:i+bs], data[i:i+bs])
	}
	return pkcs7Unpad(out, bs)
}

func pkcs7Unpad(data []byte, bs int) ([]byte, error) {
	n := len(data)
	if n == 0 {
		return data, nil
	}
	pad := int(data[n-1])
	if pad == 0 || pad > bs || pad > n {
		// 部分老文件使用非标准填充，宽容处理：原样返回
		return data, nil
	}
	for i := n - pad; i < n; i++ {
		if int(data[i]) != pad {
			return data, nil
		}
	}
	return data[:n-pad], nil
}

// rc4KSA 是网易云使用的 RC4 变体：KSA 阶段把初始 S 盒当作 key 的低位累加，
// PRGA 与标准 RC4 一致。与公开的 ncmdump 实现保持一致。
func rc4KSA(key, data []byte) []byte {
	var box [256]byte
	for i := 0; i < 256; i++ {
		box[i] = byte(i)
	}
	var j byte
	klen := len(key)
	if klen == 0 {
		// 密钥异常时退化为原样返回，避免整个文件报废
		out := make([]byte, len(data))
		copy(out, data)
		return out
	}
	for i := 0; i < 256; i++ {
		j = box[i] + j + key[i%klen]
		box[i], box[j] = box[j], box[i]
	}
	out := make([]byte, len(data))
	var a, b byte
	for i := 0; i < len(data); i++ {
		a++
		b += box[a]
		box[a], box[b] = box[b], box[a]
		out[i] = data[i] ^ box[byte(int(box[a])+int(box[b]))]
	}
	return out
}

// sniffAudioFormat 识别内层音频格式。
//
// 早期只认 MP3/FLAC，一旦遇到 ogg/m4a 容器就会报「不是可识别的音频」，
// 让用户以为是解密坏了。现在把常见格式都识别出来，
// 转换不了时也能给出「格式是 X，需要 ffmpeg」这种可执行的结论。
func sniffAudioFormat(data []byte) string {
	if len(data) < 12 {
		return ""
	}
	switch {
	case bytes.Equal(data[0:4], []byte("fLaC")):
		return "flac"
	case bytes.Equal(data[0:4], []byte("OggS")):
		return "ogg"
	case bytes.Equal(data[0:3], []byte("ID3")):
		return "mp3"
	case bytes.Equal(data[0:4], []byte("RIFF")):
		return "wav"
	case bytes.Equal(data[4:8], []byte("ftyp")):
		return "m4a"
	}
	// MPEG 同步字：11 位全 1，随后是 layer / 版本位
	if data[0] == 0xFF && data[1]&0xE0 == 0xE0 {
		layer := (data[1] >> 1) & 0x03
		if layer == 0 {
			// layer=00 是 ADTS（AAC）
			return "aac"
		}
		return "mp3"
	}
	return ""
}

func sniffImageMIME(data []byte) string {
	switch {
	case len(data) > 3 && data[0] == 0xFF && data[1] == 0xD8:
		return "image/jpeg"
	case len(data) > 8 && bytes.Equal(data[0:8], []byte("\x89PNG\r\n\x1a\n")):
		return "image/png"
	case len(data) > 12 && bytes.Equal(data[0:4], []byte("RIFF")) && bytes.Equal(data[8:12], []byte("WEBP")):
		return "image/webp"
	}
	return "application/octet-stream"
}

func hexDecode(s string) []byte {
	b, err := hex.DecodeString(s)
	if err != nil {
		return nil
	}
	return b
}

// SafeName 把歌曲名/歌手整理成合法文件名。
func SafeName(s string) string {
	if s == "" {
		return "untitled"
	}
	repl := strings.NewReplacer(
		"\\", "_", "/", "_", ":", "_", "*", "_", "?", "_",
		"\"", "_", "<", "_", ">", "_", "|", "_", "\n", " ", "\r", " ", "\t", " ",
	)
	s = repl.Replace(s)
	s = strings.TrimSpace(s)
	// Windows 不允许以点或空格结尾
	s = strings.TrimRight(s, ". ")
	if s == "" {
		return "untitled"
	}
	if len([]rune(s)) > 90 {
		s = string([]rune(s)[:90])
	}
	return s
}

// SuggestName 依据元数据生成导出文件名（不含扩展名）。
func (f *File) SuggestName() string {
	if f.Meta != nil && f.Meta.MusicName != "" {
		artist := SafeName(f.Meta.ArtistNames())
		return SafeName(artist + " - " + f.Meta.MusicName)
	}
	base := filepath.Base(f.SourcePath)
	return SafeName(strings.TrimSuffix(base, filepath.Ext(base)))
}

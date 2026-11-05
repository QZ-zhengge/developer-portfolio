package ncm

import (
	"bytes"
	"crypto/aes"
	"encoding/base64"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

// 构造一个合法的 ncm 容器用于往返验证。
// 加密是解密的逆过程：RC4 变体本质是异或流，AES 用同一把密钥做 ECB 加密。
func buildNCM(t *testing.T, audio []byte, metaJSON string, cover []byte) []byte {
	t.Helper()

	// 1. RC4 密钥: "neteasecloudmusic" + 16 字节随机。
	// 注意：真正用于音频流解密的只有前缀之后的 16 字节，构造时也必须用这一段，
	// 否则加解密密钥不一致（这正是本测试要守住的坑）。
	seed := append([]byte("neteasecloudmusic"), []byte("0123456789abcdef")...)
	realRC4Key := seed[17:]

	keyPlain := pkcs7Pad(seed, 16)
	keyCipher, err := aesECBEncrypt(hexDecode(keyBoxSeed), keyPlain)
	if err != nil {
		t.Fatalf("加密密钥失败: %v", err)
	}
	for i := range keyCipher {
		keyCipher[i] ^= 0x64
	}

	// 2. 元数据
	metaPlain := pkcs7Pad(append([]byte("music:"), []byte(metaJSON)...), 16)
	metaCipher, err := aesECBEncrypt(hexDecode(metaSeed), metaPlain)
	if err != nil {
		t.Fatalf("加密元数据失败: %v", err)
	}
	metaB64 := base64.StdEncoding.EncodeToString(append([]byte("163 key(Don't modify):"), metaCipher...))
	metaBytes := []byte(metaB64)
	for i := range metaBytes {
		metaBytes[i] ^= 0x63
	}

	var buf bytes.Buffer
	buf.WriteString("CTENFDAM")
	buf.Write([]byte{0x01, 0x70})

	// key
	_ = binary.Write(&buf, binary.LittleEndian, uint32(len(keyCipher)))
	buf.Write(keyCipher)

	// meta
	_ = binary.Write(&buf, binary.LittleEndian, uint32(len(metaBytes)))
	buf.Write(metaBytes)

	// crc32 + 保留位
	_ = binary.Write(&buf, binary.LittleEndian, uint32(0))
	buf.Write([]byte{0, 0, 0, 0, 0})

	// 封面
	_ = binary.Write(&buf, binary.LittleEndian, uint32(len(cover)))
	buf.Write(cover)

	// 音频本体用 RC4 变体加密（与解密同一函数）
	buf.Write(rc4KSA(realRC4Key, audio))
	return buf.Bytes()
}

func TestNCMRoundTrip(t *testing.T) {
	// 造一段假的 MP3（只需要能被格式嗅探识别）
	fakeMP3 := append([]byte("ID3\x03\x00\x00\x00\x00\x00\x00"), bytes.Repeat([]byte{0xAB}, 4096)...)
	metaJSON := `{"musicId":123,"musicName":"测试歌曲","artist":[["测试歌手",1]],"album":"测试专辑","bitrate":320000,"duration":180,"format":"mp3"}`
	cover := []byte{0xFF, 0xD8, 0xFF, 0xE0, 1, 2, 3, 4}

	raw := buildNCM(t, fakeMP3, metaJSON, cover)

	dir := t.TempDir()
	src := filepath.Join(dir, "test.ncm")
	if err := os.WriteFile(src, raw, 0o644); err != nil {
		t.Fatal(err)
	}

	if !IsNCM(src) {
		t.Fatal("IsNCM 未识别出自建 ncm 文件")
	}

	f, err := Decrypt(src)
	if err != nil {
		t.Fatalf("解密失败: %v", err)
	}
	if !bytes.Equal(f.Audio, fakeMP3) {
		t.Fatalf("音频数据往返不一致: got %d bytes, want %d", len(f.Audio), len(fakeMP3))
	}
	if f.Format != "mp3" {
		t.Fatalf("格式识别错误: %s", f.Format)
	}
	if f.Meta == nil {
		t.Fatal("元数据解析失败")
	}
	if f.Meta.MusicName != "测试歌曲" {
		t.Fatalf("歌名错误: %q", f.Meta.MusicName)
	}
	if got := f.Meta.ArtistNames(); got != "测试歌手" {
		t.Fatalf("歌手错误: %q", got)
	}
	if !bytes.Equal(f.Cover, cover) {
		t.Fatal("封面往返不一致")
	}
	if f.CoverMIME != "image/jpeg" {
		t.Fatalf("封面类型识别错误: %s", f.CoverMIME)
	}
	if got := f.SuggestName(); got != "测试歌手 - 测试歌曲" {
		t.Fatalf("建议文件名错误: %q", got)
	}

	// 导出 MP3 并检查 ID3 标签被写入
	out := filepath.Join(dir, "out")
	path, err := f.Export(out, "song", "mp3", true, "", nil)
	if err != nil {
		t.Fatalf("导出失败: %v", err)
	}
	exported, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.HasPrefix(exported, []byte("ID3\x03")) {
		t.Fatal("导出的 MP3 缺少 ID3v2.3 标签头")
	}
	if !bytes.Contains(exported, []byte("APIC")) {
		t.Fatal("导出的 MP3 缺少内嵌封面帧")
	}
	// 测试素材本身以 "ID3" 开头，写入时会被 stripID3v2 剥掉旧标签（这是期望行为，
	// 否则播放器会读到旧信息）。因此剩下的是标签头之后的那段音频体。
	audioBody := fakeMP3[10:]
	if !bytes.HasSuffix(exported, audioBody) {
		t.Fatalf("导出的 MP3 音频体被破坏: 期望以 %d 字节音频结尾", len(audioBody))
	}
	if bytes.Count(exported, []byte("ID3\x03\x00")) > 1 {
		t.Fatal("导出的 MP3 出现了重复的 ID3v2 标签")
	}
}

func TestSafeName(t *testing.T) {
	cases := map[string]string{
		`a/b:c*d?e"f<g>h|i`: "a_b_c_d_e_f_g_h_i",
		"  trailing.  ":     "trailing",
		"":                  "untitled",
	}
	for in, want := range cases {
		if got := SafeName(in); got != want {
			t.Errorf("SafeName(%q) = %q, want %q", in, got, want)
		}
	}
}

// TestNCMContainerDriftResync 守住「容器头部偏移容错」。
//
// 真实世界出现过容器头比标准多几个字节的变体（网易云换过一次头结构）。
// RC4 是流密码，起点差一个字节整条音频都会变成噪声，所以解密器必须
// 在标准起点附近做小范围搜索，而不是死认一个偏移。
func TestNCMContainerDriftResync(t *testing.T) {
	fakeMP3 := append([]byte("ID3\x03\x00\x00\x00\x00\x00\x00"), bytes.Repeat([]byte{0xCD}, 8192)...)
	raw := buildNCM(t, fakeMP3, `{"musicName":"偏移测试","artist":[["某人",1]]}`, nil)

	// 在封面之后（音频之前）插入 7 个未知字节，模拟新版容器多出的字段
	base := len(raw) - len(fakeMP3)
	drifted := make([]byte, 0, len(raw)+7)
	drifted = append(drifted, raw[:base]...)
	drifted = append(drifted, []byte{0xAA, 0xBB, 0xCC, 0xDD, 0x11, 0x22, 0x33}...)
	drifted = append(drifted, raw[base:]...)

	dir := t.TempDir()
	src := filepath.Join(dir, "drift.ncm")
	if err := os.WriteFile(src, drifted, 0o644); err != nil {
		t.Fatal(err)
	}

	f, diag, err := DecryptWithDiag(src)
	if err != nil {
		t.Fatalf("偏移容错失败，文件被误判为损坏: %v（诊断: %s）", err, diag)
	}
	if diag == nil || diag.SyncOffset == 0 {
		t.Fatalf("没有记录重同步位移，诊断信息不完整: %v", diag)
	}
	t.Logf("自动重同步位移 = %d 字节", diag.SyncOffset)
	if !bytes.Equal(f.Audio, fakeMP3) {
		t.Fatalf("重同步后音频仍不正确: got %d bytes want %d", len(f.Audio), len(fakeMP3))
	}
}

// TestNCMDiagOnGarbage 确保坏文件给出可排查的结论，而不是一句笼统的失败。
func TestNCMDiagOnGarbage(t *testing.T) {
	dir := t.TempDir()
	src := filepath.Join(dir, "bad.ncm")
	// 合法 magic + 随机内容
	raw := append([]byte("CTENFDAM\x01\x70"), bytes.Repeat([]byte{0x5A}, 512)...)
	if err := os.WriteFile(src, raw, 0o644); err != nil {
		t.Fatal(err)
	}
	_, diag, err := DecryptWithDiag(src)
	if err == nil {
		t.Fatal("损坏文件不应解密成功")
	}
	if diag == nil || diag.Verdict == "" {
		t.Fatal("失败时没有给出诊断结论")
	}
	t.Logf("诊断: %s", diag.String())
}

// 测试辅助：AES-ECB 加密（仅测试使用）
func aesECBEncrypt(key, data []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	bs := block.BlockSize()
	out := make([]byte, len(data))
	for i := 0; i < len(data); i += bs {
		block.Encrypt(out[i:i+bs], data[i:i+bs])
	}
	return out, nil
}

func pkcs7Pad(data []byte, bs int) []byte {
	pad := bs - len(data)%bs
	out := make([]byte, 0, len(data)+pad)
	out = append(out, data...)
	for i := 0; i < pad; i++ {
		out = append(out, byte(pad))
	}
	return out
}

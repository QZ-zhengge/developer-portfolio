// Package selftest 用合成信号验证整条音频链路是否真的算对了。
//
// 这是本工具最重要的回归保障：分离算法、节拍器时序、双声道渲染
// 任何一处出错，人声剥离与耳返输出就会静默地变错，而界面上看不出来。
package selftest

import (
	"math"
	"math/cmplx"
	"os"
	"path/filepath"
	"testing"

	"cuemix/internal/audio"
	"cuemix/internal/metronome"
	"cuemix/internal/mixer"
	"cuemix/internal/separate"
)

const sr = 44100

// goertzel 用 Goertzel 算法测某个频点的幅度，比做整段 FFT 更省。
func goertzel(samples []float32, offset, length int, freq float64, rate int) float64 {
	if offset+length > len(samples) {
		length = len(samples) - offset
	}
	if length <= 0 {
		return 0
	}
	k := freq / float64(rate) * float64(length)
	w := 2 * math.Pi * k / float64(length)
	cw := math.Cos(w)
	coeff := 2 * cw
	s0, s1, s2 := 0.0, 0.0, 0.0
	for i := 0; i < length; i++ {
		s0 = float64(samples[offset+i]) + coeff*s1 - s2
		s2, s1 = s1, s0
	}
	// 复数幅度
	realPart := s1 - s2*cw
	imagPart := s2 * math.Sin(w)
	return cmplx.Abs(complex(realPart, imagPart)) / float64(length) * 2
}

// synthSong 合成一段可预测的测试素材：
//
//	中置：440Hz「人声」+ 80Hz「贝斯」（都应被人声剥离去掉）
//	左声道独有：1200Hz「吉他」
//	右声道独有：1600Hz「键盘」（都应完整保留）
func synthSong(seconds float64, rate int) *audio.Buffer {
	frames := int(seconds * float64(rate))
	b := &audio.Buffer{SampleRate: rate, Channels: 2, Data: make([]float32, frames*2)}
	for i := 0; i < frames; i++ {
		t := float64(i) / float64(rate)
		vocal := 0.32 * math.Sin(2*math.Pi*440*t)
		bass := 0.32 * math.Sin(2*math.Pi*80*t)
		guitar := 0.30 * math.Sin(2*math.Pi*1200*t)
		keys := 0.30 * math.Sin(2*math.Pi*1600*t)
		b.Data[i*2] = float32(vocal + bass + guitar)
		b.Data[i*2+1] = float32(vocal + bass + keys)
	}
	return b
}

func TestSeparationRemovesCenteredVocal(t *testing.T) {
	src := synthSong(3, sr)
	res, err := separate.SeparateSTFT(src, separate.DefaultParams())
	if err != nil {
		t.Fatalf("分离失败: %v", err)
	}
	if res.Instrumental == nil || res.Vocals == nil {
		t.Fatal("分离结果为空")
	}
	if res.Instrumental.Channels != 2 {
		t.Fatalf("伴奏应为立体声，实际 %d 声道", res.Instrumental.Channels)
	}
	if res.Vocals.Channels != 1 {
		t.Fatalf("人声应为单声道，实际 %d 声道", res.Vocals.Channels)
	}

	// 取中段 0.5 秒，避开首尾的窗函数过渡
	off := sr
	length := sr / 2

	mid := make([]float32, res.Instrumental.Frames())
	for i := 0; i < res.Instrumental.Frames(); i++ {
		mid[i] = (res.Instrumental.Data[i*2] + res.Instrumental.Data[i*2+1]) / 2
	}
	origMid := make([]float32, src.Frames())
	for i := 0; i < src.Frames(); i++ {
		origMid[i] = (src.Data[i*2] + src.Data[i*2+1]) / 2
	}

	vocalOrig := goertzel(origMid, off, length, 440, sr)
	vocalInst := goertzel(mid, off, length, 440, sr)
	vocalTrack := goertzel(res.Vocals.Data, off, length, 440, sr)
	bassInst := goertzel(mid, off, length, 80, sr)

	t.Logf("440Hz 能量 —— 原曲中置 %.4f / 伴奏 %.4f / 人声轨 %.4f", vocalOrig, vocalInst, vocalTrack)
	t.Logf("80Hz 贝斯能量 —— 伴奏 %.4f", bassInst)

	if vocalOrig <= 0 {
		t.Fatal("测试素材构造有误：原曲里测不到 440Hz")
	}
	// 人声剥离：伴奏里的 440Hz 至少要降到原来的 40% 以下
	if vocalInst > vocalOrig*0.4 {
		t.Errorf("中置人声没被有效剥离: 伴奏残留 %.0f%%，期望 <40%%", vocalInst/vocalOrig*100)
	}
	// 分离出的人声轨里 440Hz 应当是可闻的
	if vocalTrack < vocalOrig*0.2 {
		t.Errorf("人声轨能量过低: %.4f，期望 >= %.4f", vocalTrack, vocalOrig*0.2)
	}
	// 低频（居中贝斯）必须保留，否则伴奏会「塌陷」
	if bassInst < 0.05 {
		t.Errorf("低频丢失严重: 80Hz 仅剩 %.4f（原始约 %.4f）", bassInst, 0.32)
	}

	// 侧声道乐器（1200Hz 只在左、1600Hz 只在右）应基本无损
	left := make([]float32, res.Instrumental.Frames())
	right := make([]float32, res.Instrumental.Frames())
	for i := 0; i < res.Instrumental.Frames(); i++ {
		left[i] = res.Instrumental.Data[i*2]
		right[i] = res.Instrumental.Data[i*2+1]
	}
	gL := goertzel(left, off, length, 1200, sr)
	kR := goertzel(right, off, length, 1600, sr)
	t.Logf("侧声道乐器 —— 左 1200Hz %.4f / 右 1600Hz %.4f", gL, kR)
	if gL < 0.15 {
		t.Errorf("左声道乐器损失过多: 1200Hz 仅 %.4f（原始 0.30）", gL)
	}
	if kR < 0.15 {
		t.Errorf("右声道乐器损失过多: 1600Hz 仅 %.4f（原始 0.30）", kR)
	}
}

// TestSeparationKeepsLevelAndSides 守住「伴奏不能被整体压小」。
//
// 事故背景：分离收尾曾用 NormalizePeak(0.99)。谱域掩蔽会抬高波峰因数，
// 于是整条伴奏（连本该原样保留的低音与侧向内容）被统一压掉几个 dB，
// 真实素材实测只剩 0.63 能量（-2dB 幅度），听感是「伴奏变轻、发闷」。
// 现在改为按 RMS 与输入对齐 + 只在越界处软限幅。
func TestSeparationKeepsLevelAndSides(t *testing.T) {
	src := synthSong(3, sr)
	res, err := separate.SeparateSTFT(src, separate.DefaultParams())
	if err != nil {
		t.Fatalf("分离失败: %v", err)
	}

	srcRMS := rmsOf(src)
	instRMS := rmsOf(res.Instrumental)
	ratio := instRMS / srcRMS
	t.Logf("整体电平 —— 原曲 %.5f / 伴奏 %.5f（比值 %.3f）", srcRMS, instRMS, ratio)
	if ratio < 0.85 || ratio > 1.3 {
		t.Errorf("伴奏整体电平偏离输入过多: 比值 %.3f，期望 0.85~1.3（不应被统一压小）", ratio)
	}

	// 中段 0.5 秒，避开首尾窗过渡
	off := sr
	length := sr / 2

	midOf := func(b *audio.Buffer) []float32 {
		out := make([]float32, b.Frames())
		for i := 0; i < b.Frames(); i++ {
			if b.Channels >= 2 {
				out[i] = (b.Data[i*2] + b.Data[i*2+1]) / 2
			} else {
				out[i] = b.Data[i]
			}
		}
		return out
	}
	sideRMS := func(b *audio.Buffer, at int) float64 {
		var s float64
		n := 0
		for i := at; i < at+length && i < b.Frames(); i++ {
			l := float64(b.Data[i*2])
			r := float64(b.Data[i*2+1])
			s += (l - r) * (l - r) / 4
			n++
		}
		if n == 0 {
			return 0
		}
		return math.Sqrt(s / float64(n))
	}

	srcSide := sideRMS(src, off)
	instSide := sideRMS(res.Instrumental, off)
	t.Logf("侧向内容 —— 原曲 %.5f / 伴奏 %.5f（保留 %.0f%%）", srcSide, instSide, instSide/srcSide*100)
	if srcSide > 0 && instSide/srcSide < 0.85 {
		t.Errorf("侧向立体声内容被削弱: 仅保留 %.0f%%，期望 >=85%%（它本不该被动）", instSide/srcSide*100)
	}
	// 按整体响度对齐时，未被消除的内容会高于原曲（补偿被拿掉的人声能量）。
	//
	// 上界取 1.6：v2 深度掩蔽把人声压到 −15dB 附近后，人声占的整体能量更大，
	// 补偿量也更接近 ±4dB 的硬上限（10^(4/20)=1.58）。
	// 这里守的是「补偿有界、不失控」，而不是「补偿要小」。
	if srcSide > 0 && instSide/srcSide > 1.6 {
		t.Errorf("侧向内容被过度抬升: %.0f%%，期望 <=160%%（补偿上限 ±4dB）", instSide/srcSide*100)
	}

	// 80Hz 贝斯处于「不许动」频段，必须保住
	bassOrig := goertzel(midOf(src), off, length, 80, sr)
	bassInst := goertzel(midOf(res.Instrumental), off, length, 80, sr)
	t.Logf("低频 —— 原曲 80Hz %.4f / 伴奏 %.4f（保留 %.0f%%）", bassOrig, bassInst, bassInst/bassOrig*100)
	if bassOrig > 0 && bassInst/bassOrig < 0.8 {
		t.Errorf("低频被误伤: 80Hz 仅保留 %.0f%%，期望 >=80%%", bassInst/bassOrig*100)
	}
}

func TestFastEngineAlsoRemovesCenter(t *testing.T) {
	src := synthSong(2, sr)
	res, err := separate.SeparateFast(src, separate.FastParams())
	if err != nil {
		t.Fatalf("快速引擎失败: %v", err)
	}

	// 快速引擎输出的是单声道兼容信号（左右两声道内容相同）
	mono := make([]float32, res.Instrumental.Frames())
	for i := 0; i < res.Instrumental.Frames(); i++ {
		mono[i] = (res.Instrumental.Data[i*2] + res.Instrumental.Data[i*2+1]) / 2
	}
	off, length := sr/2, sr/2

	vocal := goertzel(mono, off, length, 440, sr)   // 中置人声，应被消除
	bass := goertzel(mono, off, length, 80, sr)     // 中置贝斯，应被保留
	guitar := goertzel(mono, off, length, 1200, sr) // 仅左声道，应保留
	t.Logf("快速引擎 —— 440Hz 残留 %.4f / 80Hz 贝斯 %.4f / 1200Hz 吉他 %.4f", vocal, bass, guitar)

	if vocal > 0.03 {
		t.Errorf("快速引擎中置人声残留过高: %.4f（原始 0.32）", vocal)
	}
	if bass < 0.20 {
		t.Errorf("快速引擎丢失低频: 80Hz 仅 %.4f（原始 0.32）", bass)
	}
	// 侧向乐器在 L-R 里被完整保留，再乘 0.5 归一化 => 0.15
	if guitar < 0.10 {
		t.Errorf("快速引擎丢失侧向乐器: 1200Hz 仅 %.4f（期望约 0.15）", guitar)
	}
}

func TestMetronomeTiming(t *testing.T) {
	spec := metronome.DefaultSpec()
	spec.BPM = 120
	spec.BeatsPerBar = 4
	spec.Subdivision = 1
	spec.Duration = 4
	spec.SampleRate = sr

	buf, err := metronome.Render(spec)
	if err != nil {
		t.Fatalf("节拍器渲染失败: %v", err)
	}
	if buf.Channels != 1 {
		t.Fatalf("节拍器应为单声道，实际 %d", buf.Channels)
	}

	// 120BPM => 每拍 0.5s。4 秒内落点是 0.0 / 0.5 / ... / 3.5，共 8 下。
	// 恰好落在缓冲区末尾（4.0s）的那一下会被跳过——这是有意为之，
	// 它已经超出歌曲长度，播出来只会是个突兀的断头音。
	const wantClicks = 8
	for i := 0; i < wantClicks; i++ {
		pos := int(float64(i)*0.5*float64(sr)) + 200
		rms := windowRMS(buf.Data, pos, 600)
		if rms < 0.02 {
			t.Errorf("第 %d 拍（%.2fs）没检测到节拍音，RMS %.4f", i+1, float64(i)*0.5, rms)
		}
	}
	// 拍与拍之间的中点应当接近安静
	quiet := windowRMS(buf.Data, int(0.25*float64(sr))+400, 600)
	if quiet > 0.01 {
		t.Errorf("拍间隙有异常信号: RMS %.4f", quiet)
	}
	// 首拍重音应该比普通拍更响
	accent := windowRMS(buf.Data, 200, 600)
	normal := windowRMS(buf.Data, int(0.5*float64(sr))+200, 600)
	t.Logf("节拍器 %.0f BPM: 重音 RMS %.4f / 普通拍 RMS %.4f / 间隙 %.4f", spec.BPM, accent, normal, quiet)
	if accent <= normal {
		t.Errorf("首拍未体现重音: %.4f <= %.4f", accent, normal)
	}
}

// windowRMS 计算一小段窗口的均方根，用来判断「这里有没有声音」。
// 比 Goertzel 更适合节拍器——每种拍的基频不同，用固定频点会误判。
func windowRMS(data []float32, offset, length int) float64 {
	if offset < 0 {
		offset = 0
	}
	if offset+length > len(data) {
		length = len(data) - offset
	}
	if length <= 0 {
		return 0
	}
	var sum float64
	for i := 0; i < length; i++ {
		v := float64(data[offset+i])
		sum += v * v
	}
	return math.Sqrt(sum / float64(length))
}

func TestMixerChannelRouting(t *testing.T) {
	inst := synthSong(4, sr)
	click, err := metronome.Render(metronome.ResolveSpec(metronome.DefaultSpec(), 4, sr))
	if err != nil {
		t.Fatal(err)
	}
	cue := &audio.Buffer{SampleRate: sr, Channels: 1, Data: make([]float32, sr)}
	for i := range cue.Data {
		cue.Data[i] = float32(0.5 * math.Sin(2*math.Pi*3000*float64(i)/float64(sr)))
	}

	spec := mixer.Spec{
		SampleRate:       sr,
		Frames:           4 * sr,
		MasterGain:       1,
		Instrumental:     inst,
		InstrumentalGain: 0.9,
		LeftClips: []mixer.Clip{
			{Buffer: click, Gain: 0.45, Label: "节拍器"},
			{Buffer: cue, StartSec: 2, Gain: 0.9, Label: "提示"},
		},
		SoftLimit: true,
	}
	out, err := mixer.Render(spec)
	if err != nil {
		t.Fatalf("渲染失败: %v", err)
	}
	if out.Channels != 2 {
		t.Fatalf("输出应为 2 声道，实际 %d", out.Channels)
	}

	left := make([]float32, out.Frames())
	right := make([]float32, out.Frames())
	for i := 0; i < out.Frames(); i++ {
		left[i] = out.Data[i*2]
		right[i] = out.Data[i*2+1]
	}

	// 右声道应当只有伴奏（1200Hz 只在左、1600Hz 只在右，取 1600Hz 做判据）
	kR := goertzel(right, sr, sr, 1600, sr)
	// 左声道应当只有耳返内容（提示音 3000Hz）
	cue3000 := goertzel(left, 2*sr+200, sr/2, 3000, sr)
	// 左声道在提示出现前不应有伴奏
	noLeak := goertzel(left, 500, sr/2, 1600, sr)

	t.Logf("右声道 1600Hz(伴奏) %.4f / 左声道 3000Hz(提示) %.4f / 左声道伴奏泄漏 %.4f",
		kR, cue3000, noLeak)

	if kR < 0.05 {
		t.Errorf("右声道缺少伴奏: %.4f", kR)
	}
	if cue3000 < 0.05 {
		t.Errorf("左声道缺少编导提示: %.4f", cue3000)
	}
	if noLeak > 0.02 {
		t.Errorf("伴奏泄漏到了左声道: %.4f", noLeak)
	}

	// 落盘并读回，验证 WAV 往返
	dir := t.TempDir()
	p := filepath.Join(dir, "mix.wav")
	if err := audio.WriteWAV16(p, out); err != nil {
		t.Fatalf("写出 WAV 失败: %v", err)
	}
	back, err := audio.ReadWAV(p)
	if err != nil {
		t.Fatalf("读回 WAV 失败: %v", err)
	}
	if back.Channels != 2 || back.SampleRate != sr {
		t.Fatalf("WAV 参数错误: %d 声道 / %d Hz", back.Channels, back.SampleRate)
	}
	if diff := math.Abs(float64(back.Frames()-out.Frames())) / float64(out.Frames()); diff > 0.01 {
		t.Errorf("WAV 往返帧数偏差过大: %d vs %d", back.Frames(), out.Frames())
	}
	// 16bit 量化误差应当很小
	var maxErr float64
	for i := 0; i < len(back.Data) && i < len(out.Data); i++ {
		if e := math.Abs(float64(back.Data[i] - out.Data[i])); e > maxErr {
			maxErr = e
		}
	}
	if maxErr > 0.001 {
		t.Errorf("WAV 16bit 往返误差过大: %.5f", maxErr)
	}
}

func TestResamplePreservesTone(t *testing.T) {
	// 44.1k 的 1kHz 正弦重采样到 48k 后，频率仍应是 1kHz
	n := sr
	src := &audio.Buffer{SampleRate: sr, Channels: 1, Data: make([]float32, n)}
	for i := 0; i < n; i++ {
		src.Data[i] = float32(0.8 * math.Sin(2*math.Pi*1000*float64(i)/float64(sr)))
	}
	out := audio.Resample(src, 48000)
	if out.SampleRate != 48000 {
		t.Fatalf("采样率未改变: %d", out.SampleRate)
	}
	got := goertzel(out.Data, 4800, 4800, 1000, 48000)
	t.Logf("重采样后 1kHz 幅度: %.4f（理想 0.8）", got)
	if got < 0.6 || got > 0.95 {
		t.Errorf("重采样后幅度异常: %.4f", got)
	}
	// 不该产生明显的镜像频率
	alias := goertzel(out.Data, 4800, 4800, 23000, 48000)
	if alias > 0.05 {
		t.Errorf("重采样产生明显混叠: %.4f", alias)
	}
}

func TestWAVBitDepths(t *testing.T) {
	dir := t.TempDir()
	src := synthSong(0.5, sr)
	for _, name := range []string{"a.wav"} {
		p := filepath.Join(dir, name)
		if err := audio.WriteWAV16(p, src); err != nil {
			t.Fatal(err)
		}
		got, err := audio.ReadWAV(p)
		if err != nil {
			t.Fatal(err)
		}
		if got.Frames() != src.Frames() {
			t.Errorf("帧数不一致: %d vs %d", got.Frames(), src.Frames())
		}
		os.Remove(p)
	}
	// 32bit float 往返
	p := filepath.Join(dir, "f32.wav")
	if err := audio.WriteWAV32F(p, src); err != nil {
		t.Fatal(err)
	}
	got, err := audio.ReadWAV(p)
	if err != nil {
		t.Fatal(err)
	}
	var maxErr float32
	for i := range got.Data {
		if e := got.Data[i] - src.Data[i]; e > maxErr {
			maxErr = e
		} else if -e > maxErr {
			maxErr = -e
		}
	}
	if maxErr > 1e-6 {
		t.Errorf("float32 WAV 往返误差过大: %v", maxErr)
	}
}

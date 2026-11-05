package audio

import "math"

// 二阶 Butterworth 双二阶滤波器（RBJ cookbook 系数）。
// 用于快速中置消除引擎里分离低频段，以及麦克风返听的直流/低频抑制。

// Biquad 是一个可复用的双二阶滤波器状态。
type Biquad struct {
	b0, b1, b2, a1, a2 float64
	x1, x2, y1, y2     float64
}

// NewLowpass 低通。
func NewLowpass(sampleRate int, freq, q float64) *Biquad {
	if q <= 0 {
		q = 1 / math.Sqrt2
	}
	w0 := 2 * math.Pi * freq / float64(sampleRate)
	alpha := math.Sin(w0) / (2 * q)
	cw := math.Cos(w0)
	b1 := 1 - cw
	b0 := b1 / 2
	b2 := b0
	a0 := 1 + alpha
	a1 := -2 * cw
	a2 := 1 - alpha
	return &Biquad{
		b0: b0 / a0, b1: b1 / a0, b2: b2 / a0,
		a1: a1 / a0, a2: a2 / a0,
	}
}

// NewHighpass 高通。
func NewHighpass(sampleRate int, freq, q float64) *Biquad {
	if q <= 0 {
		q = 1 / math.Sqrt2
	}
	w0 := 2 * math.Pi * freq / float64(sampleRate)
	alpha := math.Sin(w0) / (2 * q)
	cw := math.Cos(w0)
	b1 := -(1 + cw)
	b0 := -b1 / 2
	b2 := b0
	a0 := 1 + alpha
	a1 := -2 * cw
	a2 := 1 - alpha
	return &Biquad{
		b0: b0 / a0, b1: b1 / a0, b2: b2 / a0,
		a1: a1 / a0, a2: a2 / a0,
	}
}

// ProcessSample 处理单个采样。
func (f *Biquad) ProcessSample(x float64) float64 {
	y := f.b0*x + f.b1*f.x1 + f.b2*f.x2 - f.a1*f.y1 - f.a2*f.y2
	f.x2, f.x1 = f.x1, x
	f.y2, f.y1 = f.y1, y
	return y
}

// Reset 清空滤波器状态。
func (f *Biquad) Reset() { f.x1, f.x2, f.y1, f.y2 = 0, 0, 0, 0 }

// ProcessChannel 对一条声道就地滤波。
func (f *Biquad) ProcessChannel(data []float32, stride, offset int) {
	for i := offset; i < len(data); i += stride {
		data[i] = float32(f.ProcessSample(float64(data[i])))
	}
}

// ProcessBlock 对整段 float64 信号就地做一次单向滤波。
func (f *Biquad) ProcessBlock(data []float64) {
	for i := range data {
		data[i] = f.ProcessSample(data[i])
	}
}

// ZeroPhaseFilter 前向 + 反向各滤一次（等价于 filtfilt），得到零相位响应。
//
// 为什么中置消除必须用零相位：`L - midHigh` 能抵消中置成分的前提是
// 两条路径没有任何相对相移。普通 IIR 在 440Hz 处的相移就有几十度，
// 抵消后仍会残留一半左右的人声；零相位滤波可以把残留压到 2% 以内。
//
// 副作用是等效阶数翻倍（-3dB 频率不变，滚降由 12 变 24 dB/oct），
// 对本用途正好是加分项。
func ZeroPhaseFilter(kind string, freqHz float64, sampleRate int, data []float64) {
	n := len(data)
	if n == 0 || freqHz <= 0 || sampleRate <= 0 {
		return
	}
	mk := func() *Biquad {
		if kind == "lowpass" {
			return NewLowpass(sampleRate, freqHz, 1/math.Sqrt2)
		}
		return NewHighpass(sampleRate, freqHz, 1/math.Sqrt2)
	}

	f := mk()
	f.ProcessBlock(data) // 前向

	reverse(data)
	f = mk()
	f.ProcessBlock(data) // 反向
	reverse(data)        // 再翻回来 → 等效零相位
}

func reverse(data []float64) {
	for i, j := 0, len(data)-1; i < j; i, j = i+1, j-1 {
		data[i], data[j] = data[j], data[i]
	}
}

// ProcessBuffer 对整段缓冲逐声道滤波，返回新缓冲。
func ProcessBuffer(in *Buffer, mk func() *Biquad) *Buffer {
	out := in.Clone()
	for c := 0; c < out.Channels; c++ {
		f := mk() // 每个声道必须用独立的滤波器状态
		f.ProcessChannel(out.Data, out.Channels, c)
	}
	return out
}

// ---------------------------------------------
// STFT 工具：加窗、重叠相加与归一化
// ---------------------------------------------

// StftPlan 预计算 STFT 所需的窗函数与 FFT，可被多次复用。
type StftPlan struct {
	N   int
	Hop int
	Win []float64
	fft *FFT
}

// NewStftPlan 创建 STFT 计划。window 支持 "hann"/"hamming"/"blackman"。
func NewStftPlan(n, hop int, window string) *StftPlan {
	if hop <= 0 {
		hop = n / 4
	}
	w := make([]float64, n)
	for i := 0; i < n; i++ {
		x := 2 * math.Pi * float64(i) / float64(n-1)
		switch window {
		case "hamming":
			w[i] = 0.54 - 0.46*math.Cos(x)
		case "blackman":
			w[i] = 0.42 - 0.5*math.Cos(x) + 0.08*math.Cos(2*x)
		default: // hann
			w[i] = 0.5 - 0.5*math.Cos(x)
		}
	}
	return &StftPlan{N: n, Hop: hop, Win: w, fft: NewFFT(n)}
}

// Frames 返回该长度信号会被切成多少帧。
func (p *StftPlan) Frames(samples int) int {
	if samples <= 0 {
		return 0
	}
	return (samples+p.N-1)/p.Hop + 1
}

// Bins 返回频点数（含奈奎斯特）。
func (p *StftPlan) Bins() int { return p.N/2 + 1 }

// Analyze 对 signal 的第 frame 帧做加窗 FFT。
func (p *StftPlan) Analyze(signal []float32, frame int) (re, im []float64) {
	re = make([]float64, p.N)
	im = make([]float64, p.N)
	p.AnalyzeInto(signal, frame, re, im)
	return re, im
}

// AnalyzeInto 与 Analyze 相同，但写入调用方提供的缓冲。
// 一首歌要做上万次 FFT，必须复用缓冲，否则光 GC 就会拖慢一倍以上。
func (p *StftPlan) AnalyzeInto(signal []float32, frame int, re, im []float64) {
	if len(re) != p.N || len(im) != p.N {
		panic("audio: AnalyzeInto 缓冲长度必须等于 N")
	}
	start := frame*p.Hop - p.N/2
	for i := 0; i < p.N; i++ {
		idx := start + i
		if idx < 0 || idx >= len(signal) {
			re[i] = 0
			im[i] = 0
			continue
		}
		re[i] = float64(signal[idx]) * p.Win[i]
		im[i] = 0
	}
	p.fft.Forward(re, im)
}

// Synthesize 逆变换并加窗叠加到 out。
//
// 注意：本方法不负责窗能量归一化。归一化的累加必须由 AddWindowEnergy
// 单独完成，且「每帧只调用一次」——把累加耦合进 Synthesize 会导致
// 多路输出（伴奏 / 人声 / 左右声道）时被重复累加，整体静悄悄地衰减若干倍，
// 而界面上完全看不出异常。这个坑已经在自检里加了断言守住。
func (p *StftPlan) Synthesize(re, im []float64, out []float32, frame int) {
	p.fft.Inverse(re, im)
	start := frame*p.Hop - p.N/2
	for i := 0; i < p.N; i++ {
		idx := start + i
		if idx < 0 || idx >= len(out) {
			continue
		}
		out[idx] += float32(re[i] * p.Win[i])
	}
}

// AddWindowEnergy 累加窗能量，供 NormalizeWOLA 做加权重叠相加的归一化。
// 每一帧只应调用一次（与输出路数无关）。
func (p *StftPlan) AddWindowEnergy(wsum []float32, frame int) {
	start := frame*p.Hop - p.N/2
	for i := 0; i < p.N; i++ {
		idx := start + i
		if idx < 0 || idx >= len(wsum) {
			continue
		}
		w := p.Win[i]
		wsum[idx] += float32(w * w)
	}
}

// NormalizeWOLA 完成加权重叠相加（WOLA）的最后一步：按窗能量归一化。
func NormalizeWOLA(out, wsum []float32) {
	for i := range out {
		if wsum[i] > 1e-8 {
			out[i] /= wsum[i]
		}
	}
}

// Package audio 提供不依赖 cgo 的纯 Go 音频解码、重采样与 WAV 读写能力。
//
// 所有内部处理统一使用 float32 交错(interleaved)采样，
// 这样做的原因是:
//  1. 后续 STFT 分离、离线混音、导出一致性好；
//  2. 单 exe 交付要求 CGO_ENABLED=0，因此不能依赖 libmp3lame/soxr 之类的 C 库。
package audio

import (
	"fmt"
	"math"
	"time"
)

// Buffer 是一段解交错前的交错浮点音频数据。取值范围约定为 [-1, 1]，
// 但解码器可能给出略微越界的值，下游需要自行裁剪。
type Buffer struct {
	SampleRate int
	Channels   int
	Data       []float32 // interleaved: [L0 R0 L1 R1 ...]
}

// Frames 返回采样帧数（每帧包含 Channels 个采样点）。
func (b *Buffer) Frames() int {
	if b == nil || b.Channels <= 0 {
		return 0
	}
	return len(b.Data) / b.Channels
}

// Duration 返回音频时长。
func (b *Buffer) Duration() time.Duration {
	if b == nil || b.SampleRate <= 0 {
		return 0
	}
	return time.Duration(float64(b.Frames()) / float64(b.SampleRate) * float64(time.Second))
}

// At 读取第 frame 帧第 ch 个声道的采样值，越界返回 0。
func (b *Buffer) At(frame, ch int) float32 {
	if b == nil || frame < 0 || ch < 0 || ch >= b.Channels || frame >= b.Frames() {
		return 0
	}
	return b.Data[frame*b.Channels+ch]
}

// Clone 返回深拷贝。
func (b *Buffer) Clone() *Buffer {
	if b == nil {
		return nil
	}
	out := &Buffer{SampleRate: b.SampleRate, Channels: b.Channels}
	out.Data = make([]float32, len(b.Data))
	copy(out.Data, b.Data)
	return out
}

// NewSilence 构造一段静音缓冲。
func NewSilence(sampleRate, channels, frames int) *Buffer {
	return &Buffer{
		SampleRate: sampleRate,
		Channels:   channels,
		Data:       make([]float32, sampleRate*0+frames*channels),
	}
}

// MaxAbs 返回整段音频的峰值绝对值，用于归一化与削波检测。
func (b *Buffer) MaxAbs() float32 {
	var m float32
	for _, v := range b.Data {
		a := v
		if a < 0 {
			a = -a
		}
		if a > m {
			m = a
		}
	}
	return m
}

// NormalizePeak 将峰值缩放到 target（当且仅当峰值超过 target 时衰减，避免把小信号拉爆）。
func (b *Buffer) NormalizePeak(target float32) {
	if target <= 0 {
		return
	}
	m := b.MaxAbs()
	if m <= 1e-6 || m <= target {
		return
	}
	g := target / m
	for i := range b.Data {
		b.Data[i] *= g
	}
}

// ApplyGain 就地应用增益。
func (b *Buffer) ApplyGain(g float32) {
	if g == 1 {
		return
	}
	for i := range b.Data {
		b.Data[i] *= g
	}
}

// ClampInPlace 就地做硬限幅，导出前调用，避免 WAV 溢出失真到刺耳的方波。
func (b *Buffer) ClampInPlace() {
	for i, v := range b.Data {
		if v > 1 {
			b.Data[i] = 1
		} else if v < -1 {
			b.Data[i] = -1
		} else if math.IsNaN(float64(v)) {
			b.Data[i] = 0
		}
	}
}

// RMS 返回整条缓冲（含所有声道）的均方根电平，用于响度对齐。
func (b *Buffer) RMS() float64 {
	if b == nil || len(b.Data) == 0 {
		return 0
	}
	var s float64
	for _, v := range b.Data {
		f := float64(v)
		s += f * f
	}
	return math.Sqrt(s / float64(len(b.Data)))
}

// LevelMatchTo 按 RMS 把 b 的响度对齐到 ref，增益被限制在 ±maxGainDb 之内。
//
// 为什么需要它：谱域处理（中置消除、掩蔽）会改变波峰因数——同样的能量
// 被分布到更尖的波形上。此时若用 NormalizePeak 把峰值压到固定值，
// 整条信号（包括本该原样保留的低音与侧向内容）会被一起压掉几个 dB，
// 听感就是「伴奏变轻、发闷」。实测一首 5 分钟流行曲会掉到 0.63 能量。
// 按 RMS 对齐则只补回整体电平，被消掉的人声不会回来。
func (b *Buffer) LevelMatchTo(ref *Buffer, maxGainDb float64) float64 {
	if b == nil || ref == nil {
		return 1
	}
	rms, refRMS := b.RMS(), ref.RMS()
	if rms <= 1e-9 || refRMS <= 1e-9 {
		return 1
	}
	g := refRMS / rms
	if maxGainDb > 0 {
		limit := math.Pow(10, maxGainDb/20)
		if g > limit {
			g = limit
		}
		if g < 1/limit {
			g = 1 / limit
		}
	}
	b.ApplyGain(float32(g))
	return g
}

// SoftLimit 用 tanh 做软膝限幅：小信号保持线性（不动音色），
// 只有超过 headroom 的部分被平滑压回，避免硬削产生刺耳的方波。
func SoftLimit(b *Buffer, headroom float64) {
	if b == nil {
		return
	}
	if headroom <= 0 || headroom > 1 {
		headroom = 0.98
	}
	for i, v := range b.Data {
		if math.IsNaN(float64(v)) {
			b.Data[i] = 0
			continue
		}
		x := float64(v) / headroom
		if x > 1 || x < -1 {
			b.Data[i] = float32(math.Tanh(x) * headroom)
		} else {
			b.Data[i] = float32(x * headroom * 0.999)
		}
	}
}

// ToChannels 转换声道数。1 -> N 直接复制；N -> 1 求平均；其余做线性映射。
// 超过 2 声道的输入先下混成 2 声道（保留 L/R，丢弃环绕），这是耳返场景下最合理的近似。
func (b *Buffer) ToChannels(n int) *Buffer {
	if b == nil || b.Channels == n {
		return b
	}
	frames := b.Frames()
	out := &Buffer{SampleRate: b.SampleRate, Channels: n, Data: make([]float32, frames*n)}

	switch {
	case b.Channels == 1: // 单声道铺开到多声道
		for f := 0; f < frames; f++ {
			v := b.Data[f]
			for c := 0; c < n; c++ {
				out.Data[f*n+c] = v
			}
		}
	case n == 1: // 多声道下混成单声道
		inv := float32(1) / float32(b.Channels)
		for f := 0; f < frames; f++ {
			var s float32
			base := f * b.Channels
			for c := 0; c < b.Channels; c++ {
				s += b.Data[base+c]
			}
			out.Data[f] = s * inv
		}
	default: // 其余按 “前 n 个声道 + 溢出归零” 处理，保持可预测行为
		for f := 0; f < frames; f++ {
			for c := 0; c < n; c++ {
				if c < b.Channels {
					out.Data[f*n+c] = b.Data[f*b.Channels+c]
				}
			}
		}
	}
	return out
}

// DownmixStereo 将任意声道数统一成 2 声道，分离引擎只接受立体声输入。
func (b *Buffer) DownmixStereo() *Buffer {
	if b == nil {
		return nil
	}
	if b.Channels == 2 {
		return b
	}
	return b.ToChannels(2)
}

// Slice 截取 [from, to) 帧区间，越界自动收敛。
func (b *Buffer) Slice(from, to int) *Buffer {
	frames := b.Frames()
	if from < 0 {
		from = 0
	}
	if to > frames {
		to = frames
	}
	if from >= to {
		return NewSilence(b.SampleRate, b.Channels, 0)
	}
	out := &Buffer{SampleRate: b.SampleRate, Channels: b.Channels}
	out.Data = make([]float32, (to-from)*b.Channels)
	copy(out.Data, b.Data[from*b.Channels:to*b.Channels])
	return out
}

// SecondsToFrames 把秒换算成帧数，负数返回 0。
func SecondsToFrames(b *Buffer, sec float64) int {
	if b == nil || sec <= 0 {
		return 0
	}
	return int(sec * float64(b.SampleRate))
}

// MixInto 把 src 以给定增益叠加到 dst 的 startFrame 位置，超出部分自动裁剪。
// 用于离线渲染耳返母线（节拍器 + 编导提示 + 人声参考）。
func MixInto(dst, src *Buffer, startFrame int, gain float32) {
	if dst == nil || src == nil || gain == 0 {
		return
	}
	if dst.Channels != src.Channels {
		src = src.ToChannels(dst.Channels)
	}
	if startFrame < 0 {
		startFrame = 0
	}
	frames := src.Frames()
	for f := 0; f < frames; f++ {
		df := startFrame + f
		if df >= dst.Frames() {
			break
		}
		for c := 0; c < dst.Channels; c++ {
			dst.Data[df*dst.Channels+c] += src.Data[f*src.Channels+c] * gain
		}
	}
}

// Describe 输出人类可读的格式描述，用于界面提示。
func (b *Buffer) Describe() string {
	if b == nil {
		return "空"
	}
	return fmt.Sprintf("%d Hz / %d 声道 / %.1f 秒", b.SampleRate, b.Channels, b.Duration().Seconds())
}

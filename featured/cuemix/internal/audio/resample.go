package audio

import "math"

// 重采样。用 Kaiser 窗加权的窗化 sinc 插值（即常见的 polyphase sinc），
// 目的是让混音前所有素材统一到同一采样率且不引入明显混叠。
//
// 之所以不引入 soxr/libsamplerate：那两个都需要 cgo，会破坏“单 exe 零依赖”。

const (
	sincHalfWidth = 12  // 半窗宽度（源采样点）
	kaiserBeta    = 9.0 // Kaiser 窗 β，约等于 -90dB 旁瓣抑制
)

// Resample 把缓冲重采样到 targetRate。相同采样率直接返回原对象。
func Resample(b *Buffer, targetRate int) *Buffer {
	if b == nil || b.SampleRate <= 0 || targetRate <= 0 || b.SampleRate == targetRate {
		return b
	}
	if b.Frames() == 0 {
		return &Buffer{SampleRate: targetRate, Channels: b.Channels}
	}

	src := b.Data
	ch := b.Channels
	srcFrames := b.Frames()
	ratio := float64(targetRate) / float64(b.SampleRate)

	dstFrames := int(math.Floor(float64(srcFrames)*ratio + 0.5))
	if dstFrames <= 0 {
		dstFrames = 1
	}
	out := &Buffer{
		SampleRate: targetRate,
		Channels:   ch,
		Data:       make([]float32, dstFrames*ch),
	}

	// 降采样时按比例展宽核，起到抗混叠低通的作用
	cutoff := 1.0
	if ratio < 1 {
		cutoff = ratio
	}
	taps := int(math.Ceil(sincHalfWidth / cutoff))
	if taps < 2 {
		taps = 2
	}
	if taps > 512 {
		taps = 512 // 极端比率的保护，避免 O(∞) 开销
	}

	// 预计算 Kaiser 窗（以采样点距离为自变量，按 taps 归一化）
	win := make([]float64, taps+1)
	for i := 0; i <= taps; i++ {
		win[i] = kaiser(float64(i)/float64(taps), kaiserBeta)
	}

	for n := 0; n < dstFrames; n++ {
		srcPos := float64(n) / ratio
		center := int(math.Floor(srcPos))
		frac := srcPos - float64(center)

		var acc float64
		for c := 0; c < ch; c++ {
			var sum, wsum float64
			for k := -taps; k <= taps; k++ {
				idx := center + k
				if idx < 0 || idx >= srcFrames {
					continue
				}
				// 距离以源采样点为单位
				d := float64(k) - frac
				x := d * cutoff
				w := sinc(x) * win[absInt(k)]
				sum += float64(src[idx*ch+c]) * w
				wsum += w
			}
			if wsum != 0 {
				acc = sum / wsum
			} else {
				acc = 0
			}
			out.Data[n*ch+c] = float32(acc)
		}
	}
	return out
}

func sinc(x float64) float64 {
	if math.Abs(x) < 1e-9 {
		return 1
	}
	px := math.Pi * x
	return math.Sin(px) / px
}

// kaiser 返回 Kaiser 窗在归一化位置 x∈[0,1] 上的值。
func kaiser(x, beta float64) float64 {
	if x < 0 {
		x = -x
	}
	if x > 1 {
		return 0
	}
	v := 1 - x*x
	if v < 0 {
		v = 0
	}
	return besselI0(beta*math.Sqrt(v)) / besselI0(beta)
}

// besselI0 是零阶第一类修正贝塞尔函数，用级数展开实现。
func besselI0(x float64) float64 {
	sum := 1.0
	term := 1.0
	half := x / 2
	for k := 1; k < 40; k++ {
		term *= (half / float64(k)) * (half / float64(k))
		sum += term
		if term < 1e-16*sum {
			break
		}
	}
	return sum
}

func absInt(v int) int {
	if v < 0 {
		return -v
	}
	return v
}

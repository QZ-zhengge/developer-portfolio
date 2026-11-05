// Package metronome 生成节拍器音轨。
//
// 与前端用振荡器实时合成相比，这里离线生成整条音轨的好处是：
//   - 与伴奏共用同一条时间轴，拖动进度条后不会失步；
//   - 可以精确控制重音与细分，导出时也能直接混进耳返母线。
package metronome

import (
	"fmt"
	"math"

	"cuemix/internal/audio"
)

// Spec 描述一条节拍器音轨。
type Spec struct {
	BPM         float64 `json:"bpm"`
	BeatsPerBar int     `json:"beatsPerBar"` // 拍号分子，如 4 表示 4/4
	Subdivision int     `json:"subdivision"` // 1=四分音符 2=八分 3=三连 4=十六分
	AccentFirst bool    `json:"accentFirst"`
	Duration    float64 `json:"duration"` // 秒；生成到伴奏长度
	SampleRate  int     `json:"sampleRate"`
	OffsetSec   float64 `json:"offsetSec"` // 整体偏移，用于对齐前奏
	Gain        float64 `json:"gain"`
}

// DefaultSpec 返回 100BPM / 4/4 的常用默认值。
func DefaultSpec() Spec {
	return Spec{
		BPM:         100,
		BeatsPerBar: 4,
		Subdivision: 1,
		AccentFirst: true,
		Duration:    60,
		SampleRate:  44100,
		Gain:        1.0,
	}
}

// clickVoice 描述一种「哒」声的音色。
type clickVoice struct {
	freq     float64 // 基频
	durMs    float64 // 时长
	decay    float64 // 指数衰减系数，越大越短促
	noiseMix float64 // 混入噪声比例，让瞬态更「脆」
	amp      float64
}

var (
	voiceAccent  = clickVoice{freq: 1568, durMs: 42, decay: 55, noiseMix: 0.22, amp: 1.0}  // G6，第一拍重音
	voiceBeat    = clickVoice{freq: 1046, durMs: 32, decay: 70, noiseMix: 0.18, amp: 0.72} // C6
	voiceSub     = clickVoice{freq: 784, durMs: 22, decay: 95, noiseMix: 0.12, amp: 0.40}  // G5，细分音更轻
	voiceAccent2 = clickVoice{freq: 1318, durMs: 36, decay: 62, noiseMix: 0.20, amp: 0.85} // E6，次强拍
)

// Render 生成单声道节拍器缓冲。
//
// beatIndex 为 0 时使用最高重音，其余按拍号强弱规律选择音色。
func Render(spec Spec) (*audio.Buffer, error) {
	if spec.BPM <= 0 {
		spec.BPM = 100
	}
	if spec.BPM > 400 {
		spec.BPM = 400
	}
	if spec.BeatsPerBar <= 0 {
		spec.BeatsPerBar = 4
	}
	if spec.Subdivision <= 0 {
		spec.Subdivision = 1
	}
	if spec.Subdivision > 8 {
		spec.Subdivision = 8
	}
	if spec.SampleRate <= 0 {
		spec.SampleRate = 44100
	}
	if spec.Duration <= 0 {
		spec.Duration = 60
	}
	if spec.Gain <= 0 {
		spec.Gain = 1
	}

	sr := spec.SampleRate
	total := audio.SecondsToFrames(&audio.Buffer{SampleRate: sr}, spec.Duration)
	out := &audio.Buffer{SampleRate: sr, Channels: 1, Data: make([]float32, total)}

	secPerBeat := 60.0 / spec.BPM
	stepSec := secPerBeat / float64(spec.Subdivision)

	pos := spec.OffsetSec
	if pos < 0 {
		pos = 0
	}
	for {
		frame := int(pos * float64(sr))
		if frame >= total {
			break
		}
		// 当前是第几拍的第几个细分
		idx := int(math.Round(pos / stepSec))
		beat := idx / spec.Subdivision
		sub := idx % spec.Subdivision
		inBar := beat % spec.BeatsPerBar

		v := pickVoice(inBar, sub, spec.AccentFirst, spec.BeatsPerBar)
		if v.amp > 0 {
			renderClick(out.Data, frame, sr, v, spec.Gain)
		}
		pos += stepSec
	}

	out.NormalizePeak(0.98)
	return out, nil
}

func pickVoice(inBar, sub int, accentFirst bool, beats int) clickVoice {
	if sub > 0 {
		return voiceSub
	}
	if inBar == 0 {
		if accentFirst {
			return voiceAccent
		}
		return voiceAccent2
	}
	// 3/4 与 4/4 的第 3 拍给一点次重音，符合指挥习惯
	if inBar == beats/2 && beats%2 == 0 && inBar > 0 {
		return voiceAccent2
	}
	return voiceBeat
}

// renderClick 在 buf 的 start 位置叠加一次「哒」声。
// 波形 = 正弦 × 指数包络 + 少量噪声瞬态，并做 2ms attack 渐入避免爆音。
func renderClick(buf []float32, start, sr int, v clickVoice, gain float64) {
	n := int(v.durMs / 1000 * float64(sr))
	if n <= 0 {
		return
	}
	attack := int(0.002 * float64(sr))
	if attack < 1 {
		attack = 1
	}
	// 用一个确定性的伪随机序列代替真随机，保证同参数导出结果可复现
	seed := uint32(0x9E3779B9) ^ uint32(start)

	for i := 0; i < n; i++ {
		idx := start + i
		if idx >= len(buf) {
			break
		}
		t := float64(i) / float64(sr)
		env := math.Exp(-v.decay * t)
		if i < attack {
			env *= float64(i) / float64(attack)
		}
		s := math.Sin(2*math.Pi*v.freq*t) * (1 - v.noiseMix)
		if v.noiseMix > 0 {
			seed = seed*1664525 + 1013904223
			noise := float64(int32(seed)>>8) / float64(1<<23) // 约 [-1,1)
			s += noise * v.noiseMix * math.Exp(-v.decay*3*t)
		}
		buf[idx] += float32(s * env * v.amp * gain)
	}
}

// ResolveSpec 用伴奏时长补全 Spec.Duration，并把 BPM 夹在合理区间。
func ResolveSpec(spec Spec, durationSec float64, sampleRate int) Spec {
	if durationSec > 0 {
		spec.Duration = durationSec
	}
	if sampleRate > 0 {
		spec.SampleRate = sampleRate
	}
	if spec.BPM <= 0 {
		spec.BPM = 100
	}
	if spec.BPM > 400 {
		spec.BPM = 400
	}
	return spec
}

// Validate 返回参数是否可用，附带面向用户的中文提示。
func Validate(spec Spec) error {
	if spec.BPM < 20 || spec.BPM > 400 {
		return fmt.Errorf("BPM 需在 20 - 400 之间")
	}
	if spec.BeatsPerBar < 1 || spec.BeatsPerBar > 16 {
		return fmt.Errorf("拍号需在 1 - 16 之间")
	}
	return nil
}

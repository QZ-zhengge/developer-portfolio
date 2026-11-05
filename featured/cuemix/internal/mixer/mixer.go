// Package mixer 做离线双声道渲染。
//
// 输出约定（与本工具的核心需求一致）：
//
//	声道 0（左）= 耳返母线：麦克风人声（导出的替身是人声参考轨）+ 节拍器 + 编导提示
//	声道 1（右）= 伴奏：人声剥离后的配乐
//
// 之所以要在 Go 侧离线渲染一份，是因为浏览器里麦克风是实时流，
// 没法「导出」；排练复盘时用分离出的人声轨代替现场人声最实用。
package mixer

import (
	"fmt"
	"time"

	"cuemix/internal/audio"
)

// Clip 是挂在某条母线时间轴上的一个片段。
type Clip struct {
	Buffer   *audio.Buffer
	StartSec float64
	Gain     float64
	Label    string
}

// Spec 描述一次渲染。
type Spec struct {
	SampleRate int
	Frames     int
	MasterGain float64

	Instrumental     *audio.Buffer // 送到右声道
	InstrumentalGain float64

	LeftClips  []Clip // 耳返母线
	RightClips []Clip // 伴奏母线上的叠加片段（一般不使用，预留给提示音效）

	// 软限幅。耳返里节拍器 + 提示 + 人声叠加极易过载，
	// 直接硬削会很难听，所以用 tanh 软膝。
	SoftLimit bool
	Headroom  float64
}

// Render 执行渲染，返回 2 声道缓冲。
func Render(spec Spec) (*audio.Buffer, error) {
	sr := spec.SampleRate
	if sr <= 0 {
		sr = 44100
	}
	if spec.Frames <= 0 {
		return nil, fmt.Errorf("渲染长度必须大于 0")
	}
	if spec.MasterGain <= 0 {
		spec.MasterGain = 1
	}
	if spec.Headroom <= 0 {
		spec.Headroom = 0.98
	}

	out := &audio.Buffer{
		SampleRate: sr,
		Channels:   2,
		Data:       make([]float32, spec.Frames*2),
	}

	if spec.Instrumental != nil {
		g := spec.InstrumentalGain
		if g <= 0 {
			g = 1
		}
		addBus(out, 1, Clip{Buffer: spec.Instrumental, StartSec: 0, Gain: g, Label: "伴奏"}, sr)
	}
	for _, c := range spec.LeftClips {
		g := c.Gain
		if g <= 0 {
			g = 1
		}
		c.Gain = g
		addBus(out, 0, c, sr)
	}
	for _, c := range spec.RightClips {
		g := c.Gain
		if g <= 0 {
			g = 1
		}
		c.Gain = g
		addBus(out, 1, c, sr)
	}

	if spec.SoftLimit {
		audio.SoftLimit(out, spec.Headroom)
	} else {
		out.ClampInPlace()
	}
	return out, nil
}

// addBus 把一个片段混入指定声道的对应时间位置。
func addBus(out *audio.Buffer, ch int, c Clip, sr int) {
	if c.Buffer == nil || c.Buffer.Frames() == 0 {
		return
	}
	src := c.Buffer
	if src.Channels > 1 {
		src = src.ToChannels(1) // 片段一律以单声道混入，避免相位抵消
	}
	if out.SampleRate != src.SampleRate {
		src = audio.Resample(src, out.SampleRate)
	}

	start := int(c.StartSec * float64(out.SampleRate))
	if start < 0 {
		// 负偏移表示片段被前奏截断，按帧裁剪头部
		skip := -start
		if skip >= src.Frames() {
			return
		}
		src = src.Slice(skip, src.Frames())
		start = 0
	}

	total := out.Frames()
	frames := src.Frames()
	for f := 0; f < frames; f++ {
		df := start + f
		if df >= total {
			break
		}
		out.Data[df*2+ch] += src.Data[f] * float32(c.Gain)
	}
}

// softLimit 的历史实现已收敛到 audio.SoftLimit，这里不再重复维护，
// 避免两处限幅曲线不一致导致「导出与实时听感不同」。

// Timeline 汇总一次渲染的时间轴信息，用于界面展示与自检。
type Timeline struct {
	Duration   time.Duration `json:"duration"`
	LeftItems  int           `json:"leftItems"`
	RightItems int           `json:"rightItems"`
}

// Describe 返回时间轴摘要。
func (s Spec) Describe() Timeline {
	maxFrames := s.Frames
	for _, c := range s.LeftClips {
		if c.Buffer == nil {
			continue
		}
		f := int(c.StartSec*float64(s.SampleRate)) + c.Buffer.Frames()
		if f > maxFrames {
			maxFrames = f
		}
	}
	return Timeline{
		Duration:   time.Duration(float64(maxFrames) / float64(s.SampleRate) * float64(time.Second)),
		LeftItems:  len(s.LeftClips),
		RightItems: len(s.RightClips),
	}
}

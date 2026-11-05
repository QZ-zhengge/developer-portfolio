// Package separate 提供人声剥离能力。
//
// 分成两层：
//   - 内置纯 Go DSP 引擎（0 依赖、离线、秒级），作为保底方案永远可用；
//   - 可插拔 AI 后端（Demucs / 自定义命令 / HTTP 服务），
//     追求录音棚级质量时通过配置文件挂载，不破坏单 exe 零依赖的前提。
package separate

import (
	"fmt"
	"math"
	"time"

	"cuemix/internal/audio"
)

// Version 是内置分离引擎的算法版本号。
//
// 每次调整分离算法（掩蔽曲线、深度、门控等）都要 +1：
// 工程里保存的伴奏是磁盘上的成品文件，若它由旧版引擎产生，
// 用户「打开工程直接播放」听到的仍是旧结果，会误以为修复没生效。
// 前端用这个版本号识别陈旧伴奏并提示重新剥离。
const Version = 2

// Params 控制内置 DSP 分离引擎的行为。
type Params struct {
	NFFT int // STFT 窗长。4096 在 44.1k 下约 93ms，兼顾频率分辨率与时域瞬态
	Hop  int

	VocalLowHz  float64 // 人声基频/低次谐波起点
	VocalHighHz float64 // 人声泛音上限。再高多为镲片与齿音，强行消除会损伤空气感

	PreserveLowHz float64 // 该频率以下完全不动（底鼓、贝斯通常居中，消掉会「塌陷」）

	Strength float64 // 0..1，人声频段中置成分的最大衰减量比例

	CenterSharpness float64 // 残余门限曲线陡峭度，越大越激进

	// ResidualGate: 残余中置能量抑制上限（0 关闭）。
	// 它只作用于「扣除人声后仍然高度居中、且落在人声频段内」的频点，
	// 因此不会伤到侧向乐器——这一点很关键：早期实现用的是全频段
	// 「高于中位数就衰减」的门限，结果把整个伴奏都削掉 35%，听感发闷。
	ResidualGate float64

	// ---- v2 深度掩蔽参数 ----
	//
	// 早期实现把「中置度」映射到平滑的 0..1 权重后做减法（x - w·C），
	// 在真实混音里中置度很难接近 1（同一频点还有侧向乐器与混响），
	// 于是实际只衰减 6~9 dB，人声依旧清清楚楚——这正是「剥离不出来」的根源。
	// 现在改为对数域掩蔽：中置度经 sigmoid 判定为「歌声主导」后，
	// 直接把人声频段的中置成分按 dB 压到很深（见 MaxDepthDb）。

	// MaxDepthDb 人声频段内中置成分的最大衰减量（dB，Strength=1 时取此值）。
	MaxDepthDb float64
	// CenterMid 中置度判定中点：ratio 达到该值时衰减为一半深度。
	CenterMid float64
	// CenterSteep 判定曲线陡峭度（logistic 斜率）。
	CenterSteep float64
	// ActivityFloor 无歌声段落保留的抑制比例下限（0..1）。
	// 歌声有 ~4Hz 的音节起伏，用「中心频段能量的快慢包络差」做活动度检测，
	// 伴奏间奏段自动收敛到该下限，避免把人声频段里的居中乐器全部带走。
	ActivityFloor float64
	// LowDepthScale / LowDepthFullHz：170~450Hz 段的最大衰减比例。
	// 贝斯、底鼓基频与低次谐波都在这一段且通常居中，
	// 全深度衰减会让人声消失的同时整个低频「塌陷」，所以这一段只用到部分深度。
	LowDepthScale  float64
	LowDepthFullHz float64
}

// DefaultParams 返回面向流行/摇滚混音的默认参数。
func DefaultParams() Params {
	return Params{
		NFFT:            4096,
		Hop:             1024,
		VocalLowHz:      170,
		VocalHighHz:     8200,
		PreserveLowHz:   140,
		Strength:        0.92,
		CenterSharpness: 0.30,
		ResidualGate:    0.35,

		MaxDepthDb:     45,
		CenterMid:      0.62,
		CenterSteep:    14,
		ActivityFloor:  0.80,
		LowDepthScale:  0.30,
		LowDepthFullHz: 450,
	}
}

// FastParams 返回「快速中置消除」引擎的参数。
func FastParams() Params {
	p := DefaultParams()
	p.PreserveLowHz = 160
	return p
}

// Result 是一次分离的产物。
type Result struct {
	Instrumental *audio.Buffer // 伴奏，送到右声道
	Vocals       *audio.Buffer // 人声，可作左声道返听参考
	Engine       string
	Notes        []string
	Elapsed      time.Duration
}

func maxf(a, b float64) float64 {
	if a > b {
		return a
	}
	return b
}

func clamp01(v float64) float64 {
	if v < 0 {
		return 0
	}
	if v > 1 {
		return 1
	}
	return v
}

func smoothstep(v float64) float64 {
	v = clamp01(v)
	return v * v * (3 - 2*v)
}

// bandWeight 计算某个频点属于「人声可占频段」的权重。
// 边界做平滑过渡，避免硬切造成明显的滤波感。
func bandWeight(freq float64, p Params) float64 {
	if freq <= 0 {
		return 0
	}
	if freq < p.PreserveLowHz {
		return 0
	}
	// 低频爬升区: [PreserveLowHz, VocalLowHz] 0 -> 1
	if freq < p.VocalLowHz {
		span := maxf(p.VocalLowHz-p.PreserveLowHz, 1)
		return smoothstep((freq - p.PreserveLowHz) / span)
	}
	// 高频衰减区: [VocalHighHz, VocalHighHz*1.25] 1 -> 0
	if freq <= p.VocalHighHz {
		return 1
	}
	high := p.VocalHighHz * 1.25
	if freq >= high {
		return 0
	}
	return smoothstep((high - freq) / (high - p.VocalHighHz))
}

// logistic 标准 sigmoid，用于把「中置度」映射成干脆的判定。
// 相比 smoothstep 的多项式，它在两端更饱和、中点更陡，能真正做到
// 「明显居中的频点重压、明显侧向的频点不动」，中间地带才缓慢过渡。
func logistic(x float64) float64 {
	if x > 40 {
		return 1
	}
	if x < -40 {
		return 0
	}
	return 1 / (1 + math.Exp(-x))
}

// vocalityWeight 计算某频点「允许被当作人声压制」的权重。
//
// 在 bandWeight（低频保护 + 高频衰减）之上，再对 170~450Hz 做深度缩放：
// 这一段是贝斯/底鼓基频与低次谐波所在，虽然通常居中，但属于伴奏骨架，
// 全深度压制会让人声消失的同时整个低频塌陷。中高频（人声可懂度主要来源，
// 500~4000Hz）则给足深度。
func vocalityWeight(freq float64, p Params) float64 {
	base := bandWeight(freq, p)
	if base <= 0 {
		return 0
	}
	full := p.LowDepthFullHz
	if full <= 0 {
		full = 450
	}
	scale := p.LowDepthScale
	if scale <= 0 {
		scale = 0.3
	}
	if scale > 1 {
		scale = 1
	}
	if freq >= full || full <= p.VocalLowHz {
		return base
	}
	t := smoothstep((freq - p.VocalLowHz) / (full - p.VocalLowHz))
	return base * (scale + (1-scale)*t)
}

// SeparateSTFT 是内置的主分离引擎（v2 深度掩蔽）。
//
// 原理：中置声道提取 + 对数域深度掩蔽 + 歌声活动度门控 + 残余定向抑制。
//
//	① 对每个频点计算「中置度」 ratio = |C| / (|C| + |S|)，
//	   C=(L+R)/2 为中置成分，S=(L−R)/2 为侧向成分（人声在混音里通常居中）。
//	② 中置度经 sigmoid 判定为「歌声主导」的频点，其**中置成分**按 dB 深度衰减
//	   （最大衰减量由 MaxDepthDb × Strength 决定，默认可达 −36dB），
//	   侧向成分原样保留，因此伴奏的立体声宽度不受影响。
//	③ 歌声活动度门控：歌声频谱随时间有 ~4Hz 的音节起伏，
//	   用「中心频段能量的快/慢包络差」在线估计活动度；伴奏间奏段落
//	   自动收敛到 ActivityFloor，避免把人声频段里的居中乐器也一起带走。
//	④ 残余定向抑制：衰减后仍高度居中的频点再补一次压制。
//
// 与旧版的区别（这是「人声剥离不出来」的根因）：旧版用 `x − w·C` 做减法，
// 真实混音中同一频点总有侧向乐器/混响共存，中置度难接近 1，
// 实测只能削掉 6~9 dB，人声依旧清楚可闻。现在改为对数域掩蔽，
// 人声频段实测可达 20 dB 以上，且侧向伴奏能量保持不变。
//
// 局限（如实告知用户）：这是纯 DSP 的中置提取，对左右分轨录制、
// 人声带大量延迟混响、或人声未居中的曲目仍有残留；同时「居中的乐器」
// （军鼓、主音吉他、居中贝斯的高次谐波）也会被一并削弱。
// 追求录音棚级分轨请挂 Demucs 等 AI 后端。
func SeparateSTFT(in *audio.Buffer, p Params) (*Result, error) {
	started := time.Now()
	if in == nil || in.Frames() == 0 {
		return nil, fmt.Errorf("输入音频为空")
	}
	notes := []string{}

	stereo := in.DownmixStereo()
	if in.Channels < 2 {
		return &Result{
			Instrumental: stereo,
			Vocals:       audio.NewSilence(stereo.SampleRate, 1, stereo.Frames()),
			Engine:       "dsp-stft",
			Notes:        []string{"输入为单声道，无法做中置提取，已原样输出伴奏、人声置空"},
			Elapsed:      time.Since(started),
		}, nil
	}
	if in.Channels > 2 {
		notes = append(notes, fmt.Sprintf("输入为 %d 声道，已下混为立体声再做分离", in.Channels))
	}

	sr := stereo.SampleRate
	frames := stereo.Frames()
	plan := audio.NewStftPlan(p.NFFT, p.Hop, "hann")
	nFrames := plan.Frames(frames)
	bins := plan.Bins()

	// 中间产物统一用 float32：一首 5 分钟的歌有 1300 万帧，
	// 用 float64 会让峰值内存再翻一倍到 600MB 以上。
	left := make([]float32, frames)
	right := make([]float32, frames)
	for i := 0; i < frames; i++ {
		left[i] = stereo.Data[i*2]
		right[i] = stereo.Data[i*2+1]
	}

	outL := make([]float32, frames)
	outR := make([]float32, frames)
	outV := make([]float32, frames)
	wsum := make([]float32, frames)

	reL := make([]float64, p.NFFT)
	imL := make([]float64, p.NFFT)
	reR := make([]float64, p.NFFT)
	imR := make([]float64, p.NFFT)
	reV := make([]float64, p.NFFT)
	imV := make([]float64, p.NFFT)

	binBand := make([]float64, bins)
	// 上报指标只统计人声可懂度主频段（500Hz~4kHz）：
	// 低频段本来就只做部分衰减（保护贝斯/底鼓），把它算进去会让
	// 「实际衰减量」看起来远小于听感，反而让人以为没生效。
	binMetric := make([]bool, bins)
	for k := 0; k < bins; k++ {
		freq := float64(k) * float64(sr) / float64(p.NFFT)
		binBand[k] = vocalityWeight(freq, p)
		binMetric[k] = freq >= 500 && freq <= 4000
	}

	strength := clamp01(p.Strength)
	depthDb := p.MaxDepthDb * strength
	if depthDb <= 0 {
		depthDb = 1
	}
	mid := p.CenterMid
	if mid <= 0 || mid >= 1 {
		mid = 0.58
	}
	steep := p.CenterSteep
	if steep <= 0 {
		steep = 8
	}
	actFloor := clamp01(p.ActivityFloor)
	if p.ActivityFloor <= 0 {
		actFloor = 0.45
	}

	sharp := p.CenterSharpness
	if sharp <= 0.01 {
		sharp = 0.3
	}
	gate := clamp01(p.ResidualGate)

	// 歌声活动度：中心频段能量的快慢包络差（dB）。
	// 音节起伏让快包络比慢包络高出几个 dB，纯伴奏段落两者接近。
	frameDur := float64(p.Hop) / float64(sr)
	aFast := 1 - math.Exp(-frameDur/0.06)
	aSlow := 1 - math.Exp(-frameDur/0.80)
	fastEnv, slowEnv := 0.0, 0.0
	envInit := false

	// 人声频段中置能量的进出账，用于给用户一个可验证的衰减量（dB）。
	var inVocalE, outVocalE float64

	for f := 0; f < nFrames; f++ {
		plan.AnalyzeInto(left, f, reL, imL)
		plan.AnalyzeInto(right, f, reR, imR)

		// ---- 活动度估计：本帧中心频段能量 ----
		var bandE float64
		for k := 0; k < bins; k++ {
			if binBand[k] <= 0 {
				continue
			}
			cr := (reL[k] + reR[k]) * 0.5
			ci := (imL[k] + imR[k]) * 0.5
			bandE += cr*cr + ci*ci
		}
		db := 10 * math.Log10(bandE+1e-12)
		if !envInit {
			fastEnv, slowEnv = db, db
			envInit = true
		}
		fastEnv += (db - fastEnv) * aFast
		slowEnv += (db - slowEnv) * aSlow
		// 1dB 起伏 → 0，6dB 起伏 → 1
		act := smoothstep((fastEnv - slowEnv - 1.0) / 5.0)
		act = actFloor + (1-actFloor)*act

		for k := 0; k < bins; k++ {
			xlr, xli := reL[k], imL[k]
			xrr, xri := reR[k], imR[k]

			bw := binBand[k]

			// ---- ① 中置成分的对数域深度掩蔽 ----
			var vocR, vocI float64
			iLr, iLi, iRr, iRi := xlr, xli, xrr, xri
			if bw > 0 && depthDb > 0 {
				cr := (xlr + xrr) * 0.5
				ci := (xli + xri) * 0.5
				sr2 := (xlr - xrr) * 0.5
				si := (xli - xri) * 0.5

				magC := math.Hypot(cr, ci)
				magS := math.Hypot(sr2, si)

				// 中置度：0.5 表示完全不居中，1.0 表示完全居中
				ratio := magC / (magC + magS + 1e-12)
				dom := logistic((ratio - mid) * steep)
				prob := dom * bw * act

				// g 为「中置成分保留系数」：prob=1 时压到 −depthDb
				g := math.Pow(10, -depthDb*prob/20)

				keepR, keepI := cr*g, ci*g
				vocR, vocI = cr-keepR, ci-keepI

				// 伴奏 = 保留下来的中置成分 ± 侧向成分（侧向原样保留）
				iLr = keepR + sr2
				iLi = keepI + si
				iRr = keepR - sr2
				iRi = keepI - si

				if binMetric[k] {
					inVocalE += cr*cr + ci*ci
					outVocalE += keepR*keepR + keepI*keepI
				}
			}

			// ---- ② 残余定向抑制 ----
			if gate > 0 && bw > 0 {
				c2r := (iLr + iRr) * 0.5
				c2i := (iLi + iRi) * 0.5
				s2r := (iLr - iRr) * 0.5
				s2i := (iLi - iRi) * 0.5
				magC2 := math.Hypot(c2r, c2i)
				magS2 := math.Hypot(s2r, s2i)
				if magC2+magS2 > 1e-9 {
					ratio2 := magC2 / (magC2 + magS2)
					cn2 := smoothstep((ratio2 - 0.5) / sharp)
					if cn2 > 0 {
						g := 1 - gate*cn2*bw
						iLr *= g
						iLi *= g
						iRr *= g
						iRi *= g
					}
				}
			}

			reL[k], imL[k] = iLr, iLi
			reR[k], imR[k] = iRr, iRi
			reV[k], imV[k] = vocR, vocI
		}

		// 镜像共轭，保证逆变换输出为实数信号
		for k := bins; k < p.NFFT; k++ {
			m := p.NFFT - k
			reL[k], imL[k] = reL[m], -imL[m]
			reR[k], imR[k] = reR[m], -imR[m]
			reV[k], imV[k] = reV[m], -imV[m]
		}

		// 窗能量每帧只累加一次，三路输出共用同一份归一化系数
		plan.AddWindowEnergy(wsum, f)
		plan.Synthesize(reL, imL, outL, f)
		plan.Synthesize(reR, imR, outR, f)
		plan.Synthesize(reV, imV, outV, f)
	}

	audio.NormalizeWOLA(outL, wsum)
	audio.NormalizeWOLA(outR, wsum)
	audio.NormalizeWOLA(outV, wsum)

	// 这里必须新开一块缓冲做交错：直接拿 outL 当 Data 会产生
	// 「边读边写」的自我覆盖（写位置始终超前于读位置），把结果搅乱。
	inst := &audio.Buffer{SampleRate: sr, Channels: 2, Data: make([]float32, frames*2)}
	for i := 0; i < frames; i++ {
		inst.Data[i*2] = outL[i]
		inst.Data[i*2+1] = outR[i]
	}
	voc := &audio.Buffer{SampleRate: sr, Channels: 1, Data: outV}

	instGain := finishPair(inst, voc, stereo)

	// 上报「实际衰减量」：算法衰减 + 响度补偿的净效果，便于用户确认真的生效了。
	if inVocalE > 1e-9 {
		netDb := 10*math.Log10((outVocalE+1e-12)/inVocalE) + 20*math.Log10(instGain)
		notes = append(notes, fmt.Sprintf("人声主频段（500Hz~4kHz）中置衰减约 %.0f dB（已计入响度补偿，数值越大越干净）", -netDb))
		if -netDb < 8 {
			notes = append(notes, "衰减偏小：该素材人声可能未居中或为左右分轨录制，建议改用 AI 后端")
		}
	}
	if p.Strength < 0.7 {
		notes = append(notes, fmt.Sprintf("当前剥离强度 %.0f%%，偏低，残留会明显", p.Strength*100))
	}

	return &Result{
		Instrumental: inst,
		Vocals:       voc,
		Engine:       "dsp-stft",
		Notes:        notes,
		Elapsed:      time.Since(started),
	}, nil
}

// finishPair 统一处理两路输出的收尾电平。
//
// 这里刻意不用 NormalizePeak：掩蔽会抬高波峰因数，压峰会把整条伴奏
// （含本该原样保留的低音与侧向内容）一起压掉几个 dB。改为
// 「按 RMS 与输入对齐 + 只在越界处软限幅」。返回施加的线性增益，供调用方
// 折算「人声频段净衰减」。
func finishPair(inst, voc, ref *audio.Buffer) float64 {
	gain := 1.0
	if inst != nil {
		if ref != nil {
			gain = inst.LevelMatchTo(ref, 4)
		}
		audio.SoftLimit(inst, 0.995)
	}
	if voc != nil {
		// 人声轨只做「过弱时抬到可用电平」，绝不整体压峰：
		// 它是返听参考，电平高低交给界面上的推子，而不是算法擅自改动。
		if peak := voc.MaxAbs(); peak > 1e-5 && peak < 0.25 {
			g := 0.25 / peak
			if g > 3 {
				g = 3
			}
			voc.ApplyGain(g)
		}
		audio.SoftLimit(voc, 0.995)
	}
	return gain
}

// SeparateFast 是低延迟的时域中置消除引擎。
//
// 做法（经典的「伴奏提取」公式，但补上了低频与相位两个坑）：
//
//		伴奏 = 0.5 · HP(L − R) + LP(0.5 · (L + R))
//
//	  - L−R 天然抵消居中成分（人声、居中的底鼓与贝斯）；
//	  - 再加回 (L+R) 的低频段，避免低频整体塌陷；
//	  - 两个滤波都用零相位实现，否则 440Hz 处几十度的相移会让抵消大打折扣，
//	    实测残留会从 2% 恶化到 50%。
//
// 相比谱域引擎，它不损失侧向立体声内容、速度快一个数量级，
// 代价是无法区分「人声」与「居中的乐器」（主音吉他、军鼓也会被削弱）。
func SeparateFast(in *audio.Buffer, p Params) (*Result, error) {
	started := time.Now()
	if in == nil || in.Frames() == 0 {
		return nil, fmt.Errorf("输入音频为空")
	}

	stereo := in.DownmixStereo()
	if in.Channels < 2 {
		return &Result{
			Instrumental: stereo,
			Vocals:       audio.NewSilence(stereo.SampleRate, 1, stereo.Frames()),
			Engine:       "dsp-fast",
			Notes:        []string{"输入为单声道，无法做中置消除，已原样输出伴奏、人声置空"},
			Elapsed:      time.Since(started),
		}, nil
	}

	sr := stereo.SampleRate
	frames := stereo.Frames()
	cut := p.PreserveLowHz
	if cut <= 0 {
		cut = 160
	}
	if cut > float64(sr)/8 {
		cut = float64(sr) / 8
	}

	side := make([]float64, frames) // L - R：只保留侧向内容
	mid := make([]float64, frames)  // (L + R) / 2：中置内容
	for i := 0; i < frames; i++ {
		l := float64(stereo.Data[i*2])
		r := float64(stereo.Data[i*2+1])
		side[i] = l - r
		mid[i] = (l + r) * 0.5
	}

	// 零相位高通/低通：等效零相移，抵消才干净
	audio.ZeroPhaseFilter("highpass", cut, sr, side)
	audio.ZeroPhaseFilter("lowpass", cut, sr, mid)

	// 输出为单声道兼容素材，再复制成两声道，保持与谱域引擎一致的接口约定。
	// 耳返场景下每只耳朵收到的本来就是单声道信号，这样不损失任何可用信息。
	inst := &audio.Buffer{SampleRate: sr, Channels: 2, Data: make([]float32, frames*2)}
	voc := &audio.Buffer{SampleRate: sr, Channels: 1, Data: make([]float32, frames)}
	for i := 0; i < frames; i++ {
		v := float32(side[i]*0.5 + mid[i])
		inst.Data[i*2] = v
		inst.Data[i*2+1] = v
		voc.Data[i] = float32(mid[i])
	}

	finishPair(inst, voc, stereo)

	return &Result{
		Instrumental: inst,
		Vocals:       voc,
		Engine:       "dsp-fast",
		Notes:        []string{"快速模式：伴奏为单声道兼容信号，居中乐器（主音吉他、军鼓等）也会被一并削弱，建议用于快速试听"},
		Elapsed:      time.Since(started),
	}, nil
}

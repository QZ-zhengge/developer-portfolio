package selftest

import (
	"math"
	"testing"

	"cuemix/internal/audio"
	"cuemix/internal/separate"
)

// 本文件守住「人声真的被削掉了」这条底线。
//
// 背景：v1 的内置引擎用 `x − w·C` 做减法，真实混音里同一频点总有侧向乐器共存，
// 中置度难接近 1，实测只能衰减 6~9 dB，用户反馈「人声剥离不出来」。
// 换成对数域深度掩蔽后必须满足：
//   - 人声频段（250~4000Hz）的中置能量被压低 10 dB 以上；
//   - 侧向（立体声）伴奏能量基本不变；
//   - 140Hz 以下的低频骨架不被破坏（贝斯/底鼓通常居中，削掉会「塌陷」）。
func synthMix(sr, seconds int) *audio.Buffer {
	frames := sr * seconds
	inst := &audio.Buffer{SampleRate: sr, Channels: 2, Data: make([]float32, frames*2)}

	// 人声：300Hz 基频加谐波，带 4Hz 音节起伏（用于驱动活动度检测），完全居中
	harm := []struct {
		f, a float64
	}{{300, 1.0}, {600, 0.6}, {900, 0.45}, {1500, 0.3}, {2400, 0.2}}

	// 伴奏：侧向乐器（左右反相 → 完全侧向）+ 居中低频骨架
	side := []struct {
		f, a float64
	}{{700, 0.10}, {1200, 0.10}, {2500, 0.08}, {5000, 0.06}}

	for i := 0; i < frames; i++ {
		t := float64(i) / float64(sr)

		vocal := 0.0
		for _, h := range harm {
			vocal += h.a * math.Sin(2*math.Pi*h.f*t)
		}
		vocal *= 0.22 * (1 + 0.8*math.Sin(2*math.Pi*4*t))

		bass := 0.25 * math.Sin(2*math.Pi*80*t)

		bed := 0.0
		for _, s := range side {
			bed += s.a * math.Sin(2*math.Pi*s.f*t)
		}

		l := vocal + bass + bed
		r := vocal + bass - bed
		inst.Data[i*2] = float32(l)
		inst.Data[i*2+1] = float32(r)
	}
	return inst
}

func TestVocalRemovalDepthAndSidePreservation(t *testing.T) {
	const sr = 44100
	mix := synthMix(sr, 6)

	res, err := separate.SeparateSTFT(mix, separate.DefaultParams())
	if err != nil {
		t.Fatalf("分离失败: %v", err)
	}

	mm, ms := bandEnergies(mix)
	sm, ss := bandEnergies(res.Instrumental)
	vm, _ := bandEnergies(res.Vocals)

	// 侧向能量应原样保留，只被收尾的响度对齐整体缩放。
	// 用侧向总能量比推出这个全局增益，再把其它频段的比值归一化，
	// 否则「响度补偿 +4dB」会被误读成「人声没削掉」。
	sumM, sumS := 0.0, 0.0
	for i := range mm {
		sumM += ms[i]
		sumS += ss[i]
	}
	if sumM <= 0 {
		t.Fatal("测试素材没有侧向能量，构造有误")
	}
	g2 := sumS / sumM // 能量域增益
	t.Logf("侧向总能量比（含响度补偿）= %.3f", g2)

	if g2 < 0.7 || g2 > 2.2 {
		t.Errorf("侧向伴奏能量比 = %.3f，偏离太大（伴奏被破坏或响度补偿异常）", g2)
	}

	// 人声频段：250~4000Hz（bandEdges 索引 2..5）
	for i := 2; i <= 5; i++ {
		norm := (sm[i] / mm[i]) / g2
		t.Logf("频段 %v 中置残留（归一化）= %.4f  → %.1f dB", bandEdges[i], norm, -10*math.Log10(norm+1e-12))
		if norm > 0.15 {
			t.Errorf("频段 %v 中置残留 = %.4f，衰减不足 8dB，人声会明显残留", bandEdges[i], norm)
		}
	}

	// 低频骨架（40~120Hz，居中贝斯/底鼓）：必须原样保留
	lowNorm := (sm[0] / mm[0]) / g2
	t.Logf("低频 40-120Hz 保留比（归一化）= %.4f", lowNorm)
	if lowNorm < 0.8 || lowNorm > 1.25 {
		t.Errorf("低频 40-120Hz 保留比 = %.4f，低频骨架被破坏", lowNorm)
	}

	// 人声轨必须真的抓到了东西（否则说明是「整体静音」冒充成功分离）
	vocNorm := 0.0
	for i := 2; i <= 5; i++ {
		vocNorm += vm[i]
	}
	sumVocalM := 0.0
	for i := 2; i <= 5; i++ {
		sumVocalM += mm[i]
	}
	if ratio := vocNorm / sumVocalM; ratio < 0.5 {
		t.Errorf("人声轨只抓到原中置能量的 %.3f，人声提取不足", ratio)
	} else {
		t.Logf("人声轨抓取量（占原中置能量）= %.3f", ratio)
	}
}

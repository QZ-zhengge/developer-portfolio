package selftest

import (
	"fmt"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"cuemix/internal/audio"
	"cuemix/internal/separate"
)

// 该文件是一组「真实素材」诊断，只在设置了 CUE_MEDIA_DIR 时才运行：
//
//	CUE_MEDIA_DIR=E:\song\cuemix\build\bin\CueMixData\media go test ./internal/selftest -run TestRealMaterial -v
//
// 目的是把「重采样」「STFT 框架」「分离算法」三个变量分开量，
// 而不是只看最终产物猜原因。

var bandEdges = [][2]float64{
	{40, 120}, {120, 250}, {250, 500}, {500, 1000},
	{1000, 2000}, {2000, 4000}, {4000, 8000}, {8000, 16000},
}

func realSource(t *testing.T) string {
	dir := os.Getenv("CUE_MEDIA_DIR")
	if dir == "" {
		t.Skip("未设置 CUE_MEDIA_DIR，跳过真实素材诊断")
	}
	matches, _ := filepath.Glob(filepath.Join(dir, "*_source.mp3"))
	if len(matches) == 0 {
		t.Skip("目录下没有 *_source.mp3")
	}
	return matches[0]
}

// bandEnergies 返回各倍频程中置/侧向能量。
func bandEnergies(b *audio.Buffer) (mid, side []float64) {
	mid = make([]float64, len(bandEdges))
	side = make([]float64, len(bandEdges))

	s := b.DownmixStereo()
	sr := b.SampleRate
	const n = 4096
	hop := 2048
	frames := b.Frames()

	plan := audio.NewStftPlan(n, hop, "hann")
	re := make([]float64, n)
	im := make([]float64, n)
	midSig := make([]float32, frames)
	sideSig := make([]float32, frames)
	for i := 0; i < frames; i++ {
		l := s.Data[i*2]
		r := s.Data[i*2+1]
		midSig[i] = (l + r) * 0.5
		sideSig[i] = (l - r) * 0.5
	}

	accum := func(sig []float32, dst []float64) {
		for f := 0; f < plan.Frames(frames); f++ {
			plan.AnalyzeInto(sig, f, re, im)
			for k := 1; k < plan.Bins(); k++ {
				freq := float64(k) * float64(sr) / float64(n)
				p := re[k]*re[k] + im[k]*im[k]
				for bi, e := range bandEdges {
					if freq >= e[0] && freq < e[1] {
						dst[bi] += p
						break
					}
				}
			}
		}
	}
	accum(midSig, mid)
	accum(sideSig, side)
	return mid, side
}

func ratios(a, b []float64) []float64 {
	out := make([]float64, len(a))
	for i := range a {
		if b[i] > 0 {
			out[i] = a[i] / b[i]
		}
	}
	return out
}

func fmt3(v []float64) string {
	var sb strings.Builder
	for _, x := range v {
		fmt.Fprintf(&sb, "%7.3f", x)
	}
	return sb.String()
}

func rmsOf(b *audio.Buffer) float64 {
	d := b.DownmixStereo().Data
	var s float64
	for _, v := range d {
		s += float64(v) * float64(v)
	}
	if len(d) == 0 {
		return 0
	}
	return math.Sqrt(s / float64(len(d)))
}

// TestRealMaterialPipelineBreakdown 分四步定位能量损失来源。
func TestRealMaterialPipelineBreakdown(t *testing.T) {
	src := realSource(t)
	t.Logf("素材: %s", src)
	t.Logf("%-22s %s", "频段(Hz)", "    40-120 120-250 250-500  500-1k   1k-2k   2k-4k   4k-8k  8k-16k")

	a, err := audio.Decode(src, 0, "")
	if err != nil {
		t.Fatalf("解码失败: %v", err)
	}
	t.Logf("① 原样解码  %dHz rms=%.4f 声道=%d", a.SampleRate, rmsOf(a), a.Channels)

	b := audio.Resample(a, 44100)
	t.Logf("② 重采样    %dHz rms=%.4f", b.SampleRate, rmsOf(b))
	am, as := bandEnergies(a)
	bm, bs := bandEnergies(b)
	t.Logf("%-22s %s", "重采样·中置比", fmt3(ratios(bm, am)))
	t.Logf("%-22s %s", "重采样·侧向比", fmt3(ratios(bs, as)))

	idp := separate.DefaultParams()
	idp.Strength = 0
	idp.ResidualGate = 0
	idRes, err := separate.SeparateSTFT(b, idp)
	if err != nil {
		t.Fatalf("恒等往返失败: %v", err)
	}
	im2, is2 := bandEnergies(idRes.Instrumental)
	t.Logf("%-22s %s", "③ 框架往返·中置比", fmt3(ratios(im2, bm)))
	t.Logf("%-22s %s", "③ 框架往返·侧向比", fmt3(ratios(is2, bs)))

	p := separate.DefaultParams()
	p.Strength = 0.8
	res, err := separate.SeparateSTFT(b, p)
	if err != nil {
		t.Fatalf("分离失败: %v", err)
	}
	sm, ss := bandEnergies(res.Instrumental)
	t.Logf("%-22s %s", "④ 实际分离·中置比", fmt3(ratios(sm, bm)))
	t.Logf("%-22s %s", "④ 实际分离·侧向比", fmt3(ratios(ss, bs)))
	vm, _ := bandEnergies(res.Vocals)
	t.Logf("%-22s %s", "④ 人声轨·中置比", fmt3(ratios(vm, bm)))

	for i, r := range ratios(is2, bs) {
		if math.Abs(r-1) > 0.05 {
			t.Errorf("框架恒等往返在频段 %v 的侧向能量比 = %.3f，偏离 1 太多（框架本身有损）",
				bandEdges[i], r)
		}
	}
}

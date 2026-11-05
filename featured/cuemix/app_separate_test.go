package main

import (
	"math"
	"path/filepath"
	"testing"

	"cuemix/internal/appdir"
	"cuemix/internal/audio"
	"cuemix/internal/separate"
)

// TestSeparateWritesCleanInstrumental 是「人声剥离」的端到端底线。
//
// 背景：内置引擎 v1 用 `x − w·C` 做减法，真实混音里只衰减 6~9 dB，
// 用户反馈「人声剥离不出来」。这个测试直接走 App.Separate 的完整链路
// （解码 → 分离 → 写盘），再**从磁盘读回成品 WAV** 做频段能量断言，
// 而不是相信函数返回值——只看返回值会漏掉「文件写错/写的是原曲」这类问题。
func TestSeparateWritesCleanInstrumental(t *testing.T) {
	media := t.TempDir()
	out := t.TempDir()
	paths := &appdir.Paths{Root: media, Media: media, Output: out, Logs: media}
	cfg := appdir.DefaultConfig()
	cfg.SepStrength = 1
	a := NewApp("", paths, cfg)
	// 刻意不注入 ctx：Wails 的事件上下文只能在宿主生命周期里拿到，
	// 测试里留空正好顺带守住「ctx 未注入时不能 panic」这条底线。

	// 造一段 4 秒立体声素材：居中「人声」（300/900/2400Hz 带 4Hz 音节起伏）
	// + 侧向伴奏（左右反相）+ 居中低频骨架
	sr := 44100
	frames := sr * 4
	mix := &audio.Buffer{SampleRate: sr, Channels: 2, Data: make([]float32, frames*2)}
	for i := 0; i < frames; i++ {
		tt := float64(i) / float64(sr)
		vocal := 0.22 * (1 + 0.8*math.Sin(2*math.Pi*4*tt)) * (math.Sin(2*math.Pi*300*tt) +
			0.6*math.Sin(2*math.Pi*900*tt) + 0.35*math.Sin(2*math.Pi*2400*tt))
		bass := 0.25 * math.Sin(2*math.Pi*80*tt)
		bed := 0.10 * math.Sin(2*math.Pi*1200*tt)
		mix.Data[i*2] = float32(vocal + bass + bed)
		mix.Data[i*2+1] = float32(vocal + bass - bed)
	}
	srcRel := "e2e_source.wav"
	if err := audio.WriteWAV32F(filepath.Join(media, srcRel), mix); err != nil {
		t.Fatalf("写入测试素材失败: %v", err)
	}

	a.current = &Imported{ID: "e2e", PlaybackRel: srcRel}

	res := a.Separate(SeparateRequest{Backend: "dsp-stft", Strength: 1, ExportWAV: true})
	if !res.OK {
		t.Fatalf("分离失败: %s", res.Error)
	}
	if res.SepVersion != separate.Version {
		t.Errorf("结果里的引擎版本 = %d，期望 %d（前端靠它识别陈旧伴奏）", res.SepVersion, separate.Version)
	}
	for _, n := range res.Notes {
		t.Logf("note: %s", n)
	}

	// 关键：从磁盘读回成品，而不是用内存里的结果
	inst, err := audio.ReadWAV(filepath.Join(media, res.InstrumentalRel))
	if err != nil {
		t.Fatalf("读回伴奏失败: %v", err)
	}
	if inst.Frames() != mix.Frames() {
		t.Fatalf("伴奏长度 %d 与原曲 %d 不一致", inst.Frames(), mix.Frames())
	}

	// 逐段比较「中置成分」能量（500~3000Hz 用 Goertzel 精确测三个谐波）
	off := sr / 2
	length := sr
	midOf := func(b *audio.Buffer) []float32 {
		o := make([]float32, b.Frames())
		for i := 0; i < b.Frames(); i++ {
			o[i] = (b.Data[i*2] + b.Data[i*2+1]) / 2
		}
		return o
	}
	goertzelOf := func(b *audio.Buffer, f float64) float64 {
		return goertzelE2E(midOf(b), off, length, f, sr)
	}

	srcRMS := 0.0
	instRMS := inst.RMS()
	mixRMS := mix.RMS()
	ratio := instRMS / mixRMS
	t.Logf("整体电平：原曲 %.4f / 伴奏 %.4f（%.2f 倍）", mixRMS, instRMS, ratio)
	srcRMS = ratio

	for _, f := range []float64{300, 900, 2400} {
		before := goertzelOf(mix, f)
		after := goertzelOf(inst, f)
		db := 20 * math.Log10((after/srcRMS)/(before+1e-12)+1e-12)
		t.Logf("人声谐波 %.0fHz：原曲 %.4f / 伴奏 %.4f → 衰减 %.1f dB", f, before, after, -db)
		if -db < 8 {
			t.Errorf("人声 %.0fHz 只衰减 %.1f dB，剥离力度不足（期望 >=8dB）", f, -db)
		}
	}

	// 80Hz 低频骨架（居中）必须保住
	bassBefore := goertzelOf(mix, 80)
	bassAfter := goertzelOf(inst, 80)
	if bassBefore > 0 {
		keep := bassAfter / srcRMS / (bassBefore / 1.0)
		t.Logf("低频 80Hz 保留：%.4f → %.4f（%.0f%%）", bassBefore, bassAfter, keep*100)
		if keep < 0.85 {
			t.Errorf("80Hz 低频被误伤：仅保留 %.0f%%，期望 >=85%%", keep*100)
		}
	}
}

// goertzelE2E 用 Goertzel 算法测单频能量（避免引入新的依赖）。
func goertzelE2E(data []float32, off, n int, freq float64, sr int) float64 {
	if off+n > len(data) {
		return 0
	}
	w := 2 * math.Pi * freq / float64(sr)
	c := 2 * math.Cos(w)
	s1, s2 := 0.0, 0.0
	for i := 0; i < n; i++ {
		s0 := float64(data[off+i]) + c*s1 - s2
		s2, s1 = s1, s0
	}
	re := s1 - s2*math.Cos(w)
	im := s2 * math.Sin(w)
	return math.Hypot(re, im) / float64(n)
}

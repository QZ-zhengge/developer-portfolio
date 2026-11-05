package main

import (
	"math"
	"os"
	"path/filepath"
	"testing"

	"cuemix/internal/appdir"
	"cuemix/internal/audio"
	"cuemix/internal/metronome"
)

// TestExportMixLeftChannelAudible 守住「左声道必须真的有耳返内容」。
//
// 历史上这里出过两次事故：
//  1. 节拍音轨生成 panic → includeClick 恒为 false → 左母线为空 → 导出得到哑音左声道；
//  2. 单声道降级策略被无条件套用 → iemGain 被置 0 → 播放时左耳彻底无声。
//
// 因此这里直接对导出的成品做声道能量断言，而不是只看函数返回值。
func TestExportMixLeftChannelAudible(t *testing.T) {
	media := t.TempDir()
	out := t.TempDir()
	paths := &appdir.Paths{Root: media, Media: media, Output: out, Logs: media}
	cfg := appdir.DefaultConfig()
	a := NewApp("", paths, cfg)

	// 造一段 3 秒的立体声「伴奏」：侧向内容 + 居中内容
	sr := 44100
	frames := sr * 3
	inst := &audio.Buffer{SampleRate: sr, Channels: 2, Data: make([]float32, frames*2)}
	for i := 0; i < frames; i++ {
		side := float32(0.25 * math.Sin(2*math.Pi*1200*float64(i)/float64(sr)))
		mid := float32(0.20 * math.Sin(2*math.Pi*300*float64(i)/float64(sr)))
		inst.Data[i*2] = side + mid
		inst.Data[i*2+1] = -side + mid
	}
	rel := "test_inst.wav"
	if err := audio.WriteWAV32F(filepath.Join(media, rel), inst); err != nil {
		t.Fatalf("写入测试伴奏失败: %v", err)
	}

	// 导入状态：ExportMix 需要 current 与时长
	a.current = &Imported{ID: "t", PlaybackRel: rel}
	a.lastDuration = 3
	a.lastSampleRate = sr

	res := a.ExportMix(ExportRequest{
		FileName:        "左声道自检",
		Format:          "wav",
		DurationSec:     3,
		IncludeInst:     true,
		IncludeClick:    true,
		ClickGain:       0.6,
		InstGain:        1,
		InstrumentalRel: rel,
		Metronome:       metronome.Spec{BPM: 120, BeatsPerBar: 4, Subdivision: 1, AccentFirst: true, Gain: 1},
	})
	if !res.OK {
		t.Fatalf("导出失败: %s", res.Error)
	}
	f, err := os.Open(res.Path)
	if err != nil {
		t.Fatalf("产物不存在: %v", err)
	}
	f.Close()

	mix, err := audio.ReadWAV(res.Path)
	if err != nil {
		t.Fatalf("读取产物失败: %v", err)
	}
	if mix.Channels != 2 {
		t.Fatalf("产物必须是双声道，实际 %d", mix.Channels)
	}

	var lSum, rSum float64
	for i := 0; i < mix.Frames(); i++ {
		l := float64(mix.Data[i*2])
		r := float64(mix.Data[i*2+1])
		lSum += l * l
		rSum += r * r
	}
	lRMS := math.Sqrt(lSum / float64(mix.Frames()))
	rRMS := math.Sqrt(rSum / float64(mix.Frames()))

	t.Logf("左声道 RMS=%.5f  右声道 RMS=%.5f", lRMS, rRMS)
	if lRMS < 1e-3 {
		t.Fatalf("左声道几乎无声（RMS=%.6f），耳返母线内容没有渲染进去", lRMS)
	}
	if rRMS < 1e-3 {
		t.Fatalf("右声道几乎无声（RMS=%.6f），伴奏没有渲染进去", rRMS)
	}
	// 节拍器只应出现在左声道：右声道不应含有它的能量峰值关联（简单判据：两路不同）
	if math.Abs(lRMS-rRMS) < 1e-6 {
		t.Fatalf("左右声道能量完全相同（%.6f），说明没有分送", lRMS)
	}
}

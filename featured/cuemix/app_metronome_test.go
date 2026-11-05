package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"cuemix/internal/appdir"
	"cuemix/internal/metronome"
)

// TestBuildMetronomeEndToEnd 复现前端调用 BuildMetronome 的完整链路。
func TestBuildMetronomeEndToEnd(t *testing.T) {
	media := t.TempDir()
	paths := &appdir.Paths{Root: media, Media: media, Logs: media}
	cfg := appdir.DefaultConfig()
	a := NewApp("", paths, cfg)

	res := a.BuildMetronome(
		metronome.Spec{BPM: 100, BeatsPerBar: 4, Subdivision: 1, AccentFirst: true, Gain: 1},
		309.5,
		"dae1355ceb4e",
	)
	if res.Error != "" {
		t.Fatalf("BuildMetronome 返回错误: %s", res.Error)
	}
	full := filepath.Join(media, filepath.FromSlash(res.Rel))
	fi, err := os.Stat(full)
	if err != nil {
		t.Fatalf("音轨文件未落盘 %s: %v", full, err)
	}
	if fi.Size() < 1000 {
		t.Fatalf("音轨文件过小: %d bytes", fi.Size())
	}
	t.Logf("OK rel=%s size=%d dur=%.1fs clicks=%d", res.Rel, fi.Size(), res.DurationSec, res.ClickCount)
}

// TestBuildMetronomeFrontendPayload 用前端真实发送的 JSON 载荷走一遍，
// 防止 Spec 的 json tag 与前端字段名不一致导致「参数静默丢失」。
func TestBuildMetronomeFrontendPayload(t *testing.T) {
	raw := `{"bpm":128,"beatsPerBar":3,"subdivision":2,"accentFirst":false,
	         "duration":10,"sampleRate":44100,"offsetSec":0,"gain":1}`
	var spec metronome.Spec
	if err := json.Unmarshal([]byte(raw), &spec); err != nil {
		t.Fatalf("载荷解析失败: %v", err)
	}
	if spec.BPM != 128 || spec.BeatsPerBar != 3 || spec.Subdivision != 2 || spec.AccentFirst {
		t.Fatalf("字段未正确映射: %+v", spec)
	}

	media := t.TempDir()
	a := NewApp("", &appdir.Paths{Root: media, Media: media, Logs: media}, appdir.DefaultConfig())
	res := a.BuildMetronome(spec, 10, "曲目 / 测试?")
	if res.Error != "" {
		t.Fatalf("BuildMetronome 返回错误: %s", res.Error)
	}
	if res.BPM != 128 || res.BeatsPerBar != 3 {
		t.Fatalf("结果参数不符: %+v", res)
	}
	// 10s / (60/128/2) = 约 43 下
	if res.ClickCount < 40 || res.ClickCount > 46 {
		t.Fatalf("拍点数异常: %d", res.ClickCount)
	}
	if _, err := os.Stat(filepath.Join(media, filepath.FromSlash(res.Rel))); err != nil {
		t.Fatalf("文件名含非法字符未清洗或未落盘: %s", res.Rel)
	}
}

// TestSafeRelName 守住「非法字符必须成对替换」——
// 曾经因为 `"?"` 漏了替换目标导致 strings.NewReplacer 参数为奇数，
// 每次调用都 panic（节拍器生成、试听导出、混音导出全部受影响）。
func TestSafeRelName(t *testing.T) {
	cases := []struct{ in, want string }{
		{`a/b\c:d*e?f"g<h>i|j`, "a_b_c_d_e_f_g_h_i_j"},
		{"黄霄雲 - 烟火里的尘埃", "黄霄雲 - 烟火里的尘埃"},
		{"   ", "unnamed"},
		{"", "unnamed"},
	}
	for _, c := range cases {
		if got := safeRelName(c.in); got != c.want {
			t.Errorf("safeRelName(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

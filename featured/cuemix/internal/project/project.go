// Package project 管理工程文件与编导提示表。
//
// 一个工程 = 一首歌的伴奏/人声分轨 + 节拍器参数 + 编导提示时间线。
// 存成 projects/<name>.cuemix.json，纯文本便于版本管理和手工编辑。
package project

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"

	"cuemix/internal/metronome"
)

// CueKind 决定编导提示以什么方式送出。
const (
	CueVoice = "voice" // TTS 语音播报（最常用）
	CueBeep  = "beep"  // 提示音，不需要文字
	CueText  = "text"  // 只显示文字，不出声（舞台提词）
)

// Cue 是时间线上的一条编导提示，最终只送进左声道耳返母线。
type Cue struct {
	ID       string  `json:"id"`
	TimeSec  float64 `json:"timeSec"`
	Text     string  `json:"text"`
	Kind     string  `json:"kind"`
	Voice    string  `json:"voice"`
	Rate     int     `json:"rate"`
	Gain     float64 `json:"gain"`
	Enabled  bool    `json:"enabled"`
	AudioRel string  `json:"audioRel"` // media/ 下的合成结果文件名
}

// Project 是完整工程状态。
type Project struct {
	ID        string `json:"id"`
	Name      string `json:"name"`
	CreatedAt string `json:"createdAt"`
	UpdatedAt string `json:"updatedAt"`

	SourcePath  string `json:"sourcePath"`
	SourceName  string `json:"sourceName"`
	WasNCM      bool   `json:"wasNCM"`
	InnerFormat string `json:"innerFormat"`

	SampleRate  int     `json:"sampleRate"`
	DurationSec float64 `json:"durationSec"`

	// 相对 media/ 的文件名，便于整个数据目录搬家
	InstrumentalRel string `json:"instrumentalRel"`
	VocalRel        string `json:"vocalRel"`
	PlaybackRel     string `json:"playbackRel"` // 送右声道的伴奏源（可能直接是原曲）

	Engine       string         `json:"engine"`
	SeparationAt string         `json:"separationAt"`
	Notes        []string       `json:"notes"`
	Metronome    metronome.Spec `json:"metronome"`
	Cues         []Cue          `json:"cues"`
}

// Summary 是列表视图用的精简信息。
type Summary struct {
	ID          string  `json:"id"`
	Name        string  `json:"name"`
	SourceName  string  `json:"sourceName"`
	DurationSec float64 `json:"durationSec"`
	CueCount    int     `json:"cueCount"`
	UpdatedAt   string  `json:"updatedAt"`
	File        string  `json:"file"`
}

// NewID 生成短随机 ID。
func NewID() string {
	b := make([]byte, 6)
	if _, err := rand.Read(b); err != nil {
		return fmt.Sprintf("%d", time.Now().UnixNano())
	}
	return hex.EncodeToString(b)
}

// New 创建一个空工程。
func New(name string) *Project {
	now := time.Now().Format(time.RFC3339)
	return &Project{
		ID:        NewID(),
		Name:      name,
		CreatedAt: now,
		UpdatedAt: now,
		Metronome: metronome.DefaultSpec(),
		Cues:      []Cue{},
	}
}

// AddCue 插入一条提示并按时间排序。
func (p *Project) AddCue(c Cue) Cue {
	if c.ID == "" {
		c.ID = NewID()
	}
	if c.Kind == "" {
		c.Kind = CueVoice
	}
	if c.Gain <= 0 {
		c.Gain = 1
	}
	p.Cues = append(p.Cues, c)
	sort.SliceStable(p.Cues, func(i, j int) bool { return p.Cues[i].TimeSec < p.Cues[j].TimeSec })
	return c
}

// RemoveCue 删除指定提示。
func (p *Project) RemoveCue(id string) bool {
	for i, c := range p.Cues {
		if c.ID == id {
			p.Cues = append(p.Cues[:i], p.Cues[i+1:]...)
			return true
		}
	}
	return false
}

// UpdateCue 就地更新一条提示（按 ID 匹配），返回是否命中。
func (p *Project) UpdateCue(c Cue) bool {
	for i := range p.Cues {
		if p.Cues[i].ID == c.ID {
			p.Cues[i] = c
			sort.SliceStable(p.Cues, func(a, b int) bool { return p.Cues[a].TimeSec < p.Cues[b].TimeSec })
			return true
		}
	}
	return false
}

// Save 写入工程文件。文件名取自工程名的安全化结果。
func (p *Project) Save(dir string) (string, error) {
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return "", err
	}
	p.UpdatedAt = time.Now().Format(time.RFC3339)
	data, err := json.MarshalIndent(p, "", "  ")
	if err != nil {
		return "", err
	}
	path := filepath.Join(dir, safeFileName(p.Name)+".cuemix.json")
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, data, 0o644); err != nil {
		return "", err
	}
	return path, os.Rename(tmp, path)
}

// Load 读取工程文件。
func Load(path string) (*Project, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var p Project
	if err := json.Unmarshal(data, &p); err != nil {
		return nil, fmt.Errorf("工程文件格式错误: %w", err)
	}
	if p.ID == "" {
		p.ID = NewID()
	}
	if p.Cues == nil {
		p.Cues = []Cue{}
	}
	return &p, nil
}

// List 列出目录下所有工程的摘要，按更新时间倒序。
func List(dir string) ([]Summary, error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		if os.IsNotExist(err) {
			return []Summary{}, nil
		}
		return nil, err
	}
	// 注意：必须初始化为空切片而不是 var out []Summary。
	// Go 的 nil 切片会被 JSON 序列化成 null，前端拿到 null 后
	// 读 .length 会抛 TypeError，把整个 Vue 渲染树打崩（黑屏）。
	out := []Summary{}
	for _, e := range entries {
		if e.IsDir() || !strings.HasSuffix(e.Name(), ".cuemix.json") {
			continue
		}
		p, err := Load(filepath.Join(dir, e.Name()))
		if err != nil {
			continue // 跳过损坏文件，不阻塞列表
		}
		out = append(out, Summary{
			ID: p.ID, Name: p.Name, SourceName: p.SourceName,
			DurationSec: p.DurationSec, CueCount: len(p.Cues),
			UpdatedAt: p.UpdatedAt, File: e.Name(),
		})
	}
	sort.Slice(out, func(i, j int) bool { return out[i].UpdatedAt > out[j].UpdatedAt })
	return out, nil
}

// Delete 删除工程文件。
func Delete(dir, id string) error {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return err
	}
	for _, e := range entries {
		if e.IsDir() || !strings.HasSuffix(e.Name(), ".cuemix.json") {
			continue
		}
		p, err := Load(filepath.Join(dir, e.Name()))
		if err != nil || p.ID != id {
			continue
		}
		return os.Remove(filepath.Join(dir, e.Name()))
	}
	return fmt.Errorf("未找到该工程")
}

func safeFileName(s string) string {
	repl := strings.NewReplacer(`\`, "_", "/", "_", ":", "_", "*", "_",
		"?", "_", `"`, "_", "<", "_", ">", "_", "|", "_")
	s = strings.TrimSpace(repl.Replace(s))
	s = strings.TrimRight(s, ". ")
	if s == "" {
		s = "untitled"
	}
	return s
}

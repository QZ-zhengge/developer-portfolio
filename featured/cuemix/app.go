package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"

	wruntime "github.com/wailsapp/wails/v2/pkg/runtime"

	"cuemix/internal/appdir"
	"cuemix/internal/audio"
	"cuemix/internal/metronome"
	"cuemix/internal/mixer"
	"cuemix/internal/ncm"
	"cuemix/internal/project"
	"cuemix/internal/separate"
	"cuemix/internal/tts"
)

const appVersion = "1.0.0"

// App 是所有暴露给前端的方法的宿主。
type App struct {
	ctx     context.Context
	paths   *appdir.Paths
	cfg     *appdir.Config
	tts     *tts.Engine
	exePath string

	mu      sync.Mutex
	cancel  context.CancelFunc
	current *Imported

	// 前端用 decodeAudioData 解析后回填的真实参数，
	// 这样 Go 侧不必为了拿时长而先解码一遍整首歌。
	lastDuration   float64
	lastSampleRate int
	lastChannels   int
}

// NewApp 构造应用实例。
func NewApp(exePath string, paths *appdir.Paths, cfg *appdir.Config) *App {
	return &App{
		paths:   paths,
		cfg:     cfg,
		tts:     tts.NewEngine(filepath.Join(paths.Cache, "tts")),
		exePath: exePath,
	}
}

// Startup 由 Wails 在窗口创建后调用。
func (a *App) Startup(ctx context.Context) {
	a.ctx = ctx
	a.Log("info", fmt.Sprintf("go startup ok, dataDir=%s, webviewUserDir=%s", a.paths.Root, a.paths.Webview))
}

// ---------------------------------------------------------------
// 基本信息
// ---------------------------------------------------------------

// AppInfo 描述运行环境，前端启动时第一件事就是取它。
type AppInfo struct {
	Version     string `json:"version"`
	ProductName string `json:"productName"`
	DataDir     string `json:"dataDir"`
	MediaDir    string `json:"mediaDir"`
	OutputDir   string `json:"outputDir"`
	ProjectsDir string `json:"projectsDir"`
	CacheDir    string `json:"cacheDir"`
	ConfigFile  string `json:"configFile"`
	Fallback    bool   `json:"fallback"`
	RootCause   string `json:"rootCause"`
	ExePath     string `json:"exePath"`
	Platform    string `json:"platform"`
	DirCreated  bool   `json:"dirCreated"`
}

// Info 返回运行环境信息。
func (a *App) Info() AppInfo {
	return AppInfo{
		Version:     appVersion,
		ProductName: "CueMix 耳返工作台",
		DataDir:     a.paths.Root,
		MediaDir:    a.paths.Media,
		OutputDir:   a.paths.Output,
		ProjectsDir: a.paths.Projects,
		CacheDir:    a.paths.Cache,
		ConfigFile:  a.paths.ConfigPath(),
		Fallback:    a.paths.Fallback,
		RootCause:   a.paths.RootCause,
		ExePath:     a.exePath,
		Platform:    runtime.GOOS,
		DirCreated:  true,
	}
}

// Capabilities 返回各扩展能力的可用情况。
type Capabilities struct {
	FFmpegPath    string             `json:"ffmpegPath"`
	FFmpegOK      bool               `json:"ffmpegOk"`
	TTSOK         bool               `json:"ttsOk"`
	Voices        []tts.Voice        `json:"voices"`
	Backends      []separate.Backend `json:"backends"`
	BuiltinDecode []string           `json:"builtinDecode"`
}

// Capabilities 探测外部依赖。
func (a *App) Capabilities() Capabilities {
	caps := Capabilities{
		BuiltinDecode: audio.SupportedBuiltin,
	}
	caps.FFmpegPath = a.cfg.FFmpegPath
	if caps.FFmpegPath == "" {
		caps.FFmpegPath = audio.FindFFmpeg()
	}
	caps.FFmpegOK = audio.ProbeFFmpeg(caps.FFmpegPath)
	caps.TTSOK = a.tts.Available()
	caps.Voices = a.tts.ListVoices()

	backends := separate.DetectBackends(separate.BackendOptions{
		PythonPath:   a.cfg.PythonPath,
		DemucsModel:  a.cfg.DemucsModel,
		CustomCmd:    a.cfg.CustomCmd,
		HTTPEndpoint: a.cfg.HTTPEndpoint,
	})
	separate.SortBackends(backends)
	caps.Backends = backends
	return caps
}

// DetectFFmpeg 在常见位置搜索 ffmpeg 并写回配置。
func (a *App) DetectFFmpeg() (string, error) {
	p := audio.FindFFmpeg()
	if p == "" {
		return "", fmt.Errorf("未找到 ffmpeg。可下载后把 ffmpeg.exe 路径填进设置，或将其加入系统 PATH")
	}
	a.cfg.FFmpegPath = p
	return p, a.cfg.Save(a.paths)
}

// ---------------------------------------------------------------
// 配置
// ---------------------------------------------------------------

// GetConfig 返回当前配置副本。
func (a *App) GetConfig() appdir.Config { return *a.cfg }

// SetConfig 覆盖并持久化配置。
func (a *App) SetConfig(c appdir.Config) error {
	a.mu.Lock()
	defer a.mu.Unlock()
	if c.Engine == "" {
		c.Engine = "dsp-stft"
	}
	if c.SampleRate <= 0 {
		c.SampleRate = 44100
	}
	a.cfg = &c
	return a.cfg.Save(a.paths)
}

// ---------------------------------------------------------------
// 导入与转码
// ---------------------------------------------------------------

// Imported 描述一首已经进入工作目录的音频。
type Imported struct {
	ID          string            `json:"id"`
	Name        string            `json:"name"`
	SourcePath  string            `json:"sourcePath"`
	PlaybackRel string            `json:"playbackRel"` // 相对 media 的路径，前端用 /media/<rel> 取
	InnerFormat string            `json:"innerFormat"`
	WasNCM      bool              `json:"wasNCM"`
	SizeBytes   int64             `json:"sizeBytes"`
	Meta        map[string]string `json:"meta"`
	CoverRel    string            `json:"coverRel"`
	Message     string            `json:"message"`
	NeedFFmpeg  bool              `json:"needFFmpeg"`
	NeedsDecode bool              `json:"needsDecode"` // 浏览器放不了，需要先解码成 WAV
}

// ImportResult 是导入操作的返回值。
type ImportResult struct {
	OK       bool      `json:"ok"`
	Item     *Imported `json:"item"`
	Error    string    `json:"error"`
	Filename string    `json:"filename"`
}

// PickAndImport 弹出文件选择框并导入。
// 过滤条件覆盖「任何格式」，ncm 单列一组方便用户找。
func (a *App) PickAndImport() ([]ImportResult, error) {
	paths, err := wruntime.OpenMultipleFilesDialog(a.ctx, wruntime.OpenDialogOptions{
		Title: "选择音乐文件（支持任意格式，含网易云 .ncm）",
		Filters: []wruntime.FileFilter{
			{DisplayName: "全部音频格式", Pattern: "*.mp3;*.flac;*.wav;*.m4a;*.aac;*.ogg;*.oga;*.opus;*.wma;*.aiff;*.aif;*.ape;*.alac;*.wv;*.dsf;*.mp4"},
			{DisplayName: "网易云音乐 (*.ncm)", Pattern: "*.ncm"},
			{DisplayName: "全部文件", Pattern: "*.*"},
		},
	})
	if err != nil {
		return nil, err
	}
	return a.ImportPaths(paths), nil
}

// ImportPaths 导入一批文件。
func (a *App) ImportPaths(paths []string) []ImportResult {
	results := make([]ImportResult, 0, len(paths))
	for _, p := range paths {
		results = append(results, a.importOne(p))
	}
	return results
}

func (a *App) importOne(path string) ImportResult {
	res := ImportResult{Filename: filepath.Base(path)}
	fi, err := os.Stat(path)
	if err != nil {
		res.Error = fmt.Sprintf("无法读取文件: %v", err)
		return res
	}
	if fi.IsDir() {
		res.Error = "这是一个文件夹，请选择音频文件"
		return res
	}

	id := project.NewID()
	name := strings.TrimSuffix(filepath.Base(path), filepath.Ext(path))

	// 情况一：网易云 ncm 加密容器
	if strings.EqualFold(filepath.Ext(path), ".ncm") || ncm.IsNCM(path) {
		dec, err := ncm.Decrypt(path)
		if err != nil {
			res.Error = fmt.Sprintf("ncm 解密失败: %v", err)
			return res
		}
		if dec.Meta != nil && dec.Meta.MusicName != "" {
			name = dec.SuggestName()
		}
		rel := id + "_source." + dec.Format
		dst := filepath.Join(a.paths.Media, rel)
		if err := os.WriteFile(dst, dec.Audio, 0o644); err != nil {
			res.Error = fmt.Sprintf("写入工作目录失败: %v", err)
			return res
		}

		item := &Imported{
			ID: id, Name: name, SourcePath: path, PlaybackRel: rel,
			InnerFormat: dec.Format, WasNCM: true, SizeBytes: int64(len(dec.Audio)),
			Meta: map[string]string{},
		}
		if dec.Meta != nil {
			item.Meta["title"] = dec.Meta.MusicName
			item.Meta["artist"] = dec.Meta.ArtistNames()
			item.Meta["album"] = dec.Meta.Album
			if dec.Meta.Bitrate > 0 {
				item.Meta["bitrate"] = fmt.Sprintf("%d kbps", dec.Meta.Bitrate/1000)
			}
		}
		item.Meta["container"] = "网易云 NCM（已解密）"
		if len(dec.Cover) > 0 {
			coverRel := id + "_cover" + coverExt(dec.CoverMIME)
			if err := os.WriteFile(filepath.Join(a.paths.Media, coverRel), dec.Cover, 0o644); err == nil {
				item.CoverRel = coverRel
			}
		}
		item.Message = fmt.Sprintf("已解密为 %s，可直接播放与分离", strings.ToUpper(dec.Format))

		a.setCurrent(item)
		res.OK = true
		res.Item = item
		return res
	}

	// 情况二：普通音频文件
	ext := strings.ToLower(filepath.Ext(path))
	if audio.IsBrowserDecodable(path) {
		rel := id + "_source" + ext
		if err := audio.CopyFile(path, filepath.Join(a.paths.Media, rel)); err != nil {
			res.Error = fmt.Sprintf("复制到工作目录失败: %v", err)
			return res
		}
		item := &Imported{
			ID: id, Name: name, SourcePath: path, PlaybackRel: rel,
			InnerFormat: strings.TrimPrefix(ext, "."), SizeBytes: fi.Size(),
			Meta:    map[string]string{"container": strings.ToUpper(strings.TrimPrefix(ext, ".")) + " 原始文件"},
			Message: "已就绪",
		}
		a.setCurrent(item)
		res.OK = true
		res.Item = item
		return res
	}

	// 情况三：浏览器与内置解码器都不支持的格式，需要 ffmpeg
	item := &Imported{
		ID: id, Name: name, SourcePath: path,
		InnerFormat: strings.TrimPrefix(ext, "."), SizeBytes: fi.Size(),
		Meta: map[string]string{"container": strings.ToUpper(strings.TrimPrefix(ext, "."))},
	}
	ff := a.cfg.FFmpegPath
	if ff == "" {
		ff = audio.FindFFmpeg()
	}
	if ff == "" {
		item.Message = "该格式需要 ffmpeg 才能导入：请在设置中指定 ffmpeg.exe 路径"
		item.NeedFFmpeg = true
		a.setCurrent(item)
		res.Item = item
		res.Error = item.Message
		return res
	}
	rel := id + "_source.wav"
	dst := filepath.Join(a.paths.Media, rel)
	if err := audio.TranscodeWithFFmpeg(ff, path, dst); err != nil {
		res.Error = fmt.Sprintf("转码失败: %v", err)
		return res
	}
	item.PlaybackRel = rel
	item.InnerFormat = "wav"
	item.Message = "已用 ffmpeg 转成 WAV 工作副本"
	item.Meta["container"] = strings.ToUpper(strings.TrimPrefix(ext, ".")) + "（ffmpeg 转码）"
	a.setCurrent(item)
	res.OK = true
	res.Item = item
	return res
}

// 之后前端解码完成后回传真实参数
// SetSourceInfo 由前端在 decodeAudioData 之后回填时长/采样率/声道数。
func (a *App) SetSourceInfo(id string, durationSec float64, sampleRate int, channels int) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.current == nil || a.current.ID != id {
		return
	}
	// 存在内存里的临时字段，通过 LastSourceInfo 取回
	a.lastDuration = durationSec
	a.lastSampleRate = sampleRate
	a.lastChannels = channels
}

// SourceInfo 返回前端回填的音频参数。
func (a *App) SourceInfo() (float64, int, int) {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.lastDuration, a.lastSampleRate, a.lastChannels
}

func (a *App) setCurrent(item *Imported) {
	a.mu.Lock()
	defer a.mu.Unlock()
	a.current = item
	a.lastDuration, a.lastSampleRate, a.lastChannels = 0, 0, 0
}

// Current 返回当前正在处理的音频。
func (a *App) Current() *Imported {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.current
}

// ---------------------------------------------------------------
// ncm 批量转码
// ---------------------------------------------------------------

// ConvertItem 是单首转换结果。
type ConvertItem struct {
	Source  string `json:"source"`
	Name    string `json:"name"`
	Output  string `json:"output"`
	OK      bool   `json:"ok"`
	Message string `json:"message"`
}

// PickAndConvertNCM 选择若干 ncm 并批量转码。
// format 支持 mp3 / flac / wav / orig。
func (a *App) PickAndConvertNCM(format string, writeTags bool) ([]ConvertItem, error) {
	paths, err := wruntime.OpenMultipleFilesDialog(a.ctx, wruntime.OpenDialogOptions{
		Title: "选择要转码的网易云 ncm 文件",
		Filters: []wruntime.FileFilter{
			{DisplayName: "网易云音乐 (*.ncm)", Pattern: "*.ncm"},
			{DisplayName: "全部文件", Pattern: "*.*"},
		},
	})
	if err != nil {
		return nil, err
	}
	return a.ConvertNCM(paths, format, writeTags), nil
}

// ConvertNCM 把 ncm 批量转成目标格式，输出到 output/转码结果/ 或源文件旁边。
func (a *App) ConvertNCM(paths []string, format string, writeTags bool) []ConvertItem {
	out := make([]ConvertItem, 0, len(paths))
	ff := a.cfg.FFmpegPath
	if ff == "" {
		ff = audio.FindFFmpeg()
	}

	for _, p := range paths {
		it := ConvertItem{Source: p, Name: filepath.Base(p)}
		dec, diag, err := ncm.DecryptWithDiag(p)
		if err != nil {
			it.Message = err.Error()
			if diag != nil {
				// 把容器级诊断写进日志：用户发来这一行就能定位
				// 是「新版容器」「密钥变了」还是「文件没下完」。
				a.Log("error", fmt.Sprintf("ncm 解密失败 %s | %s", filepath.Base(p), diag.String()))
			}
			out = append(out, it)
			continue
		}
		if diag != nil && diag.SyncOffset != 0 {
			a.Log("info", fmt.Sprintf("ncm %s 已自动重同步（位移 %d 字节）| %s",
				filepath.Base(p), diag.SyncOffset, diag.String()))
		}
		base := dec.SuggestName()
		it.Name = base

		// 默认输出到源文件同目录，符合"我下载的歌就在那"的直觉
		dir := filepath.Dir(p)
		if dir == "" || dir == "." {
			dir = a.paths.Output
		}
		wavCB := func(data []byte, ext string) error {
			tmp, err := os.CreateTemp(a.paths.Cache, "ncm_*."+ext)
			if err != nil {
				return err
			}
			tmpPath := tmp.Name()
			tmp.Close()
			defer os.Remove(tmpPath)
			if err := os.WriteFile(tmpPath, data, 0o644); err != nil {
				return err
			}
			buf, err := audio.Decode(tmpPath, a.cfg.SampleRate, ff)
			if err != nil {
				return err
			}
			return audio.WriteWAV16(filepath.Join(dir, base+".wav"), buf.DownmixStereo())
		}

		dst, err := dec.Export(dir, base, format, writeTags, ff, wavCB)
		if err != nil {
			it.Message = err.Error()
			out = append(out, it)
			continue
		}
		if rel, err := dec.SaveCover(dir, base); err == nil && rel != "" {
			it.Message = "已导出封面 " + filepath.Base(rel)
		}
		it.Output = dst
		it.OK = true
		if it.Message == "" {
			it.Message = "转换完成"
		}
		out = append(out, it)
	}
	return out
}

func coverExt(mime string) string {
	switch mime {
	case "image/png":
		return ".png"
	case "image/webp":
		return ".webp"
	default:
		return ".jpg"
	}
}

// ---------------------------------------------------------------
// 人声分离
// ---------------------------------------------------------------

// SeparateRequest 是分离请求。
type SeparateRequest struct {
	Backend string `json:"backend"`
	// 传给内置 DSP 引擎的强度参数（0.5 - 1.0）
	Strength float64 `json:"strength"`
	// 是否同时把伴奏写成导出可用的 16bit WAV
	ExportWAV bool `json:"exportWav"`
}

// SeparationResult 是分离产物。
type SeparationResult struct {
	OK               bool     `json:"ok"`
	InstrumentalRel  string   `json:"instrumentalRel"`
	VocalRel         string   `json:"vocalRel"`
	Engine           string   `json:"engine"`
	Notes            []string `json:"notes"`
	ElapsedMs        int64    `json:"elapsedMs"`
	DurationSec      float64  `json:"durationSec"`
	Error            string   `json:"error"`
	InstrumentalPath string   `json:"instrumentalPath"`
	// SepVersion 产出该结果的引擎版本，供前端识别陈旧伴奏
	SepVersion int `json:"sepVersion"`
}

// EngineVersion 返回当前内置分离引擎的算法版本号。
func (a *App) EngineVersion() int {
	return separate.Version
}

// Separate 对当前音频执行人声剥离。这是耗时操作，前端需要显示进度。
func (a *App) Separate(req SeparateRequest) SeparationResult {
	a.mu.Lock()
	cur := a.current
	a.mu.Unlock()
	if cur == nil {
		return SeparationResult{Error: "请先导入音频"}
	}
	if cur.PlaybackRel == "" {
		return SeparationResult{Error: "当前音频还没有可用的工作副本，请先解决格式问题"}
	}

	// 兜底：ctx 由 Startup 注入，若在注入前被调用（测试、极早期的自动化）
	// 直接 WithCancel(nil) 会 panic，把整个应用带崩。
	base := a.ctx
	if base == nil {
		base = context.Background()
	}
	ctx, cancel := context.WithCancel(base)
	a.mu.Lock()
	if a.cancel != nil {
		a.cancel()
	}
	a.cancel = cancel
	a.mu.Unlock()
	defer cancel()

	srcPath := filepath.Join(a.paths.Media, filepath.FromSlash(cur.PlaybackRel))
	workDir := filepath.Join(a.paths.Cache, "separate", cur.ID)
	_ = os.MkdirAll(workDir, 0o755)

	backend := req.Backend
	if backend == "" {
		backend = a.cfg.Engine
	}

	params := separate.DefaultParams()
	if req.Strength > 0 {
		if req.Strength > 1 {
			req.Strength = 1
		}
		params.Strength = req.Strength
	} else if a.cfg.SepStrength > 0 {
		params.Strength = a.cfg.SepStrength
	} else {
		params.Strength = 0.92
	}

	report := func(p separate.Progress) {
		a.emit("sep:progress", map[string]interface{}{
			"percent": p.Percent,
			"stage":   p.Stage,
			"detail":  p.Detail,
		})
	}

	report(separate.Progress{Percent: 1, Stage: "准备", Detail: "正在启动分离引擎"})
	res, err := separate.SeparateWithBackend(ctx, backend, separate.BackendOptions{
		PythonPath:   a.cfg.PythonPath,
		DemucsModel:  a.cfg.DemucsModel,
		CustomCmd:    a.cfg.CustomCmd,
		HTTPEndpoint: a.cfg.HTTPEndpoint,
	}, srcPath, workDir, a.cfg.SampleRate, params, report)

	if err != nil {
		a.emit("sep:progress", map[string]interface{}{"percent": 0, "stage": "失败", "detail": err.Error()})
		return SeparationResult{Error: err.Error()}
	}

	instRel := cur.ID + "_inst.wav"
	vocRel := cur.ID + "_vocals.wav"
	instPath := filepath.Join(a.paths.Media, instRel)
	vocPath := filepath.Join(a.paths.Media, vocRel)

	if err := audio.WriteWAV16(instPath, res.Instrumental.DownmixStereo()); err != nil {
		return SeparationResult{Error: fmt.Sprintf("写出伴奏失败: %v", err)}
	}
	if err := audio.WriteWAV16(vocPath, res.Vocals.ToChannels(1)); err != nil {
		return SeparationResult{Error: fmt.Sprintf("写出人声失败: %v", err)}
	}

	a.emit("sep:progress", map[string]interface{}{"percent": 100, "stage": "完成", "detail": "分轨已就绪"})

	return SeparationResult{
		OK:               true,
		InstrumentalRel:  instRel,
		VocalRel:         vocRel,
		Engine:           res.Engine,
		Notes:            res.Notes,
		ElapsedMs:        res.Elapsed.Milliseconds(),
		DurationSec:      res.Instrumental.Duration().Seconds(),
		InstrumentalPath: instPath,
		SepVersion:       separate.Version,
	}
}

// CancelJob 取消正在进行的分离任务。
func (a *App) CancelJob() {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.cancel != nil {
		a.cancel()
		a.cancel = nil
	}
}

// ---------------------------------------------------------------
// 节拍器
// ---------------------------------------------------------------

// MetronomeResult 是节拍器生成结果。
type MetronomeResult struct {
	Rel         string  `json:"rel"`
	DurationSec float64 `json:"durationSec"`
	BPM         float64 `json:"bpm"`
	BeatsPerBar int     `json:"beatsPerBar"`
	ClickCount  int     `json:"clickCount"`
	Error       string  `json:"error"`
}

// BuildMetronome 生成节拍器音轨文件。durationSec<=0 时按当前音频长度。
func (a *App) BuildMetronome(spec metronome.Spec, durationSec float64, name string) MetronomeResult {
	if err := metronome.Validate(spec); err != nil {
		return MetronomeResult{Error: err.Error()}
	}
	if durationSec <= 0 {
		a.mu.Lock()
		durationSec = a.lastDuration
		a.mu.Unlock()
	}
	if durationSec <= 0 {
		durationSec = 120
	}
	if name == "" {
		name = "click"
	}
	spec = metronome.ResolveSpec(spec, durationSec, a.cfg.SampleRate)

	buf, err := metronome.Render(spec)
	if err != nil {
		return MetronomeResult{Error: err.Error()}
	}
	rel := name + "_" + fmt.Sprintf("%.0fbpm_%d-%d.wav", spec.BPM, spec.BeatsPerBar, spec.Subdivision)
	rel = safeRelName(rel)
	if err := audio.WriteWAV16(filepath.Join(a.paths.Media, rel), buf); err != nil {
		return MetronomeResult{Error: err.Error()}
	}

	step := 60.0 / spec.BPM / float64(spec.Subdivision)
	clicks := 0
	if step > 0 {
		clicks = int(durationSec/step) + 1
	}
	return MetronomeResult{
		Rel:         rel,
		DurationSec: buf.Duration().Seconds(),
		BPM:         spec.BPM,
		BeatsPerBar: spec.BeatsPerBar,
		ClickCount:  clicks,
	}
}

// ---------------------------------------------------------------
// 编导提示语音
// ---------------------------------------------------------------

// CueAudioResult 是语音合成结果。
type CueAudioResult struct {
	Rel         string  `json:"rel"`
	DurationSec float64 `json:"durationSec"`
	Text        string  `json:"text"`
	Error       string  `json:"error"`
}

// SynthCue 把一条编导提示合成成 WAV，只会在左声道播出。
func (a *App) SynthCue(text, voice string, rate int) CueAudioResult {
	buf, err := a.tts.Synthesize(tts.Request{
		Text:       text,
		Voice:      voice,
		Rate:       rate,
		Volume:     100,
		SampleRate: a.cfg.SampleRate,
	})
	if err != nil {
		return CueAudioResult{Text: text, Error: err.Error()}
	}
	// 缓存目录里已经有同名文件，直接复制进 media 供前端播放
	rel := "cue_" + project.NewID() + ".wav"
	if err := audio.WriteWAV16(filepath.Join(a.paths.Media, rel), buf); err != nil {
		return CueAudioResult{Text: text, Error: err.Error()}
	}
	return CueAudioResult{Rel: rel, DurationSec: buf.Duration().Seconds(), Text: text}
}

// PreviewCue 合成并立即返回可播放地址（不落 media，走缓存）。
func (a *App) PreviewCue(text, voice string, rate int) CueAudioResult {
	cachePath := a.tts.CachePath(tts.Request{Text: text, Voice: voice, Rate: rate, Volume: 100})
	if _, err := a.tts.Synthesize(tts.Request{Text: text, Voice: voice, Rate: rate, Volume: 100, SampleRate: a.cfg.SampleRate}); err != nil {
		return CueAudioResult{Text: text, Error: err.Error()}
	}
	// 复制到 media 目录以便前端 fetch
	rel := "preview_" + safeRelName(filepath.Base(cachePath))
	if err := audio.CopyFile(cachePath, filepath.Join(a.paths.Media, rel)); err != nil {
		return CueAudioResult{Text: text, Error: err.Error()}
	}
	return CueAudioResult{Rel: rel, Text: text}
}

// ---------------------------------------------------------------
// 导出
// ---------------------------------------------------------------

// ExportRequest 描述一次导出。
type ExportRequest struct {
	FileName        string         `json:"fileName"`
	Format          string         `json:"format"` // wav | mp3 | stems
	DurationSec     float64        `json:"durationSec"`
	IncludeInst     bool           `json:"includeInst"`
	IncludeVocal    bool           `json:"includeVocal"`
	IncludeClick    bool           `json:"includeClick"`
	IncludeCue      bool           `json:"includeCue"`
	InstGain        float64        `json:"instGain"`
	VocalGain       float64        `json:"vocalGain"`
	ClickGain       float64        `json:"clickGain"`
	CueGain         float64        `json:"cueGain"`
	Metronome       metronome.Spec `json:"metronome"`
	Cues            []project.Cue  `json:"cues"`
	InstrumentalRel string         `json:"instrumentalRel"`
	VocalRel        string         `json:"vocalRel"`
	OpenAfter       bool           `json:"openAfter"`
}

// ExportResult 是导出结果。
type ExportResult struct {
	OK      bool     `json:"ok"`
	Path    string   `json:"path"`
	Paths   []string `json:"paths"`
	Message string   `json:"message"`
	Error   string   `json:"error"`
	Peak    float64  `json:"peak"`
}

// ExportMix 渲染并导出「左耳返 / 右伴奏」的成品。
//
// 说明：现场麦克风是实时流无法离线导出，因此这里用分离出的人声轨
// 作为耳返人声的替身；这正是排练复盘时想要的效果。
func (a *App) ExportMix(req ExportRequest) ExportResult {
	if req.DurationSec <= 0 {
		a.mu.Lock()
		req.DurationSec = a.lastDuration
		a.mu.Unlock()
	}
	if req.DurationSec <= 0 {
		return ExportResult{Error: "缺少时长信息，请先让音频完成加载"}
	}
	sr := a.cfg.SampleRate
	frames := int(req.DurationSec*float64(sr)) + sr/2

	spec := mixer.Spec{
		SampleRate: sr,
		Frames:     frames,
		MasterGain: a.cfg.MasterGain,
		SoftLimit:  true,
	}
	if req.InstGain <= 0 {
		req.InstGain = a.cfg.InstGain
	}
	if req.VocalGain <= 0 {
		req.VocalGain = a.cfg.VocalMonitorGain
	}
	if req.ClickGain <= 0 {
		req.ClickGain = a.cfg.ClickGain
	}
	if req.CueGain <= 0 {
		req.CueGain = a.cfg.CueGain
	}

	if req.IncludeInst && req.InstrumentalRel != "" {
		inst, err := audio.ReadWAV(filepath.Join(a.paths.Media, filepath.FromSlash(req.InstrumentalRel)))
		if err == nil {
			spec.Instrumental = inst.DownmixStereo()
			spec.InstrumentalGain = req.InstGain
		}
	}

	if req.IncludeVocal && req.VocalRel != "" {
		voc, err := audio.ReadWAV(filepath.Join(a.paths.Media, filepath.FromSlash(req.VocalRel)))
		if err == nil {
			spec.LeftClips = append(spec.LeftClips, mixer.Clip{Buffer: voc, Gain: req.VocalGain, Label: "人声参考"})
		}
	}

	if req.IncludeClick {
		clickSpec := metronome.ResolveSpec(req.Metronome, req.DurationSec, sr)
		click, err := metronome.Render(clickSpec)
		if err == nil {
			spec.LeftClips = append(spec.LeftClips, mixer.Clip{Buffer: click, Gain: req.ClickGain, Label: "节拍器"})
		}
	}

	if req.IncludeCue {
		for _, c := range req.Cues {
			if !c.Enabled || c.Kind == project.CueText {
				continue
			}
			var clip *audio.Buffer
			var err error
			if c.AudioRel != "" {
				if p := filepath.Join(a.paths.Media, filepath.FromSlash(c.AudioRel)); fileExists(p) {
					clip, err = audio.ReadWAV(p)
				}
			}
			if clip == nil && c.Text != "" {
				clip, err = a.tts.Synthesize(tts.Request{
					Text: c.Text, Voice: c.Voice, Rate: c.Rate, Volume: 100, SampleRate: sr,
				})
			}
			if err != nil || clip == nil {
				continue
			}
			g := c.Gain
			if g <= 0 {
				g = req.CueGain
			}
			spec.LeftClips = append(spec.LeftClips, mixer.Clip{
				Buffer: clip, StartSec: c.TimeSec, Gain: g, Label: c.Text,
			})
		}
	}

	rendered, err := mixer.Render(spec)
	if err != nil {
		return ExportResult{Error: err.Error()}
	}
	base := strings.TrimSpace(req.FileName)
	if base == "" {
		base = "cuemix_mix"
	}
	outWAV := filepath.Join(a.paths.Output, safeRelName(base)+"_双声道耳返.wav")
	if err := audio.WriteWAV16(outWAV, rendered); err != nil {
		return ExportResult{Error: fmt.Sprintf("写出 WAV 失败: %v", err)}
	}
	paths := []string{outWAV}

	// 需要 MP3 或分轨时做二次导出
	if req.Format == "mp3" || req.Format == "stems" {
		ff := a.cfg.FFmpegPath
		if ff == "" {
			ff = audio.FindFFmpeg()
		}
		if ff == "" {
			return ExportResult{
				OK: true, Path: outWAV, Paths: paths, Peak: float64(rendered.MaxAbs()),
				Message: "WAV 已导出。转 MP3 需要 ffmpeg，请在设置中配置后重试",
			}
		}
		mp3 := strings.TrimSuffix(outWAV, ".wav") + ".mp3"
		if err := audio.TranscodeWithFFmpeg(ff, outWAV, mp3); err == nil {
			paths = append(paths, mp3)
		}
	}
	if req.Format == "stems" {
		if req.InstrumentalRel != "" {
			paths = append(paths, filepath.Join(a.paths.Media, filepath.FromSlash(req.InstrumentalRel)))
		}
		if req.VocalRel != "" {
			paths = append(paths, filepath.Join(a.paths.Media, filepath.FromSlash(req.VocalRel)))
		}
	}

	if req.OpenAfter {
		_ = openInExplorer(outWAV)
	}
	return ExportResult{
		OK: true, Path: outWAV, Paths: paths,
		Peak:    float64(rendered.MaxAbs()),
		Message: fmt.Sprintf("已导出 %d 个文件到 output 目录", len(paths)),
	}
}

// ---------------------------------------------------------------
// 工程
// ---------------------------------------------------------------

// SaveProject 保存工程，返回文件路径。
func (a *App) SaveProject(p project.Project) (string, error) {
	path, err := p.Save(a.paths.Projects)
	if err != nil {
		return "", err
	}
	a.mu.Lock()
	if a.current != nil {
		a.current.Name = p.Name
	}
	a.mu.Unlock()
	return path, nil
}

// LoadProject 读取工程。
func (a *App) LoadProject(file string) (*project.Project, error) {
	return project.Load(filepath.Join(a.paths.Projects, file))
}

// ListProjects 列出工程。空目录必须返回 [] 而不是 null（nil 切片
// 序列化成 null 会让前端模板崩溃，曾导致启动黑屏）。
func (a *App) ListProjects() ([]project.Summary, error) {
	list, err := project.List(a.paths.Projects)
	if list == nil {
		list = []project.Summary{}
	}
	return list, err
}

// DeleteProject 删除工程。
func (a *App) DeleteProject(id string) error {
	return project.Delete(a.paths.Projects, id)
}

// ---------------------------------------------------------------
// 杂项
// ---------------------------------------------------------------

// OpenPath 在资源管理器中定位文件。
func (a *App) OpenPath(path string) error { return openInExplorer(path) }

// OpenDataFolder 打开数据目录。
func (a *App) OpenDataFolder(sub string) error {
	p := a.paths.Root
	switch sub {
	case "media":
		p = a.paths.Media
	case "output":
		p = a.paths.Output
	case "projects":
		p = a.paths.Projects
	}
	return openInExplorer(p)
}

// PickExistingFile 让用户挑一个已存在的文件（用于指定 ffmpeg 等）。
func (a *App) PickExistingFile(title string) (string, error) {
	return wruntime.OpenFileDialog(a.ctx, wruntime.OpenDialogOptions{
		Title: title,
		Filters: []wruntime.FileFilter{
			{DisplayName: "可执行文件", Pattern: "*.exe"},
			{DisplayName: "全部文件", Pattern: "*.*"},
		},
	})
}

// Waveform 从 media 下的 WAV 里抽取峰值包络，供前端画波形。
// buckets 是期望的采样点数，通常等于时间线像素宽度。
func (a *App) Waveform(rel string, buckets int) ([]float64, error) {
	if buckets <= 0 {
		buckets = 800
	}
	if buckets > 8000 {
		buckets = 8000
	}
	p := filepath.Join(a.paths.Media, filepath.FromSlash(rel))
	buf, err := audio.ReadWAV(p)
	if err != nil {
		return nil, err
	}
	frames := buf.Frames()
	if frames == 0 {
		return []float64{}, nil
	}
	out := make([]float64, buckets)
	step := float64(frames) / float64(buckets)
	ch := buf.Channels
	for i := 0; i < buckets; i++ {
		start := int(float64(i) * step)
		end := int(float64(i+1) * step)
		if end > frames {
			end = frames
		}
		if end <= start {
			end = start + 1
		}
		var peak float32
		for f := start; f < end && f < frames; f++ {
			v := buf.Data[f*ch]
			if v < 0 {
				v = -v
			}
			if v > peak {
				peak = v
			}
		}
		out[i] = float64(peak)
	}
	return out, nil
}

// Log 让前端把错误写进日志文件，方便用户反馈问题。
func (a *App) Log(level, message string) {
	f, err := os.OpenFile(filepath.Join(a.paths.Logs, "cuemix.log"),
		os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
	if err != nil {
		return
	}
	defer f.Close()
	_, _ = fmt.Fprintf(f, "%s [%s] %s\n", time.Now().Format("2006-01-02 15:04:05"), level, message)
	if level == "error" {
		wruntime.LogError(a.ctx, message)
	}
}

// ExportJSON 把任意数据写成 JSON 文件，用于诊断导出。
func (a *App) ExportJSON(name string, payload string) (string, error) {
	if !json.Valid([]byte(payload)) {
		return "", fmt.Errorf("不是合法 JSON")
	}
	p := filepath.Join(a.paths.Output, safeRelName(name)+".json")
	return p, os.WriteFile(p, []byte(payload), 0o644)
}

func (a *App) emit(event string, data interface{}) {
	if a.ctx == nil {
		return
	}
	wruntime.EventsEmit(a.ctx, event, data)
}

func fileExists(p string) bool {
	st, err := os.Stat(p)
	return err == nil && !st.IsDir()
}

// safeRelName 去掉路径分隔符与非法字符，保证只能落在 media/output 根下。
func safeRelName(s string) string {
	repl := strings.NewReplacer(
		"/", "_", "\\", "_", ":", "_", "*", "_", "?", "_",
		"\"", "_", "<", "_", ">", "_", "|", "_",
	)
	s = repl.Replace(s)
	s = strings.TrimSpace(s)
	if s == "" {
		s = "unnamed"
	}
	return s
}

// openInExplorer 在资源管理器中定位文件/打开目录。
// 用 Start() 不等待：explorer.exe 即使成功也会返回退出码 1，
// 走 BrowserOpenURL 则会错误地打开默认浏览器。
func openInExplorer(path string) error {
	st, err := os.Stat(path)
	if err != nil {
		return fmt.Errorf("路径不存在: %s", path)
	}
	if st.IsDir() {
		return exec.Command("explorer", filepath.FromSlash(path)).Start()
	}
	return exec.Command("explorer", "/select,"+filepath.FromSlash(path)).Start()
}

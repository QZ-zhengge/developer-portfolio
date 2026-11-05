package separate

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"

	"cuemix/internal/audio"
	"cuemix/internal/winexec"
)

// 可插拔 AI 后端。默认不启用，需要用户在设置里指定解释器或命令，
// 这样既保证了「单 exe 零依赖」，又给了追求质量时的升级路径。

// Progress 是外部引擎上报的进度。
type Progress struct {
	Percent float64 `json:"percent"`
	Stage   string  `json:"stage"`
	Detail  string  `json:"detail"`
}

// Backend 描述一个可用的人声分离后端及其可用性。
type Backend struct {
	ID          string `json:"id"`
	Name        string `json:"name"`
	Kind        string `json:"kind"` // builtin | python | custom | http
	Available   bool   `json:"available"`
	Detail      string `json:"detail"`
	Quality     string `json:"quality"`
	Requirement string `json:"requirement"`
}

// BackendOptions 汇总检测外部后端所需的用户配置。
type BackendOptions struct {
	PythonPath   string
	DemucsModel  string
	CustomCmd    string
	HTTPEndpoint string
}

// DetectBackends 探测所有后端的可用性，供界面生成下拉框。
func DetectBackends(opt BackendOptions) []Backend {
	list := []Backend{
		{
			ID: "dsp-stft", Name: "内置引擎 · 谱域深度掩蔽", Kind: "builtin",
			Available: true, Quality: "中上（推荐日常使用）",
			Detail: "STFT 中置提取 + 对数域深度掩蔽（人声主频段实测可衰减 15dB 以上）+ 歌声活动度门控，全离线，一首歌约 10-20 秒",
		},
		{
			ID: "dsp-fast", Name: "内置引擎 · 快速中置消除", Kind: "builtin",
			Available: true, Quality: "一般（实时预览用）",
			Detail: "纯时域左右反相抵消，保留低频，速度极快但会损失立体声宽度",
		},
	}

	py := findPython(opt.PythonPath)
	demucsBackend := Backend{
		ID: "demucs", Name: "Demucs（AI 模型）", Kind: "python",
		Quality:     "高（接近专业分轨）",
		Requirement: "需要 Python 3.9+ 与 pip install demucs",
	}
	if py == "" {
		demucsBackend.Detail = "未找到 Python 解释器"
	} else {
		out, err := runQuick(py, "-c", "import demucs, sys; print(demucs.__version__)")
		if err == nil {
			demucsBackend.Available = true
			demucsBackend.Detail = fmt.Sprintf("Python: %s，demucs %s", py, strings.TrimSpace(out))
		} else {
			demucsBackend.Detail = fmt.Sprintf("已找到 Python（%s），但未安装 demucs 模块", py)
		}
	}
	list = append(list, demucsBackend)

	custom := Backend{
		ID: "custom", Name: "自定义命令行", Kind: "custom",
		Quality:     "取决于外部程序",
		Requirement: "命令需支持 {in} {out} {name} 占位符，并在 {out} 下产出 no_vocals.wav 与 vocals.wav",
	}
	if strings.TrimSpace(opt.CustomCmd) == "" {
		custom.Detail = "未配置命令模板"
	} else {
		custom.Available = true
		custom.Detail = "已配置：" + opt.CustomCmd
	}
	list = append(list, custom)

	httpb := Backend{
		ID: "http", Name: "远程分离服务（HTTP）", Kind: "http",
		Quality:     "取决于服务端模型",
		Requirement: "POST multipart/form-data 字段 file，返回 {\"instrumental\": base64, \"vocals\": base64}",
	}
	if strings.TrimSpace(opt.HTTPEndpoint) == "" {
		httpb.Detail = "未配置服务地址"
	} else {
		httpb.Available = true
		httpb.Detail = "服务地址：" + opt.HTTPEndpoint
	}
	list = append(list, httpb)

	return list
}

// SeparateWithBackend 按后端 ID 分发到具体实现。
// input 必须是磁盘上的文件（外部引擎只接受文件路径）。
func SeparateWithBackend(ctx context.Context, backendID string, opt BackendOptions, inputPath, workDir string, sampleRate int, p Params, report func(Progress)) (*Result, error) {
	if report == nil {
		report = func(Progress) {}
	}
	switch backendID {
	case "", "dsp-stft":
		report(Progress{Percent: 5, Stage: "解码", Detail: "读取并解析音频"})
		buf, err := audio.Decode(inputPath, sampleRate, "")
		if err != nil {
			return nil, err
		}
		report(Progress{Percent: 25, Stage: "分离", Detail: "谱域中置提取中"})
		res, err := SeparateSTFT(buf, p)
		if err != nil {
			return nil, err
		}
		report(Progress{Percent: 100, Stage: "完成", Detail: res.Elapsed.Round(time.Millisecond).String()})
		return res, nil

	case "dsp-fast":
		report(Progress{Percent: 5, Stage: "解码", Detail: "读取并解析音频"})
		buf, err := audio.Decode(inputPath, sampleRate, "")
		if err != nil {
			return nil, err
		}
		report(Progress{Percent: 50, Stage: "分离", Detail: "时域中置消除中"})
		res, err := SeparateFast(buf, p)
		if err != nil {
			return nil, err
		}
		report(Progress{Percent: 100, Stage: "完成", Detail: res.Elapsed.Round(time.Millisecond).String()})
		return res, nil

	case "demucs":
		return runDemucs(ctx, opt, inputPath, workDir, sampleRate, report)

	case "custom":
		return runCustom(ctx, opt, inputPath, workDir, sampleRate, report)

	case "http":
		return runHTTP(ctx, opt, inputPath, workDir, sampleRate, report)
	}
	return nil, fmt.Errorf("未知的分离后端: %s", backendID)
}

// ---------------------------------------------------------------
// Demucs
// ---------------------------------------------------------------

func runDemucs(ctx context.Context, opt BackendOptions, inputPath, workDir string, sampleRate int, report func(Progress)) (*Result, error) {
	py := findPython(opt.PythonPath)
	if py == "" {
		return nil, fmt.Errorf("未找到 Python 解释器，无法调用 Demucs")
	}
	model := strings.TrimSpace(opt.DemucsModel)
	if model == "" {
		model = "htdemucs"
	}
	outDir := filepath.Join(workDir, "demucs")
	_ = os.MkdirAll(outDir, 0o755)

	report(Progress{Percent: 2, Stage: "启动 Demucs", Detail: "首次运行会自动下载模型（约 80MB）"})
	args := []string{
		"-m", "demucs",
		"--two-stems", "vocals",
		"-n", model,
		"-o", outDir,
		"--filename", "{stem}.{ext}",
		inputPath,
	}
	cmd := winexec.Configure(exec.CommandContext(ctx, py, args...))
	cmd.Env = append(os.Environ(), "PYTHONIOENCODING=utf-8", "PYTHONUTF8=1")

	stderr, err := cmd.StderrPipe()
	if err != nil {
		return nil, err
	}
	var stdoutBuf bytes.Buffer
	cmd.Stdout = &stdoutBuf
	if err := cmd.Start(); err != nil {
		return nil, fmt.Errorf("启动 Demucs 失败: %w", err)
	}

	// Demucs 的进度条输出在 stderr，形如 " 45%|████      |"
	re := regexp.MustCompile(`(\d{1,3})%`)
	lineBuf := make([]byte, 0, 4096)
	tmp := make([]byte, 1024)
	for {
		n, rerr := stderr.Read(tmp)
		if n > 0 {
			lineBuf = append(lineBuf, tmp[:n]...)
			for {
				idx := bytes.IndexAny(lineBuf, "\r\n")
				if idx < 0 {
					break
				}
				line := string(lineBuf[:idx])
				lineBuf = lineBuf[idx+1:]
				if m := re.FindStringSubmatch(line); len(m) == 2 {
					if v, err := strconv.Atoi(m[1]); err == nil {
						report(Progress{Percent: 5 + float64(v)*0.85, Stage: "AI 分离中", Detail: line})
					}
				} else if s := strings.TrimSpace(line); s != "" {
					report(Progress{Percent: 5, Stage: "AI 分离中", Detail: s})
				}
			}
		}
		if rerr != nil {
			break
		}
	}
	if err := cmd.Wait(); err != nil {
		return nil, fmt.Errorf("Demucs 执行失败: %v\n%s", err, tailString(stdoutBuf.String(), 500))
	}

	inst, voc, err := locateStems(outDir)
	if err != nil {
		return nil, err
	}
	report(Progress{Percent: 92, Stage: "读取结果", Detail: "载入分轨数据"})
	return loadStems(inst, voc, sampleRate, "demucs", report)
}

// locateStems 在外部引擎的输出目录里找到伴奏与人声文件。
// Demucs 会产出 outDir/<model>/<track>/no_vocals.wav 与 vocals.wav；
// Spleeter 产出 accompaniment.wav 与 vocals.wav。这里做统一搜索。
func locateStems(outDir string) (inst, voc string, err error) {
	accompanimentNames := map[string]bool{
		"no_vocals.wav": true, "no_vocals.mp3": true,
		"accompaniment.wav": true, "accompaniment.mp3": true,
		"instrumental.wav": true, "instrumental.mp3": true,
	}
	vocalNames := map[string]bool{"vocals.wav": true, "vocals.mp3": true}

	_ = filepath.WalkDir(outDir, func(p string, d os.DirEntry, walkErr error) error {
		if walkErr != nil || d.IsDir() {
			return nil
		}
		base := strings.ToLower(d.Name())
		if inst == "" && accompanimentNames[base] {
			inst = p
		}
		if voc == "" && vocalNames[base] {
			voc = p
		}
		return nil
	})
	if inst == "" || voc == "" {
		return "", "", fmt.Errorf("在输出目录中未找到预期的分轨文件（需要伴奏与人声各一个 WAV/MP3）")
	}
	return inst, voc, nil
}

// ---------------------------------------------------------------
// 自定义命令
// ---------------------------------------------------------------

func runCustom(ctx context.Context, opt BackendOptions, inputPath, workDir string, sampleRate int, report func(Progress)) (*Result, error) {
	tpl := strings.TrimSpace(opt.CustomCmd)
	if tpl == "" {
		return nil, fmt.Errorf("未配置自定义命令")
	}
	outDir := filepath.Join(workDir, "custom")
	_ = os.MkdirAll(outDir, 0o755)
	name := strings.TrimSuffix(filepath.Base(inputPath), filepath.Ext(inputPath))

	rendered := strings.NewReplacer(
		"{in}", inputPath,
		"{out}", outDir,
		"{name}", name,
	).Replace(tpl)

	report(Progress{Percent: 5, Stage: "执行外部命令", Detail: rendered})
	// 走 cmd /c 以便用户直接填写带参数的命令行
	cmd := winexec.Configure(exec.CommandContext(ctx, "cmd", "/c", rendered))
	cmd.Dir = workDir
	var out bytes.Buffer
	cmd.Stdout = &out
	cmd.Stderr = &out
	if err := cmd.Run(); err != nil {
		return nil, fmt.Errorf("自定义命令执行失败: %v\n%s", err, tailString(out.String(), 600))
	}

	inst, voc, err := locateStems(outDir)
	if err != nil {
		return nil, err
	}
	report(Progress{Percent: 92, Stage: "读取结果"})
	return loadStems(inst, voc, sampleRate, "custom", report)
}

// ---------------------------------------------------------------
// HTTP 服务
// ---------------------------------------------------------------

type httpSepResponse struct {
	Instrumental    string `json:"instrumental"`
	Vocals          string `json:"vocals"`
	InstrumentalURL string `json:"instrumental_url"`
	VocalsURL       string `json:"vocals_url"`
	Error           string `json:"error"`
}

func runHTTP(ctx context.Context, opt BackendOptions, inputPath, workDir string, sampleRate int, report func(Progress)) (*Result, error) {
	endpoint := strings.TrimSpace(opt.HTTPEndpoint)
	if endpoint == "" {
		return nil, fmt.Errorf("未配置分离服务地址")
	}
	f, err := os.Open(inputPath)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	var body bytes.Buffer
	mw := multipart.NewWriter(&body)
	part, err := mw.CreateFormFile("file", filepath.Base(inputPath))
	if err != nil {
		return nil, err
	}
	report(Progress{Percent: 5, Stage: "上传中", Detail: "上传音频到分离服务"})
	if _, err := io.Copy(part, f); err != nil {
		return nil, err
	}
	mw.Close()

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, endpoint, &body)
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", mw.FormDataContentType())

	report(Progress{Percent: 20, Stage: "等待服务端", Detail: "服务端正在处理"})
	client := &http.Client{Timeout: 30 * time.Minute}
	resp, err := client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("请求分离服务失败: %w", err)
	}
	defer resp.Body.Close()
	raw, err := io.ReadAll(io.LimitReader(resp.Body, 512<<20))
	if err != nil {
		return nil, err
	}
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("分离服务返回 %d: %s", resp.StatusCode, tailString(string(raw), 300))
	}

	var parsed httpSepResponse
	if err := json.Unmarshal(raw, &parsed); err != nil {
		return nil, fmt.Errorf("无法解析服务端响应: %w", err)
	}
	if parsed.Error != "" {
		return nil, fmt.Errorf("服务端报错: %s", parsed.Error)
	}

	outDir := filepath.Join(workDir, "http")
	_ = os.MkdirAll(outDir, 0o755)
	instPath := filepath.Join(outDir, "no_vocals.wav")
	vocPath := filepath.Join(outDir, "vocals.wav")

	if err := materialize(parsed.Instrumental, parsed.InstrumentalURL, instPath, client); err != nil {
		return nil, fmt.Errorf("获取伴奏失败: %w", err)
	}
	if err := materialize(parsed.Vocals, parsed.VocalsURL, vocPath, client); err != nil {
		return nil, fmt.Errorf("获取人声失败: %w", err)
	}
	report(Progress{Percent: 92, Stage: "读取结果"})
	return loadStems(instPath, vocPath, sampleRate, "http", report)
}

func materialize(b64, url, dst string, client *http.Client) error {
	if b64 != "" {
		data, err := base64.StdEncoding.DecodeString(b64)
		if err != nil {
			return err
		}
		return os.WriteFile(dst, data, 0o644)
	}
	if url == "" {
		return fmt.Errorf("响应缺少 instrumental/vocals 字段")
	}
	resp, err := client.Get(url)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("下载返回 %d", resp.StatusCode)
	}
	tmp := dst + ".download"
	out, err := os.Create(tmp)
	if err != nil {
		return err
	}
	if _, err := io.Copy(out, resp.Body); err != nil {
		out.Close()
		os.Remove(tmp)
		return err
	}
	out.Close()
	return os.Rename(tmp, dst)
}

// ---------------------------------------------------------------
// 公共工具
// ---------------------------------------------------------------

// loadStems 读取外部引擎产出的分轨文件，统一成内部格式。
func loadStems(instPath, vocPath string, sampleRate int, engine string, report func(Progress)) (*Result, error) {
	started := time.Now()
	inst, err := audio.Decode(instPath, sampleRate, "")
	if err != nil {
		return nil, fmt.Errorf("读取伴奏失败: %w", err)
	}
	voc, err := audio.Decode(vocPath, sampleRate, "")
	if err != nil {
		return nil, fmt.Errorf("读取人声失败: %w", err)
	}
	inst = inst.DownmixStereo()
	if voc.Channels > 1 {
		voc = voc.ToChannels(1)
	}
	report(Progress{Percent: 100, Stage: "完成"})
	return &Result{
		Instrumental: inst,
		Vocals:       voc,
		Engine:       engine,
		Notes:        []string{fmt.Sprintf("由外部引擎 %s 处理", engine)},
		Elapsed:      time.Since(started),
	}, nil
}

// findPython 依次尝试用户配置、PATH、以及 Windows 的 py 启动器。
func findPython(configured string) string {
	var candidates []string
	if s := strings.TrimSpace(configured); s != "" {
		candidates = append(candidates, s)
	}
	candidates = append(candidates, "python", "python3", "py")
	for _, c := range candidates {
		p, err := exec.LookPath(c)
		if err != nil {
			continue
		}
		if out, err := runQuick(p, "--version"); err == nil && strings.Contains(strings.ToLower(out), "python") {
			return p
		}
	}
	return ""
}

func runQuick(bin string, args ...string) (string, error) {
	cmd := winexec.Command(bin, args...)
	var out bytes.Buffer
	cmd.Stdout = &out
	cmd.Stderr = &out
	if err := cmd.Run(); err != nil {
		return out.String(), err
	}
	return out.String(), nil
}

func tailString(s string, n int) string {
	s = strings.TrimSpace(s)
	if len(s) <= n {
		return s
	}
	return "..." + s[len(s)-n:]
}

// SortBackends 让内置引擎排在最前，方便界面直接默认选中。
func SortBackends(list []Backend) {
	sort.SliceStable(list, func(i, j int) bool {
		rank := func(b Backend) int {
			switch b.Kind {
			case "builtin":
				return 0
			case "python":
				return 1
			case "custom":
				return 2
			default:
				return 3
			}
		}
		return rank(list[i]) < rank(list[j])
	})
}

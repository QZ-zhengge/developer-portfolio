// CueMix - 舞台耳返与伴奏分离工作台
//
// 交付形态：单个 exe。启动时会做两件事——
//  1. 在 exe 同目录建立 CueMixData 工作区（media/output/projects/cache/logs/webview）；
//  2. 通过 WebView2 打开前端，音频文件以 HTTP 方式从 media 目录提供给前端解码。
//
// 声道约定（需求核心）：
//
//	左声道 = 耳返母线（麦克风人声 / 节拍器 / 编导提示 / 人声参考）
//	右声道 = 伴奏（人声剥离后的配乐）
package main

import (
	"embed"
	"fmt"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/wailsapp/wails/v2"
	"github.com/wailsapp/wails/v2/pkg/options"
	"github.com/wailsapp/wails/v2/pkg/options/assetserver"
	"github.com/wailsapp/wails/v2/pkg/options/windows"

	"cuemix/internal/appdir"
)

//go:embed all:frontend/dist
var assets embed.FS

func main() {
	exePath, err := os.Executable()
	if err != nil {
		exePath = os.Args[0]
	}
	exePath, _ = filepath.Abs(exePath)

	// 第一步：自举数据目录。这一步的产物直接影响用户在界面上看到的路径。
	paths, err := appdir.Bootstrap(exePath)
	if err != nil {
		fatal("初始化数据目录失败", err)
		return
	}
	cfg := appdir.LoadConfig(paths)

	app := NewApp(exePath, paths, cfg)

	err = wails.Run(&options.App{
		Title:     "CueMix 耳返工作台",
		Width:     1380,
		Height:    900,
		MinWidth:  1080,
		MinHeight: 700,
		AssetServer: &assetserver.Options{
			Assets:     assets,
			Middleware: mediaMiddleware(paths),
		},
		BackgroundColour: &options.RGBA{R: 18, G: 19, B: 24, A: 1},
		OnStartup:        app.Startup,
		Bind:             []interface{}{app},
		Windows: &windows.Options{
			// 把 WebView2 的缓存收进我们自己的目录，避免在 %APPDATA% 里
			// 凭空多出一个文件夹（用户明确要求「运行只创建一个文件夹」）
			WebviewUserDataPath: paths.Webview,
			WebviewIsTransparent: false,
			WindowIsTranslucent:  false,
			DisableWindowIcon:    false,
			// 个别显卡驱动下 WebView2 硬件合成黑屏，用户可在 config.json
			// 里把 disableGpu 设为 true 走软件渲染兜底
			WebviewGpuIsDisabled: cfg.DisableGPU,
			// 音频应用需要长时间后台播放，缩短重绘去抖以保证界面跟手
			ResizeDebounceMS: 0,
		},
	})
	if err != nil {
		fatal("启动失败", err)
	}
}

// mediaMiddleware 把 /media/ 请求映射到数据目录，供前端 fetch + decodeAudioData。
//
// 为什么要走 HTTP 而不是 Wails 的 JS 桥：一首歌有 10-50MB，
// 走桥接会把数据序列化成 base64 再传，内存翻三倍且明显卡顿。
//
// 另有 /boot 探测端点：前端在挂载早期就能上报启动里程碑，
// 不依赖 Wails 绑定 —— 排查"黑屏时前端到底跑到哪一步"专用。
func mediaMiddleware(paths *appdir.Paths) assetserver.Middleware {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == "/boot" {
				probeBootLog(paths, r.URL.Query().Get("stage"))
				w.WriteHeader(http.StatusNoContent)
				return
			}
			const prefix = "/media/"
			if !strings.HasPrefix(r.URL.Path, prefix) {
				next.ServeHTTP(w, r)
				return
			}

			rel := strings.TrimPrefix(r.URL.Path, prefix)
			rel = strings.ReplaceAll(rel, "%20", " ")
			clean := filepath.Clean(filepath.FromSlash(rel))
			// 目录穿越防护：只允许 media 根下的文件
			if clean == "." || strings.HasPrefix(clean, "..") || filepath.IsAbs(clean) {
				http.Error(w, "非法路径", http.StatusBadRequest)
				return
			}
			full := filepath.Join(paths.Media, clean)
			if _, err := os.Stat(full); err != nil {
				http.NotFound(w, r)
				return
			}

			// 波形与音频需要 Range 支持才能被正确解码与拖动
			w.Header().Set("Accept-Ranges", "bytes")
			w.Header().Set("Cache-Control", "no-cache")
			http.ServeFile(w, r, full)
		})
	}
}

// probeBootLog 把前端启动探测写入日志。stage 为空时记 unknown。
func probeBootLog(paths *appdir.Paths, stage string) {
	if stage == "" {
		stage = "unknown"
	}
	f, err := os.OpenFile(filepath.Join(paths.Logs, "cuemix.log"),
		os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
	if err != nil {
		return
	}
	defer f.Close()
	_, _ = fmt.Fprintf(f, "%s [boot] %s\n", time.Now().Format("2006-01-02 15:04:05"), stage)
}

// fatal 在无法启动时弹出一个系统对话框，而不是静默退出。
func fatal(title string, err error) {
	msg := fmt.Sprintf("%s\n\n%v\n\n时间: %s", title, err, time.Now().Format(time.RFC3339))
	log.Println(msg)
	// 日志同时落到用户可找到的位置
	if home, herr := os.UserHomeDir(); herr == nil {
		p := filepath.Join(home, "CueMix-startup-error.log")
		_ = os.WriteFile(p, []byte(msg), 0o644)
	}
	showErrorBox(title, msg)
	os.Exit(1)
}

# CueMix 耳返排练工具 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [app.go](app.go) | 导入、分离、节拍、提示与导出编排。可从 `App` 、 `NewApp` 、 `Startup` 、 `AppInfo` 开始 |
| [app_export_test.go](app_export_test.go) | 验证功能或回归场景。可从 `TestExportMixLeftChannelAudible` 开始 |
| [app_metronome_test.go](app_metronome_test.go) | 验证功能或回归场景。可从 `TestBuildMetronomeEndToEnd` 、 `TestBuildMetronomeFrontendPayload` 、 `TestSafeRelName` 开始 |
| [app_separate_test.go](app_separate_test.go) | 验证功能或回归场景。可从 `TestSeparateWritesCleanInstrumental` 、 `goertzelE2E` 开始 |
| [build/windows/info.json](build/windows/info.json) | 提供工程配置、界面资源或结构化数据 |
| [dialog_windows.go](dialog_windows.go) | 该目录下的业务实现或工具代码。可从 `showErrorBox` 开始 |
| [frontend/index.html](frontend/index.html) | 应用或子模块入口 |
| [frontend/package.json](frontend/package.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/src/App.vue](frontend/src/App.vue) | 应用或子模块入口。可从 `fmtTime` 、 `notify` 、 `logDebug` 、 `applyTheme` 开始 |
| [frontend/src/audio/engine.ts](frontend/src/audio/engine.ts) | 该目录下的业务实现或工具代码。可从 `BusName` 、 `EngineLevels` 、 `AudioEngine` 、 `explainMicError` 开始 |
| [frontend/src/bridge.ts](frontend/src/bridge.ts) | 该目录下的业务实现或工具代码。可从 `bindings` 、 `isReady` 、 `waitReady` 、 `mediaURL` 开始 |
| [frontend/src/components/CuePanel.vue](frontend/src/components/CuePanel.vue) | 实现页面、组件或用户交互。可从 `fmt` 、 `add` 开始 |
| [frontend/src/components/DeviceBar.vue](frontend/src/components/DeviceBar.vue) | 实现页面、组件或用户交互。可从 `label` 开始 |
| [frontend/src/components/MonitorPanel.vue](frontend/src/components/MonitorPanel.vue) | 实现页面、组件或用户交互 |
| [frontend/src/components/SettingsModal.vue](frontend/src/components/SettingsModal.vue) | 实现页面、组件或用户交互 |
| [frontend/src/components/Timeline.vue](frontend/src/components/Timeline.vue) | 实现页面、组件或用户交互。可从 `cvar` 、 `draw` 、 `xToSec` 、 `onClick` 开始 |
| [frontend/src/components/TransportBar.vue](frontend/src/components/TransportBar.vue) | 实现页面、组件或用户交互。可从 `fmt` 、 `onSeek` 开始 |
| [frontend/src/main.ts](frontend/src/main.ts) | 应用或子模块入口 |
| [frontend/src/style.css](frontend/src/style.css) | 定义界面样式与布局 |
| [frontend/src/types.ts](frontend/src/types.ts) | 该目录下的业务实现或工具代码。可从 `AppInfo` 、 `Voice` 、 `Backend` 、 `Capabilities` 开始 |
| [frontend/tsconfig.json](frontend/tsconfig.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/vite.config.ts](frontend/vite.config.ts) | 配置构建、应用启动或环境参数 |
| [internal/appdir/appdir.go](internal/appdir/appdir.go) | 该目录下的业务实现或工具代码。可从 `Paths` 、 `Bootstrap` 、 `ensure` 、 `Config` 开始 |
| [internal/audio/audio.go](internal/audio/audio.go) | 该目录下的业务实现或工具代码。可从 `Buffer` 、 `Frames` 、 `Duration` 、 `At` 开始 |
| [internal/audio/biquad.go](internal/audio/biquad.go) | 该目录下的业务实现或工具代码。可从 `Biquad` 、 `NewLowpass` 、 `NewHighpass` 、 `ProcessSample` 开始 |
| [internal/audio/codec.go](internal/audio/codec.go) | 该目录下的业务实现或工具代码。可从 `decodeMP3` 、 `decodeFLAC` 、 `decodeOggVorbis` 、 `maxInt` 开始 |
| [internal/audio/decode.go](internal/audio/decode.go) | 该目录下的业务实现或工具代码。可从 `IsBrowserDecodable` 、 `Decode` 、 `DecodeWithFFmpeg` 、 `decodeWithFFmpeg` 开始 |
| [internal/audio/fft.go](internal/audio/fft.go) | 该目录下的业务实现或工具代码。可从 `FFT` 、 `NewFFT` 、 `N` 、 `Forward` 开始 |
| [internal/audio/resample.go](internal/audio/resample.go) | 该目录下的业务实现或工具代码。可从 `Resample` 、 `sinc` 、 `kaiser` 、 `besselI0` 开始 |
| [internal/audio/wav.go](internal/audio/wav.go) | 该目录下的业务实现或工具代码。可从 `ReadWAV` 、 `ReadWAVBytes` 、 `decodeWAV` 、 `dataLen0` 开始 |
| [internal/metronome/metronome.go](internal/metronome/metronome.go) | 该目录下的业务实现或工具代码。可从 `Spec` 、 `DefaultSpec` 、 `clickVoice` 、 `Render` 开始 |
| [internal/mixer/mixer.go](internal/mixer/mixer.go) | 该目录下的业务实现或工具代码。可从 `Clip` 、 `Spec` 、 `Render` 、 `addBus` 开始 |
| [internal/ncm/export.go](internal/ncm/export.go) | 该目录下的业务实现或工具代码。可从 `Export` 、 `SaveCover` 、 `BuildID3v2` 、 `textFrame` 开始 |
| [internal/ncm/ffmpeg.go](internal/ncm/ffmpeg.go) | 该目录下的业务实现或工具代码。可从 `execFFmpeg` 开始 |
| [internal/ncm/ncm.go](internal/ncm/ncm.go) | 该目录下的业务实现或工具代码。可从 `Meta` 、 `ArtistNames` 、 `File` 、 `IsNCM` 开始 |
| [internal/ncm/ncm_test.go](internal/ncm/ncm_test.go) | 验证功能或回归场景。可从 `buildNCM` 、 `TestNCMRoundTrip` 、 `TestSafeName` 、 `TestNCMContainerDriftResync` 开始 |
| [internal/project/project.go](internal/project/project.go) | 该目录下的业务实现或工具代码。可从 `Cue` 、 `Project` 、 `Summary` 、 `NewID` 开始 |
| [internal/selftest/realmaterial_test.go](internal/selftest/realmaterial_test.go) | 验证功能或回归场景。可从 `realSource` 、 `bandEnergies` 、 `ratios` 、 `fmt3` 开始 |
| [internal/selftest/selftest_test.go](internal/selftest/selftest_test.go) | 验证功能或回归场景。可从 `goertzel` 、 `synthSong` 、 `TestSeparationRemovesCenteredVocal` 、 `TestSeparationKeepsLevelAndSides` 开始 |
| [internal/selftest/vocalremoval_test.go](internal/selftest/vocalremoval_test.go) | 验证功能或回归场景。可从 `synthMix` 、 `TestVocalRemovalDepthAndSidePreservation` 开始 |
| [internal/separate/dsp.go](internal/separate/dsp.go) | STFT 分离和快速分离。可从 `Params` 、 `DefaultParams` 、 `FastParams` 、 `Result` 开始 |
| [internal/separate/external.go](internal/separate/external.go) | 该目录下的业务实现或工具代码。可从 `Progress` 、 `Backend` 、 `BackendOptions` 、 `DetectBackends` 开始 |
| [internal/tts/tts.go](internal/tts/tts.go) | 该目录下的业务实现或工具代码。可从 `Voice` 、 `Request` 、 `Engine` 、 `NewEngine` 开始 |
| [internal/winexec/winexec.go](internal/winexec/winexec.go) | 该目录下的业务实现或工具代码。可从 `Command` 、 `Configure` 开始 |
| [internal/winexec/winexec_other.go](internal/winexec/winexec_other.go) | 该目录下的业务实现或工具代码。可从 `configure` 开始 |
| [internal/winexec/winexec_windows.go](internal/winexec/winexec_windows.go) | 该目录下的业务实现或工具代码。可从 `configure` 开始 |
| [main.go](main.go) | Wails 启动与绑定。可从 `main` 、 `mediaMiddleware` 、 `probeBootLog` 、 `fatal` 开始 |
| [scripts/diag_cdp.mjs](scripts/diag_cdp.mjs) | 提供运行、构建或部署辅助。可从 `send` 开始 |
| [scripts/goenv.sh](scripts/goenv.sh) | 提供运行、构建或部署辅助 |
| [scripts/list_windows.py](scripts/list_windows.py) | 提供运行、构建或部署辅助。可从 `cb` 开始 |
| [scripts/screenshot.py](scripts/screenshot.py) | 提供运行、构建或部署辅助 |
| [scripts/screenshot_window.py](scripts/screenshot_window.py) | 提供运行、构建或部署辅助。可从 `RECT` 开始 |
| [tools/analyze/main.go](tools/analyze/main.go) | 应用或子模块入口。可从 `bandEnergies` 、 `fft` 、 `mono` 、 `splitChannels` 开始 |
| [wails.json](wails.json) | 提供工程配置、界面资源或结构化数据 |

## 第三方、框架及设计器文件

这些文件主要由上游依赖、构建框架或设计器提供。面试讲解可从它们如何支撑项目入手。

- [frontend/wailsjs/go/main/App.d.ts](frontend/wailsjs/go/main/App.d.ts)
- [frontend/wailsjs/go/main/App.js](frontend/wailsjs/go/main/App.js)
- [frontend/wailsjs/go/models.ts](frontend/wailsjs/go/models.ts)
- [frontend/wailsjs/runtime/package.json](frontend/wailsjs/runtime/package.json)
- [frontend/wailsjs/runtime/runtime.d.ts](frontend/wailsjs/runtime/runtime.d.ts)
- [frontend/wailsjs/runtime/runtime.js](frontend/wailsjs/runtime/runtime.js)

本页列出 54 个可阅读的项目文件，以及 6 个第三方或生成文件。

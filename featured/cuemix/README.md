# CueMix 耳返排练工具

给排练者把伴奏和节拍、口令等提示送到不同声道，并导出可交付音频。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [main.go](main.go) | Wails 启动与绑定 |
| [app.go](app.go) | 导入、分离、节拍、提示与导出编排 |
| [internal/separate/dsp.go](internal/separate/dsp.go) | STFT 分离和快速分离 |
| [internal/mixer](internal/mixer) | 混音与声道路由 |
| [frontend/src](frontend/src) | 交互界面与播放控制 |

## 一条业务链路

选择音频后由 Go 解码并记录源信息。分离、节拍和提示分别生成音轨，导出时按时间与声道合成。可从 Separate 跟到 SeparateSTFT，再看 ExportMix 如何消费产物。

## 运行与验证

在 Windows 配置 Go、Node、Wails CLI 和 WebView2。先在 frontend 安装依赖并构建，再执行 wails build。已验证 go test ./internal/ncm，整包构建待补齐外部依赖。

## 面试可能会问

**为什么要分左右声道？**

让伴奏和排练指令各走一路，接收端可独立使用。演示时放一段自备音频，用耳机确认两路信号。

**STFT 能保证把人声完全分离吗？**

混音中人声与乐器可能共享位置和频段。这里应讲清窗函数、频域掩蔽和重建，再用不同素材比较残留和失真，避免承诺任意音源的分离质量。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)

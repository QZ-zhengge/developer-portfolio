# Windows 桌面取色器

在 Windows 桌面选取像素并读取颜色值，适合用短演示呈现交互结果。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [main.cpp](main.cpp) | Win32 入口与窗口消息处理 |
| [color_Choose.slnx](color_Choose.slnx) | Visual Studio 解决方案 |
| [color_Choose.vcxproj](color_Choose.vcxproj) | 编译与链接配置 |

## 一条业务链路

从 wWinMain 追踪窗口初始化，再沿消息处理读屏幕取样与颜色显示。可用两个已知颜色的色块对比输入与输出。

## 运行与验证

用带 C++ 桌面开发工作负载的 Visual Studio 打开解决方案，选择本机工具集后构建。原目录有 EXE，本归档副本未重新编译。

## 面试可能会问

**为什么选择 Win32？**

工具的核心是桌面采样和轻量交互，原生窗口消息足以实现。

**双屏缩放不一致会出现什么问题？**

窗口坐标与屏幕像素可能不在同一坐标系。需要在多屏、不同 DPI 和负坐标布局下验证采样点。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)

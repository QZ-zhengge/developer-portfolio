# Windows 硬件温度监控

从硬件监控来源采集温度与系统统计，在网页上展示。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [backend/app.py](backend/app.py) | Flask、温度读取与统计 |
| [frontend/index.html](frontend/index.html) | 状态界面 |
| [requirements.txt](requirements.txt) | Python 依赖 |
| [start.bat](start.bat) | 本地启动辅助 |
| [README.txt](README.txt) | 原始说明 |

## 一条业务链路

后端读取硬件监控数据并收集系统指标，前端定期请求接口刷新。可从 get_temperatures_lhm 跟到 collect_stats 和 api_stats。

## 运行与验证

按依赖文件准备 Python 环境，另行获取兼容的 LibreHardwareMonitor 或所需硬件数据来源。当前设备未重新验证传感器。

## 面试可能会问

**机器读不到温度时怎么办？**

把缺失、读取失败和真实零值区分开，说明硬件工具和权限，并用模拟输入验证页面。

**为什么定期采样？**

温度和利用率随时间变化。选择间隔时权衡响应速度、轮询开销与噪声。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)

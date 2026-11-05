# DST 轻量监控

仅用 Python 标准库，零依赖。读取 DST 专用服务器日志，通过 SSE 把状态和日志实时推到网页。

## 文件
- `dst_monitor.py` — 监控主程序（HTTP + SSE，内联网页）
- `mods/autopause/` — 自动暂停 Mod（无人暂停/有人恢复，并向日志打印 `[AUTOPAUSE]` 标记）
- `install_monitor.sh` — 注册为 systemd 服务的示例脚本

## 快速使用
```bash
# 依赖：仅 Python3（Ubuntu 自带）
cd ~/monitor
MONITOR_TOKEN=你的随机串 python3 dst_monitor.py
# 浏览器打开 http://127.0.0.1:8080/  (有 token 则加 ?token=你的随机串)
```

## 注册为系统服务
```bash
sudo bash install_monitor.sh
# 改 /etc/systemd/system/dst-monitor.service 里的 MONITOR_TOKEN，然后：
sudo systemctl restart dst-monitor
```

## 本机查看（推荐，零额外资源）
监控只绑 127.0.0.1，不开放公网端口。在**你自己的电脑**上打 SSH 隧道：
```powershell
ssh -N -L 8080:127.0.0.1:8080 你的用户名@你的VPS地址
```
然后浏览器开 `http://127.0.0.1:8080/`。

## 环境变量
| 变量 | 默认 | 说明 |
|------|------|------|
| MONITOR_HOST | 127.0.0.1 | 监听地址 |
| MONITOR_PORT | 8080 | Web 端口 |
| MONITOR_TOKEN | 空 | 留空=不鉴权；设了则所有路由需 `?token=` |
| DST_LOG_FILE | ~/dst_server/bin/logs/server_log.txt | 监控的日志文件 |
| MONITOR_POLL | 3 | 日志/进程轮询间隔(秒) |
| MONITOR_SSE_TICK | 3 | SSE 推送间隔(秒) |
| MONITOR_MAX_LINES | 2000 | 内存保留的最大日志行数 |

## 资源占用
常驻内存约 15–30MB，CPU 几乎可忽略（3 秒轮询 + 增量读日志）。要更省可把
`MONITOR_POLL` 调到 5–10 秒。

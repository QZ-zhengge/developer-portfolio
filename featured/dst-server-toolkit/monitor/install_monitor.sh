#!/usr/bin/env bash
# 把监控注册为 systemd 服务（以执行本脚本的用户身份运行）
# 用法: sudo bash install_monitor.sh
set -e

if [ -z "$SUDO_USER" ]; then
  echo "请用 sudo 运行: sudo bash $0" >&2
  exit 1
fi

USER_HOME=$(eval echo ~"$SUDO_USER")
MON_HOME="$USER_HOME/monitor"
SRV=/etc/systemd/system/dst-monitor.service

grep -q '^MONITOR_TOKEN=' "$MON_HOME/dst_monitor.py" >/dev/null 2>&1 || true

cat > "$SRV" <<EOF
[Unit]
Description=DST Lightweight Monitor
After=network.target

[Service]
User=$SUDO_USER
WorkingDirectory=$MON_HOME
Environment=MONITOR_HOST=127.0.0.1
Environment=MONITOR_PORT=8080
Environment=MONITOR_TOKEN=请改成强随机串
Environment=DST_LOG_FILE=$USER_HOME/dst_server/bin/logs/server_log.txt
ExecStart=/usr/bin/python3 $MON_HOME/dst_monitor.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now dst-monitor
echo "已安装并启动 dst-monitor -> http://127.0.0.1:8080"
echo "记得把服务文件里的 MONITOR_TOKEN 改成你自己的强随机串，再: sudo systemctl restart dst-monitor"

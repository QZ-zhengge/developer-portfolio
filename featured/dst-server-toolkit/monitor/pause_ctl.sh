#!/bin/bash
# DST 进程启停控制（SIGSTOP/SIGCONT 内核级进程冻结/恢复）
# 用法： pause_ctl.sh {pause|resume|toggle|status}
# 输出： PAUSED  表示当前已暂停；RUNNING 表示当前在运行
#        ERROR <message>  失败
set -e

PROC_NAME="dontstarve_dedicated_server_nullrenderer"

# 找到 DST 主进程 PID
find_pid() {
    pgrep -f "$PROC_NAME" | head -1
}

is_paused() {
    local pid="$1"
    [ -z "$pid" ] && return 1
    local state
    state=$(awk '/^State:/ {print $2}' "/proc/$pid/status" 2>/dev/null)
    [ "$state" = "T" ]   # T = stopped
}

cmd_status() {
    local pid
    pid=$(find_pid)
    if [ -z "$pid" ]; then
        echo "ERROR no process found"
        exit 1
    fi
    if is_paused "$pid"; then
        echo "PAUSED pid=$pid"
    else
        echo "RUNNING pid=$pid"
    fi
}

cmd_pause() {
    local pid
    pid=$(find_pid)
    if [ -z "$pid" ]; then
        echo "ERROR no process found"
        exit 1
    fi
    if is_paused "$pid"; then
        echo "PAUSED pid=$pid (already paused)"
        exit 0
    fi
    if kill -STOP "$pid" 2>/dev/null; then
        echo "PAUSED pid=$pid"
    else
        echo "ERROR failed to SIGSTOP $pid"
        exit 1
    fi
}

cmd_resume() {
    local pid
    pid=$(find_pid)
    if [ -z "$pid" ]; then
        echo "ERROR no process found"
        exit 1
    fi
    if ! is_paused "$pid"; then
        echo "RUNNING pid=$pid (already running)"
        exit 0
    fi
    if kill -CONT "$pid" 2>/dev/null; then
        echo "RUNNING pid=$pid"
    else
        echo "ERROR failed to SIGCONT $pid"
        exit 1
    fi
}

cmd_toggle() {
    local pid
    pid=$(find_pid)
    if [ -z "$pid" ]; then
        echo "ERROR no process found"
        exit 1
    fi
    if is_paused "$pid"; then
        cmd_resume
    else
        cmd_pause
    fi
}

case "${1:-status}" in
    pause)   cmd_pause   ;;
    resume)  cmd_resume  ;;
    toggle)  cmd_toggle  ;;
    status)  cmd_status  ;;
    *)       echo "ERROR usage: $0 {pause|resume|toggle|status}"; exit 2 ;;
esac

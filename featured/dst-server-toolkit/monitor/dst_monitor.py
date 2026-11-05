#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DST 轻量级监控：读取专用服务器日志，通过 SSE 实时推送到网页。
仅使用 Python 标准库，零依赖，资源占用极低（常驻内存约 15-30MB）。
"""
import os
import re
import time
import json
import threading
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

# ------------------------- 配置（可用环境变量覆盖） -------------------------
LOG_DIR      = os.environ.get("DST_LOG_DIR", os.path.expanduser("~/dst_server/bin/logs"))
LOG_FILE     = os.environ.get("DST_LOG_FILE", os.path.join(LOG_DIR, "server_log.txt"))
PROC_MATCH   = os.environ.get("DST_PROC", "dontstarve_dedicated_server")
WEB_HOST     = os.environ.get("MONITOR_HOST", "127.0.0.1")
WEB_PORT     = int(os.environ.get("MONITOR_PORT", "8080"))
ACCESS_TOKEN = os.environ.get("MONITOR_TOKEN", "")   # 留空 = 不鉴权
PAUSE_TOKEN  = os.environ.get("PAUSE_TOKEN",  "CHANGE_ME")  # 启停按钮密码
# 暂停实现：用 Linux SIGSTOP/SIGCONT 信号冻结/恢复 DST 进程（内核级）
# 优点：完全冻结模拟、时间不动、CPU 归 0；Mod 沙箱里做不了这件事
# 风险：暂停期间 UDP 收发暂停，玩家在服时点暂停会被踢出（属于"安全失败"）
PAUSE_SCRIPT = os.environ.get("PAUSE_SCRIPT",  "/root/monitor/pause_ctl.sh")  # 启停控制 shell 脚本
MAX_LINES    = int(os.environ.get("MONITOR_MAX_LINES", "2000"))
POLL         = float(os.environ.get("MONITOR_POLL", "3"))    # 日志/进程轮询间隔(秒)
SSE_TICK     = float(os.environ.get("MONITOR_SSE_TICK", "3"))  # SSE 推送间隔(秒)

# ------------------------- 共享状态 -------------------------
log_lines = []                 # 行环形缓冲: [(counter, text), ...]
log_lock = threading.Lock()
line_counter = 0               # 累计行数（单调递增）
counter_lock = threading.Lock()

status = {"state": "unknown", "players": 0, "process": False, "uptime": 0, "ts": 0,
          "manual_paused": False}  # 手动暂停状态（SIGSTOP=true；进程存活但 stopped）
status_lock = threading.Lock()

proc_start = 0.0               # 进程首次被观察到存活的时间
proc_lock = threading.Lock()

AUTOPAUSE_RE = re.compile(r"\[AUTOPAUSE\]\s*state=(\w+)\s*players=(\d+)")

# ------------------------- 网页仪表盘（内联，无额外静态文件） -------------------------
HTML = r"""<!doctype html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>饥荒服务器监控</title>
<style>
  :root{--bg:#11141a;--fg:#e6e6e6;--muted:#8a93a6;--accent:#4cc2ff;--ok:#3ddc84;--warn:#ffb454;--bad:#ff5c5c;}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,Segoe UI,Roboto,monospace}
  header{padding:12px 16px;display:flex;gap:16px;align-items:center;border-bottom:1px solid #222;flex-wrap:wrap}
  .badge{padding:4px 10px;border-radius:999px;font-weight:600;font-size:13px}
  .s-online{background:rgba(61,220,132,.15);color:var(--ok)}
  .s-paused{background:rgba(255,180,84,.15);color:var(--warn)}
  .s-offline{background:rgba(255,92,92,.15);color:var(--bad)}
  .s-unknown{background:rgba(138,147,166,.15);color:var(--muted)}
  .meta{color:var(--muted);font-size:13px}
  .controls{padding:8px 16px;border-bottom:1px solid #222;display:flex;gap:12px;align-items:center}
  button{background:#1c2230;color:var(--fg);border:1px solid #2a3142;border-radius:6px;padding:4px 10px;cursor:pointer}
  button:hover{border-color:var(--accent)}
  #log{margin:0;padding:10px 16px;height:calc(100vh - 104px);overflow:auto;white-space:pre-wrap;word-break:break-all;font-size:13px}
</style>
</head>
<body>
<header>
  <strong>饥荒服务器监控</strong>
  <span id="state" class="badge s-unknown">未知</span>
  <span id="mp" class="badge s-unknown" style="display:none">手动暂停</span>
  <span class="meta">玩家：<b id="players">0</b></span>
  <span class="meta">进程：<b id="proc">-</b></span>
  <span class="meta">运行：<b id="uptime">-</b></span>
</header>
<div class="controls">
  <button id="autoscroll">自动滚动：开</button>
  <button id="clear">清屏</button>
  <input id="ptoken" type="password" placeholder="启停密码" style="background:#1c2230;color:#e6e6e6;border:1px solid #2a3142;border-radius:6px;padding:4px 8px;width:120px">
  <button id="btn-pause" style="border-color:#ff5c5c;color:#ff5c5c">⏸ 暂停</button>
  <button id="btn-resume" style="border-color:#3ddc84;color:#3ddc84">▶ 恢复</button>
  <button id="btn-toggle">⇆ 切换</button>
  <span class="meta" id="conn">连接中…</span>
  <span class="meta" id="msg" style="margin-left:auto"></span>
</div>
<pre id="log"></pre>
<script>
const logEl = document.getElementById('log');
let autoscroll = true;
document.getElementById('autoscroll').onclick = (e)=>{
  autoscroll = !autoscroll;
  e.target.textContent = '自动滚动：' + (autoscroll?'开':'关');
};
document.getElementById('clear').onclick = ()=>{ logEl.textContent=''; };
function scroll(){ if(autoscroll) logEl.scrollTop = logEl.scrollHeight; }
function setBadge(state){
  const el=document.getElementById('state');
  el.className='badge';
  const map={online:'s-online',running:'s-online',paused:'s-paused',offline:'s-offline',unknown:'s-unknown'};
  el.classList.add(map[state]||'s-unknown');
  const txt={online:'运行中',running:'运行中',paused:'已暂停',offline:'离线',unknown:'未知'};
  el.textContent=txt[state]||'未知';
}
function fmtUptime(s){
  if(!s) return '-';
  const h=Math.floor(s/3600), m=Math.floor((s%3600)/60), sec=s%60;
  return (h?h+'h ':'')+m+'m '+sec+'s';
}
function apply(d){
  if(d.status){
    setBadge(d.status.state);
    document.getElementById('players').textContent=d.status.players;
    document.getElementById('proc').textContent=d.status.process?'存活':'无';
    document.getElementById('uptime').textContent=fmtUptime(d.status.uptime);
    const mp = document.getElementById('mp');
    if (d.status.manual_paused) { mp.style.display = 'inline-block'; } else { mp.style.display = 'none'; }
  }
  if(d.lines && d.lines.length){
    logEl.textContent += d.lines.join('\n') + '\n';
    const max=2000;
    let lines=logEl.textContent.split('\n');
    if(lines.length>max){ lines=lines.slice(lines.length-max); logEl.textContent=lines.join('\n'); }
    scroll();
  }
}
// 启停控制
const tk = new URLSearchParams(location.search).get('token') || '';
const savedTok = (() => { try { return localStorage.getItem('dst_pause_token') || ''; } catch (e) { return ''; } })();
const tokenInput = document.getElementById('ptoken');
if (savedTok) tokenInput.value = savedTok;
const msgEl = document.getElementById('msg');
function showMsg(text, color) { msgEl.textContent = text; msgEl.style.color = color || '#8a93a6'; }
function callPauseApi(path) {
  const t = (tokenInput.value || '').trim();
  if (!t) { showMsg('请先输入启停密码', '#ff5c5c'); tokenInput.focus(); return; }
  try { localStorage.setItem('dst_pause_token', t); } catch (e) {}
  showMsg('请求中…', '#ffb454');
  fetch(path + '?token=' + encodeURIComponent(t), { method: 'POST' })
    .then(r => r.json().then(j => ({ ok: r.ok, code: r.status, body: j })))
    .then(({ ok, code, body }) => {
      if (ok) {
        showMsg('✓ ' + (body.action || path) + ' 成功', '#3ddc84');
      } else {
        showMsg('✗ ' + (body && body.error ? body.error : ('HTTP ' + code)), '#ff5c5c');
      }
      setTimeout(() => { if (msgEl.textContent.indexOf('✓') === 0 || msgEl.textContent.indexOf('✗') === 0) showMsg(''); }, 4000);
    })
    .catch(err => showMsg('✗ 请求失败：' + err.message, '#ff5c5c'));
}
document.getElementById('btn-pause').onclick  = () => callPauseApi('/api/pause');
document.getElementById('btn-resume').onclick = () => callPauseApi('/api/resume');
document.getElementById('btn-toggle').onclick = () => callPauseApi('/api/toggle');
let es;
function connect(){
  const tk = new URLSearchParams(location.search).get('token');
  es = new EventSource('/api/stream' + (tk?('?token='+encodeURIComponent(tk)):''));
  es.addEventListener('update', e=>{ apply(JSON.parse(e.data)); document.getElementById('conn').textContent='已连接'; });
  es.addEventListener('ping', ()=>{ document.getElementById('conn').textContent='已连接'; });
  es.onerror = ()=>{ document.getElementById('conn').textContent='重连中…'; };
}
connect();
</script>
</body>
</html>"""


# ------------------------- 日志处理 -------------------------
def add_line(line):
    global line_counter
    with counter_lock:
        line_counter += 1
        cnt = line_counter
    with log_lock:
        log_lines.append((cnt, line))
        if len(log_lines) > MAX_LINES:
            del log_lines[0]
    m = AUTOPAUSE_RE.search(line)
    if m:
        with status_lock:
            status["state"] = m.group(1)
            status["players"] = int(m.group(2))
            status["ts"] = time.time()


current_file = {"path": None, "pos": 0}


def newest_log_file():
    if LOG_FILE and os.path.isfile(LOG_FILE):
        return LOG_FILE
    try:
        d = LOG_DIR
        files = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".txt")]
        if not files:
            return None
        return max(files, key=os.path.getmtime)
    except Exception:
        return None


def watch_log():
    while True:
        try:
            path = newest_log_file()
            if path:
                if path != current_file["path"]:
                    current_file["path"] = path
                    current_file["pos"] = 0
                size = os.path.getsize(path)
                if size < current_file["pos"]:
                    current_file["pos"] = 0   # 日志被滚动，从头读
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    f.seek(current_file["pos"])
                    for line in f:
                        line = line.rstrip("\n").rstrip("\r")
                        if line:
                            add_line(line)
                    current_file["pos"] = f.tell()
        except Exception:
            pass
        time.sleep(POLL)


# ------------------------- 进程 / 状态 -------------------------
def check_process():
    try:
        r = subprocess.run(["pgrep", "-f", PROC_MATCH],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return r.returncode == 0
    except Exception:
        return False


def read_pause_file():
    """通过 /root/monitor/pause_ctl.sh status 查当前是否 paused（SIGSTOP）"""
    try:
        out = subprocess.run([PAUSE_SCRIPT, "status"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip().startswith("PAUSED")
    except Exception:
        return False


def write_pause_file(paused):
    """通过 /root/monitor/pause_ctl.sh pause/resume 操作 DST 进程"""
    try:
        action = "pause" if paused else "resume"
        r = subprocess.run([PAUSE_SCRIPT, action],
                           capture_output=True, text=True, timeout=5)
        return r.returncode == 0
    except Exception:
        return False


def toggle_pause_file():
    """通过 pause_ctl.sh toggle 翻转；返回 (ok, paused_now)"""
    try:
        r = subprocess.run([PAUSE_SCRIPT, "toggle"],
                           capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            return (False, False)
        return (True, r.stdout.strip().startswith("PAUSED"))
    except Exception:
        return (False, False)


def watch_status():
    global proc_start
    while True:
        alive = check_process()
        with proc_lock:
            if alive and proc_start == 0:
                proc_start = time.time()
            elif not alive:
                proc_start = 0
            up = int(time.time() - proc_start) if (alive and proc_start) else 0
        with status_lock:
            status["process"] = alive
            status["uptime"] = up
            status["manual_paused"] = read_pause_file()
            if not alive:
                status["state"] = "offline"
        time.sleep(POLL)


# ------------------------- HTTP / SSE -------------------------
def authorized(qs, headers):
    if not ACCESS_TOKEN:
        return True
    tok = qs.get("token", [None])[0]
    if not tok:
        tok = headers.get("X-Token") or headers.get("Authorization", "").replace("Bearer ", "")
    return tok == ACCESS_TOKEN


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # 静默访问日志，省 IO

    def _auth(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if not authorized(qs, self.headers):
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"forbidden")
            return False
        return True

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            if not self._auth():
                return
            self.serve_index()
        elif u.path == "/api/stream":
            if not self._auth():
                return
            self.serve_sse()
        elif u.path == "/api/snapshot":
            if not self._auth():
                return
            self.serve_snapshot()
        elif u.path in ("/api/pause", "/api/resume", "/api/toggle"):
            if not self._pause_auth():
                return
            self.serve_pause(u.path)
        else:
            self.send_error(404)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path in ("/api/pause", "/api/resume", "/api/toggle"):
            if not self._pause_auth():
                return
            self.serve_pause(u.path)
        else:
            self.send_error(404)

    def _pause_auth(self):
        """启停密码鉴权（独立于 MONITOR_TOKEN）；支持 ?token= / X-Token / JSON body"""
        tok = ""
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        tok = qs.get("token", [None])[0] or ""
        if not tok:
            tok = self.headers.get("X-Token", "")
        if not tok:
            # 尝试读 body
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
                if 0 < length < 1024:
                    raw = self.rfile.read(length)
                    if raw:
                        try:
                            j = json.loads(raw.decode("utf-8"))
                            if isinstance(j, dict):
                                tok = str(j.get("token", "") or "")
                        except Exception:
                            pass
            except Exception:
                pass
        if tok != PAUSE_TOKEN:
            body = json.dumps({"ok": False, "error": "invalid token"}).encode("utf-8")
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return False
        return True

    def serve_pause(self, path):
        if path == "/api/pause":
            ok = write_pause_file(True)
            action = "pause"
        elif path == "/api/resume":
            ok = write_pause_file(False)
            action = "resume"
        else:  # /api/toggle
            ok, paused = toggle_pause_file()
            action = "toggle"
            if ok:
                with status_lock:
                    status["manual_paused"] = paused
        if ok and action in ("pause", "resume"):
            with status_lock:
                status["manual_paused"] = (action == "pause")
        # 读一次最终状态
        cur = read_pause_file()
        body = json.dumps({
            "ok": ok,
            "action": action,
            "paused": cur,
            "error": None if ok else "write file failed"
        }).encode("utf-8")
        self.send_response(200 if ok else 500)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_index(self):
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_snapshot(self):
        with log_lock:
            lines = [l for _, l in log_lines[-200:]]
        with status_lock:
            st = dict(status)
        data = json.dumps({"status": st, "lines": lines}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _sse(self, event, data):
        self.wfile.write(("event: %s\ndata: %s\n\n" % (event, data)).encode("utf-8"))
        self.wfile.flush()

    def serve_sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")  # 关 nginx 缓冲
        self.end_headers()

        with counter_lock:
            client_counter = line_counter
        with log_lock:
            lines = [l for c, l in log_lines if c <= client_counter]
        with status_lock:
            st = dict(status)
        self._sse("update", json.dumps({"status": st, "lines": lines}))

        try:
            while True:
                time.sleep(SSE_TICK)
                with log_lock:
                    new = [(c, l) for c, l in log_lines if c > client_counter]
                with status_lock:
                    st = dict(status)
                if new:
                    client_counter = new[-1][0]
                    self._sse("update", json.dumps({"status": st, "lines": [l for _, l in new]}))
                else:
                    self._sse("ping", "1")  # 心跳保活
        except (BrokenPipeError, ConnectionResetError):
            pass


def main():
    t1 = threading.Thread(target=watch_log, daemon=True)
    t2 = threading.Thread(target=watch_status, daemon=True)
    t1.start()
    t2.start()
    srv = ThreadingHTTPServer((WEB_HOST, WEB_PORT), Handler)
    print("DST monitor listening on http://%s:%d" % (WEB_HOST, WEB_PORT))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main()

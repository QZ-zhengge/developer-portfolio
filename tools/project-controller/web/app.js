// 每 3 秒拉一次 /api/status，渲染项目卡片
const $ = (sel) => document.querySelector(sel);
const fmt = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString([], { hour12: false });
};
const esc = (s) => (s == null ? "" : String(s)
  .replace(/&/g, "&amp;")
  .replace(/</g, "&lt;")
  .replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;")
  .replace(/'/g, "&#39;"));

function render(data) {
  const list = data.Projects || [];
  $("#summary").textContent = `共 ${data.TotalProjects} 个项目 · ${data.RunningProjects} 个运行中`;
  $("#last-update").textContent = "更新于 " + fmt(data.GeneratedAt);

  const main = $("#projects");
  const empty = $("#empty");
  if (list.length === 0) {
    main.innerHTML = "";
    empty.hidden = false;
    return;
  }
  empty.hidden = true;
  main.innerHTML = list.map(p => `
    <article class="project">
      <div class="head">
        <span class="dot-color" style="background:${esc(p.Color || '#0078D4')}"></span>
        <span class="name">${esc(p.Name)}</span>
        <span style="flex:1"></span>
        <span class="status ${esc(p.State)}">${esc(p.State)}</span>
      </div>
      ${(p.ProcessId || p.StartedAt) ? `
        <div class="meta-row">
          ${p.ProcessId ? `<span>PID ${esc(p.ProcessId)}</span>` : ""}
          ${p.StartedAt ? `<span>启动 ${esc(p.StartedAt)}</span>` : ""}
        </div>` : ""}
      ${p.WorkingDirectory ? `<div class="path" title="${esc(p.WorkingDirectory)}">${esc(p.WorkingDirectory)}</div>` : ""}
      ${p.LastOutput ? `<pre class="output">${esc(p.LastOutput)}</pre>` : ""}
      <div class="cmd-stats">${p.CommandCount} 条命令 · ${p.AutoStartCount} 条自启</div>
    </article>
  `).join("");
}

async function refresh() {
  try {
    const res = await fetch("/api/status", { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    render(data);
  } catch (e) {
    $("#last-update").textContent = "拉取失败：" + e.message;
  }
}

refresh();
setInterval(refresh, 3000);

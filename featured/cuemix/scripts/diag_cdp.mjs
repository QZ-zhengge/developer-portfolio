// 连接 WebView2 远程调试端口，抓取页面真实状态与 JS 报错。
// 用法：先以 WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=9223" 启动 CueMix.exe，
// 再运行 node diag_cdp.mjs [port]
const port = process.argv[2] || '9223'

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
const pages = list.filter((t) => t.type === 'page')
console.log('targets:', list.map((t) => `${t.type}:${t.title}:${t.url}`).join(' | '))
const page = pages[0]
if (!page) {
  console.error('没有找到 page 目标')
  process.exit(1)
}

const ws = new WebSocket(page.webSocketDebuggerUrl)
let id = 0
const pending = new Map()
function send(method, params = {}) {
  return new Promise((res, rej) => {
    const i = ++id
    pending.set(i, res)
    ws.send(JSON.stringify({ id: i, method, params }))
    setTimeout(() => { if (pending.has(i)) { pending.delete(i); rej(new Error('timeout ' + method)) } }, 20000)
  })
}
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data)
  if (m.id && pending.has(m.id)) {
    pending.get(m.id)(m.result)
    pending.delete(m.id)
  } else if (m.method === 'Runtime.exceptionThrown') {
    console.log('>>> EXCEPTION:', JSON.stringify(m.params.exceptionDetails).slice(0, 1500))
  } else if (m.method === 'Runtime.consoleAPICalled') {
    const txt = (m.params.args || []).map((a) => a.value ?? a.description ?? '').join(' ')
    if (m.params.type === 'error' || m.params.type === 'warning') {
      console.log(`>>> console.${m.params.type}:`, txt.slice(0, 800))
    }
  }
}
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j })

await send('Runtime.enable')
await send('Page.enable')
// 挂错误收集器后整页刷新，从头捕获
await send('Runtime.evaluate', {
  expression: `window.__errs=[];window.addEventListener('error',e=>window.__errs.push('error: '+e.message+' @ '+(e.filename||'')+':'+e.lineno+':'+e.colno));window.addEventListener('unhandledrejection',e=>window.__errs.push('rejection: '+(e.reason&&e.reason.stack||String(e.reason))));'hooked'`,
})
await send('Page.reload')
await new Promise((r) => setTimeout(r, 14000))

const snap = await send('Runtime.evaluate', {
  expression: `JSON.stringify({
    readyState: document.readyState,
    appChildren: document.getElementById('app') ? document.getElementById('app').children.length : -1,
    appHtmlLen: document.getElementById('app') ? document.getElementById('app').innerHTML.length : -1,
    topbar: !!document.querySelector('.topbar'),
    devicebar: !!document.querySelector('.devicebar, [class*=device]'),
    bootErr: (document.querySelector('.banner.bad')||{}).textContent || null,
    bodyText: (document.body.innerText||'').replace(/\\s+/g,' ').slice(0, 500),
    hasGo: !!(window.go && window.go.main && window.go.main.App),
    hasRuntime: !!window.runtime,
    errs: window.__errs || 'no-collector'
  })`,
  returnByValue: true,
})
console.log('SNAPSHOT:', snap.result.value)
ws.close()
process.exit(0)

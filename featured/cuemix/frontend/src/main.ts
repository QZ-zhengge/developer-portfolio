import { createApp } from 'vue'
import App from './App.vue'
import './style.css'

const app = createApp(App)

// Vue 内部错误（渲染/patch 等）不一定走 window.onerror，必须挂 errorHandler 才能抓到
app.config.errorHandler = (err, _inst, info) => {
  const msg = `${(err as Error)?.stack || String(err)} [${info}]`
  window.__cmProbe?.('vue-error/' + msg.slice(0, 400))
  try {
    window.go?.main?.App.Log('error', 'vue-error: ' + msg.slice(0, 800)).catch(() => {})
  } catch { /* ignore */ }
  console.error('[vue]', err, info)
}

app.mount('#app')

// Vue 挂载成功的外部可见标记（诊断黑屏用）
window.__cmVueMounted = true
window.__cmProbe?.('vue-mounted')

<script setup lang="ts">
// 时间线：波形 + 节拍网格 + 编导提示标记 + 播放头。
// 用 canvas 绘制，几十万采样点的波形也能保持流畅。
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Cue } from '../types'

const props = defineProps<{
  duration: number
  position: number
  peaks: number[]
  cues: Cue[]
  bpm: number
  beatsPerBar: number
  clickEnabled: boolean
  clickReady: boolean
}>()

const emit = defineEmits<{
  (e: 'seek', sec: number): void
  (e: 'addCue', sec: number): void
  (e: 'moveCue', id: string, sec: number): void
}>()

const wrap = ref<HTMLDivElement | null>(null)
const canvas = ref<HTMLCanvasElement | null>(null)
const addMode = ref(false)
const width = ref(900)
const height = 132
const hoverX = ref<number | null>(null)

const css = getComputedStyle(document.documentElement)
function cvar(name: string, fallback: string): string {
  return css.getPropertyValue(name).trim() || fallback
}

function draw() {
  const cv = canvas.value
  if (!cv) return
  const dpr = window.devicePixelRatio || 1
  const w = width.value
  const h = height
  cv.width = Math.max(1, Math.floor(w * dpr))
  cv.height = Math.floor(h * dpr)
  cv.style.width = w + 'px'
  cv.style.height = h + 'px'
  const g = cv.getContext('2d')
  if (!g) return
  g.setTransform(dpr, 0, 0, dpr, 0, 0)
  g.clearRect(0, 0, w, h)

  const accent = cvar('--accent', '#4f8cff')
  const line = cvar('--line', '#2c3040')
  const dim = cvar('--text-faint', '#6b7288')
  const leftCol = cvar('--left', '#35d0a5')
  const rightCol = cvar('--right', '#ffa63d')
  const bg3 = cvar('--bg-3', '#1f2230')

  g.fillStyle = bg3
  g.fillRect(0, 0, w, h)

  const mid = h / 2
  const dur = props.duration || 1

  // ---- 节拍网格 ----
  if (props.clickEnabled && props.clickReady && props.bpm > 0) {
    const secPerBeat = 60 / props.bpm
    const pxPerBeat = (secPerBeat / dur) * w
    if (pxPerBeat > 2.5) {
      const beats = Math.ceil(dur / secPerBeat)
      for (let b = 0; b <= beats; b++) {
        const x = (b * secPerBeat) / dur * w
        const inBar = b % Math.max(1, props.beatsPerBar)
        g.strokeStyle = line
        g.globalAlpha = inBar === 0 ? 0.85 : 0.34
        g.beginPath()
        g.moveTo(x, 0)
        g.lineTo(x, h)
        g.stroke()
      }
      g.globalAlpha = 1
    }
  }

  // ---- 波形 ----
  const peaks = props.peaks
  if (peaks.length > 0) {
    const n = peaks.length
    const grad = g.createLinearGradient(0, 0, 0, h)
    grad.addColorStop(0, rightCol)
    grad.addColorStop(0.5, accent)
    grad.addColorStop(1, leftCol)
    g.fillStyle = grad
    g.globalAlpha = 0.85
    for (let i = 0; i < n; i++) {
      const x = (i / n) * w
      const amp = Math.max(0.6, Math.min(1, peaks[i]) * (h / 2 - 6))
      g.fillRect(x, mid - amp, Math.max(1, w / n - 0.4), amp * 2)
    }
    g.globalAlpha = 1
  } else {
    g.fillStyle = dim
    g.font = '12px sans-serif'
    g.textAlign = 'center'
    g.fillText('导入音乐后这里会显示波形', w / 2, mid)
  }

  // ---- 中线 ----
  g.strokeStyle = line
  g.globalAlpha = 0.8
  g.beginPath()
  g.moveTo(0, mid)
  g.lineTo(w, mid)
  g.stroke()
  g.globalAlpha = 1

  // ---- 编导提示标记 ----
  for (const c of props.cues) {
    const x = (c.timeSec / dur) * w
    if (x < -4 || x > w + 4) continue
    g.fillStyle = c.enabled ? leftCol : dim
    g.globalAlpha = c.enabled ? 0.95 : 0.4
    g.fillRect(x - 1, 0, 2, h)
    // 小三角头
    g.beginPath()
    g.moveTo(x - 5, 0)
    g.lineTo(x + 5, 0)
    g.lineTo(x, 8)
    g.closePath()
    g.fill()
    g.globalAlpha = 1

    if (c.text) {
      g.save()
      g.translate(x + 4, 20)
      g.font = '10.5px sans-serif'
      g.textAlign = 'left'
      const label = c.text.length > 14 ? c.text.slice(0, 14) + '…' : c.text
      const tw = g.measureText(label).width
      g.fillStyle = bg3
      g.globalAlpha = 0.8
      g.fillRect(0, -9, tw + 6, 13)
      g.globalAlpha = 1
      g.fillStyle = c.enabled ? leftCol : dim
      g.fillText(label, 3, 1)
      g.restore()
    }
  }

  // ---- 悬停线 ----
  if (hoverX.value != null) {
    g.strokeStyle = accent
    g.globalAlpha = 0.55
    g.setLineDash([3, 3])
    g.beginPath()
    g.moveTo(hoverX.value, 0)
    g.lineTo(hoverX.value, h)
    g.stroke()
    g.setLineDash([])
    g.globalAlpha = 1
  }

  // ---- 播放头 ----
  const px = props.duration > 0 ? (props.position / props.duration) * w : 0
  g.fillStyle = '#ffffff'
  g.fillRect(px - 1, 0, 2, h)
  g.beginPath()
  g.moveTo(px - 5, 0)
  g.lineTo(px + 5, 0)
  g.lineTo(px, 9)
  g.closePath()
  g.fill()
}

let ro: ResizeObserver | null = null

onMounted(() => {
  if (wrap.value) {
    width.value = wrap.value.clientWidth
    ro = new ResizeObserver(() => {
      if (wrap.value) {
        width.value = wrap.value.clientWidth
        draw()
      }
    })
    ro.observe(wrap.value)
  }
  draw()
})

onBeforeUnmount(() => {
  ro?.disconnect()
})

watch(
  () => [props.position, props.peaks, props.cues, props.duration, props.bpm, props.beatsPerBar, props.clickReady, width.value],
  () => draw(),
  { deep: true },
)

function xToSec(clientX: number): number {
  const cv = canvas.value
  if (!cv) return 0
  const rect = cv.getBoundingClientRect()
  const ratio = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width))
  return ratio * (props.duration || 0)
}

function onClick(e: MouseEvent) {
  const sec = xToSec(e.clientX)
  if (addMode.value) {
    emit('addCue', sec)
  } else {
    emit('seek', sec)
  }
}

function onMove(e: MouseEvent) {
  const cv = canvas.value
  if (!cv) return
  const rect = cv.getBoundingClientRect()
  hoverX.value = e.clientX - rect.left
  draw()
}

function onLeave() {
  hoverX.value = null
  draw()
}

const hoverTime = computed(() => {
  if (hoverX.value == null || !props.duration) return ''
  const sec = (hoverX.value / width.value) * props.duration
  const m = Math.floor(sec / 60)
  const s = (sec % 60).toFixed(2)
  return `${m}:${s.padStart(5, '0')}`
})
</script>

<template>
  <div class="card">
    <header>
      <span class="idx">▤</span>
      时间线与编导提示标记
      <span class="spacer" />
      <button class="tiny" :class="{ primary: addMode }" @click="addMode = !addMode">
        {{ addMode ? '● 点击波形即添加提示' : '＋ 添加提示模式' }}
      </button>
      <span class="mono-val" style="min-width: 58px; text-align: right">{{ hoverTime }}</span>
    </header>
    <div ref="wrap" style="padding: 8px 10px 10px">
      <canvas
        ref="canvas"
        :style="{ cursor: addMode ? 'crosshair' : 'pointer', display: 'block', borderRadius: '6px' }"
        @click="onClick"
        @mousemove="onMove"
        @mouseleave="onLeave"
      />
      <div class="hint" style="margin-top: 6px">
        <span class="badge left" style="margin-right: 6px">绿色标记 = 编导提示</span>
        <span class="badge" style="margin-right: 6px">白色 = 播放头</span>
        开启「添加提示模式」后点击波形即可在当前位置插入一条提示；否则点击波形是跳转播放位置。
      </div>
    </div>
  </div>
</template>

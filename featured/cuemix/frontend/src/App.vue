<script setup lang="ts">
// CueMix 主界面。
//
// 整体流程：导入音乐 → 人声剥离 → 生成节拍器 / 编排提示 → 播放（左耳返 / 右伴奏）→ 导出。
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api, mediaURL, onEvent, waitReady } from './bridge'
import { AudioEngine } from './audio/engine'
import TransportBar from './components/TransportBar.vue'
import Timeline from './components/Timeline.vue'
import MonitorPanel from './components/MonitorPanel.vue'
import CuePanel from './components/CuePanel.vue'
import DeviceBar from './components/DeviceBar.vue'
import SettingsModal from './components/SettingsModal.vue'
import type {
  AppInfo,
  Capabilities,
  Config,
  ConvertItem,
  Cue,
  ExportResult,
  Imported,
  ImportResult,
  Project,
  ProjectSummary,
  SeparateProgress,
} from './types'

const engine = new AudioEngine()

// ---------------- 状态 ----------------
const booting = ref(true)
const bootError = ref('')
const info = ref<AppInfo | null>(null)
const caps = ref<Capabilities | null>(null)
const cfg = ref<Config | null>(null)

const current = ref<Imported | null>(null)
const importing = ref(false)
const convertResults = ref<ConvertItem[]>([])
const convertFormat = ref('mp3')

const instRel = ref('')
const vocalRel = ref('')
const separated = ref(false)
// 产出当前伴奏的分离引擎版本；与后端当前版本不一致说明伴奏是旧算法产物，
// 必须提示用户重新剥离——否则「打开工程直接播放」听到的永远是旧结果。
// engineVersion 为 0 表示「没问到后端版本」，此时不做判定，避免误报。
const sepVersion = ref(0)
const engineVersion = ref(0)
const sepStale = computed(
  () => separated.value && engineVersion.value > 0 && sepVersion.value !== engineVersion.value,
)
const sepRunning = ref(false)
const sepPercent = ref(0)
const sepStage = ref('')
const sepDetail = ref('')
const sepNotes = ref<string[]>([])

const clickRel = ref('')
const clickReady = ref(false)

const cues = ref<Cue[]>([])
const peaks = ref<number[]>([])

const playing = ref(false)
const position = ref(0)
const duration = ref(0)
const sourceDuration = ref(0)
const levelsL = ref(0)
const levelsR = ref(0)

const outputs = ref<MediaDeviceInfo[]>([])
const inputs = ref<MediaDeviceInfo[]>([])
const outputId = ref('default')
const inputId = ref('')
const channelCount = ref(2)

const micActive = ref(false)
const micError = ref('')
const micLevel = ref(0)

const showSettings = ref(false)
const theme = ref<'dark' | 'light'>('dark')
const toast = ref<{ kind: 'ok' | 'warn' | 'bad' | 'info'; text: string } | null>(null)
const logLines = ref<string[]>([])

const projectName = ref('未命名工程')
const projects = ref<ProjectSummary[]>([])
const exporting = ref(false)
const lastExport = ref<ExportResult | null>(null)
const dragOver = ref(false)

// ---------------- 计算属性 ----------------
const isMono = computed(() => channelCount.value < 2)
const rightLabel = computed(() =>
  sepStale.value
    ? '旧版伴奏（分离引擎已升级，请重新剥离）'
    : separated.value
      ? '伴奏（已剥离人声）'
      : '原曲（尚未分离）',
)


function fmtTime(s: number): string {
  if (!isFinite(s) || s < 0) s = 0
  const m = Math.floor(s / 60)
  const sec = Math.floor(s % 60)
  return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
}

function notify(kind: 'ok' | 'warn' | 'bad' | 'info', text: string) {
  toast.value = { kind, text }
  api.log(kind === 'bad' ? 'error' : 'info', text).catch(() => {})
  window.setTimeout(() => {
    if (toast.value?.text === text) toast.value = null
  }, kind === 'bad' ? 9000 : 4200)
}

function logDebug(msg: string) {
  logLines.value.unshift(`${new Date().toLocaleTimeString()} ${msg}`)
  if (logLines.value.length > 200) logLines.value.pop()
}

// ---------------- 初始化 ----------------
onMounted(async () => {
  const probe = (s: string) => window.__cmProbe?.('app:' + s)
  probe('onmounted-start')
  applyTheme()
  probe('theme-ok')
  const t0 = performance.now()
  const mark = (m: string) => api.log('info', `boot ${m} +${Math.round(performance.now() - t0)}ms`).catch(() => {})
  const ok = await waitReady()
  probe('waitready-' + ok)
  if (!ok) {
    bootError.value = '未检测到后端接口，请通过 CueMix.exe 启动程序。'
    booting.value = false
    return
  }
  try {
    probe('info-start')
    info.value = await api.info()
    probe('info-ok')
    cfg.value = await api.getConfig()
    probe('config-ok')
    try {
      engineVersion.value = await api.engineVersion()
    } catch {
      engineVersion.value = 0
    }
    await mark('config')
    // 能力探测（TTS/ffmpeg/python）可能耗时数秒，放后台跑，绝不能挡住首帧渲染
    void api.capabilities().then((c) => {
      caps.value = c
      void mark('capabilities')
    })
    outputId.value = cfg.value.outputDeviceId || 'default'
    logDebug(`数据目录：${info.value.dataDir}`)

    probe('engine-start')
    await engine.ensure()
    probe('engine-ok')
    await mark('audio-engine')
    engine.onLevels = (lv) => {
      levelsL.value = lv.left
      levelsR.value = lv.right
    }
    channelCount.value = engine.outputChannelCount()
    applyGains()
    applyMonoPolicy()
    probe('devices-start')
    await refreshDevices()
    probe('devices-ok')
    await mark('devices')
    await loadProjectList()
    probe('projects-ok')
    await mark('projects')

    onEvent('sep:progress', (d) => {
      const p = d as SeparateProgress
      sepPercent.value = p.percent
      sepStage.value = p.stage
      sepDetail.value = p.detail
    })

    // 拖拽导入：Wails 会把系统拖入的路径回传给前端
    const rt = window.runtime as unknown as {
      OnFileDrop?: (cb: (x: number, y: number, paths: string[]) => void) => void
    }
    rt?.OnFileDrop?.((_x, _y, paths) => {
      if (paths && paths.length) void importPaths(paths)
    })

    tickLoop()
    if (info.value.fallback) {
      notify('warn', '程序所在目录不可写，数据目录已自动回落到用户目录。')
    }
    await mark('done')
  } catch (e) {
    bootError.value = String(e)
    window.__cmProbe?.('app:boot-failed/' + String(e).slice(0, 120))
    api.log('error', 'boot failed: ' + String(e)).catch(() => {})
  } finally {
    booting.value = false
  }
})

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  void engine.close()
})

function applyTheme() {
  document.documentElement.setAttribute('data-theme', theme.value)
  // canvas 绘制时读取的是 CSS 变量，主题切换后需要重绘
  window.setTimeout(() => {
    peaks.value = [...peaks.value]
  }, 30)
}

// 播放位置轮询
let raf = 0
function tickLoop() {
  const step = () => {
    if (playing.value) {
      position.value = engine.currentPosition()
      if (position.value >= (duration.value || 0) - 0.02) pause()
    }
    if (micActive.value) micLevel.value = engine.readMicLevel()
    raf = requestAnimationFrame(step)
  }
  raf = requestAnimationFrame(step)
}

// ---------------- 设备 ----------------
async function refreshDevices() {
  try {
    await engine.ensure()
    outputs.value = await AudioEngine.listOutputs()
    inputs.value = await AudioEngine.listInputs()
    channelCount.value = engine.outputChannelCount()
    if (!inputId.value && inputs.value.length) inputId.value = inputs.value[0].deviceId
    applyMonoPolicy()
    checkMonoNotice()
  } catch (e) {
    logDebug('枚举设备失败：' + String(e))
  }
}

const monoNotified = ref(false)
function monoPolicyText(): string {
  const p = cfg.value?.monoPolicy
  return p === 'instrumental' ? '仅播放伴奏' : p === 'iem' ? '仅播放耳返' : '耳返与伴奏下混'
}

function checkMonoNotice() {
  if (isMono.value && !monoNotified.value) {
    monoNotified.value = true
    notify(
      'warn',
      `检测到输出设备只有 1 个声道。耳返内容与伴奏无法分送左右耳，已按「${monoPolicyText()}」自动降级，避免耳返信号串进观众听到的声音里。`,
    )
  }
  if (!isMono.value) monoNotified.value = false
}

async function onSelectOutput(id: string) {
  outputId.value = id
  channelCount.value = await engine.setOutputDevice(id)
  await patchConfig({ outputDeviceId: id })
  checkMonoNotice()
}

let lastRouteNote = ''
function applyMonoPolicy() {
  // 只有设备真的是单声道才降级。立体声设备下如果照样套用降级策略，
  // 「仅播放伴奏」会把耳返母线增益直接清零 → 左耳彻底无声（真实踩过的坑）。
  const mono = engine.isMonoOutput()
  if (mono) {
    const policy = cfg.value?.monoPolicy ?? 'instrumental'
    engine.applyMonoFallback(policy)
    noteRoute(`单声道输出（${channelCount.value} 声道）→ 已按「${monoPolicyText()}」降级`)
    return
  }
  engine.restoreStereoRouting()
  applyGains()
  noteRoute(`立体声输出（${channelCount.value} 声道）→ 左耳返母线开启，右声道伴奏`)
}

/** 路由变化只记一次，避免设备刷新时刷屏 */
function noteRoute(msg: string) {
  if (msg === lastRouteNote) return
  lastRouteNote = msg
  logDebug('左声道路由：' + msg)
  try {
    void api.log('info', '左声道路由：' + msg).catch(() => {})
  } catch {
    /* 绑定尚未注入时忽略 */
  }
}

// ---------------- 配置 ----------------
async function patchConfig(v: Partial<Config>) {
  if (!cfg.value) return
  cfg.value = { ...cfg.value, ...v } as Config
  const gainKeys = ['masterGain', 'instGain', 'micGain', 'clickGain', 'cueGain', 'vocalMonitorGain']
  if (gainKeys.some((k) => k in v)) applyGains()
  if ('monoPolicy' in v) applyMonoPolicy()
  try {
    await api.setConfig(cfg.value)
  } catch (e) {
    notify('bad', '保存设置失败：' + String(e))
  }
}

async function saveConfigNow() {
  if (!cfg.value) return
  try {
    await api.setConfig(cfg.value)
  } catch (e) {
    notify('bad', '保存设置失败：' + String(e))
  }
}

function applyGains() {
  const c = cfg.value
  if (!c) return
  engine.setGain('master', c.masterGain)
  engine.setGain('inst', c.instGain)
  engine.setGain('mic', c.micGain)
  engine.setGain('click', c.enableClick ? c.clickGain : 0)
  engine.setGain('cue', c.enableCue ? c.cueGain : 0)
  engine.setGain('vocal', c.enableVocal ? c.vocalMonitorGain : 0)
}

// 耳返内容开关变化时同步增益（关闭 = 静音，而不是卸载素材）
watch(
  () => [cfg.value?.enableClick, cfg.value?.enableCue, cfg.value?.enableVocal],
  () => applyGains(),
)

// 节拍参数（BPM/拍号/细分/首拍重音）一变，旧音轨就作废了。
// 这里做 350ms 去抖自动重建，避免用户以为「改了没反应」。
let clickTimer: number | undefined
watch(
  () => [cfg.value?.bpm, cfg.value?.beatsPerBar, cfg.value?.subdivision, cfg.value?.accentFirst],
  () => {
    if (!cfg.value?.enableClick) return
    clickReady.value = false
    if (clickTimer) clearTimeout(clickTimer)
    clickTimer = window.setTimeout(() => {
      void rebuildClick(true)
    }, 350)
  },
)

// ---------------- 导入 ----------------
async function pickImport() {
  importing.value = true
  try {
    const list = await api.pickAndImport()
    if (!list || list.length === 0) return
    await handleImportResults(list)
  } catch (e) {
    notify('bad', '导入失败：' + String(e))
  } finally {
    importing.value = false
  }
}

async function importPaths(paths: string[]) {
  importing.value = true
  try {
    const list = await api.importPaths(paths)
    await handleImportResults(list)
  } catch (e) {
    notify('bad', '导入失败：' + String(e))
  } finally {
    importing.value = false
  }
}

async function handleImportResults(list: ImportResult[]) {
  for (const f of list.filter((r) => !r.ok)) notify('warn', `${f.filename}：${f.error}`)
  const okList = list.filter((r) => r.ok && r.item)
  if (okList.length === 0) return
  if (okList.length > 1) {
    notify('info', `已导入 ${okList.length} 个文件，当前处理：${okList[0].item!.name}`)
  }
  await loadSource(okList[0].item!)
}

async function loadSource(item: Imported) {
  current.value = item
  separated.value = false
  sepVersion.value = 0
  instRel.value = ''
  vocalRel.value = ''
  clickReady.value = false
  clickRel.value = ''
  cues.value = []
  projectName.value = item.name || '未命名工程'
  engine.clearBuffers()

  try {
    const buf = await engine.loadBuffer(item.playbackRel, 'src')
    if (!buf) throw new Error('音频解码失败')
    sourceDuration.value = buf.duration
    duration.value = buf.duration
    engine.duration = buf.duration
    await api.setSourceInfo(item.id, buf.duration, buf.sampleRate, buf.numberOfChannels)
    // 未分离前右声道先播原曲，保证「导入即可试听」
    engine.clearBuffersExcept('src')
    engine.setBufferAlias('inst', buf)
    peaks.value = computePeaks(buf, 900)
    position.value = 0
    engine.position = 0
    notify('ok', `已载入《${item.name}》（${fmtTime(buf.duration)} · ${buf.sampleRate}Hz · ${buf.numberOfChannels}声道）`)
    await rebuildClick(true)
  } catch (e) {
    notify('bad', '载入音频失败：' + String(e))
  }
}

// ---------------- 人声剥离 ----------------
async function runSeparate() {
  if (!current.value || !cfg.value) return
  if (current.value.needFFmpeg) {
    notify('warn', '当前格式需要 ffmpeg 才能处理，请先到设置里配置 ffmpeg 路径。')
    return
  }
  sepRunning.value = true
  sepPercent.value = 1
  sepStage.value = '准备'
  sepDetail.value = ''
  sepNotes.value = []
  const wasPlaying = playing.value
  pause()

  try {
    const res = await api.separate(cfg.value.engine, cfg.value.sepStrength, true)
    if (!res.ok) {
      notify('bad', '分离失败：' + res.error)
      return
    }
    instRel.value = res.instrumentalRel
    vocalRel.value = res.vocalRel
    separated.value = true
    sepVersion.value = res.sepVersion || engineVersion.value
    sepNotes.value = res.notes || []

    const instBuf = await engine.loadBuffer(res.instrumentalRel, 'inst')
    if (res.vocalRel) await engine.loadBuffer(res.vocalRel, 'vocal')
    duration.value = engine.recomputeDuration()
    if (instBuf) peaks.value = computePeaks(instBuf, 900)

    await rebuildClick(true)
    applyGains()
    notify(
      'ok',
      `人声剥离完成（${res.engine} · ${(res.elapsedMs / 1000).toFixed(1)}秒）。右声道已切换为纯伴奏。`,
    )
    for (const n of res.notes || []) notify('info', n)
    if (wasPlaying) await play()
  } catch (e) {
    notify('bad', '分离失败：' + String(e))
  } finally {
    sepRunning.value = false
    sepPercent.value = 0
  }
}

function cancelSeparate() {
  void api.cancelJob()
  notify('info', '已请求取消，外部引擎可能需要几秒才会响应。')
}

// ---------------- 节拍器 ----------------
async function rebuildClick(silent = false) {
  const c = cfg.value
  if (!c) return
  const dur = duration.value || sourceDuration.value
  if (dur <= 0) {
    if (!silent) notify('warn', '请先导入音乐，节拍器需要跟随歌曲长度生成。')
    return
  }
  try {
    const r = await api.buildMetronome(
      {
        bpm: c.bpm,
        beatsPerBar: c.beatsPerBar,
        subdivision: c.subdivision,
        accentFirst: c.accentFirst,
        duration: dur,
        sampleRate: c.sampleRate,
        offsetSec: 0,
        gain: 1,
      },
      dur,
      current.value?.id || 'click',
    )
    if (r.error) {
      notify('warn', '节拍器生成失败：' + r.error)
      void api.log('error', '节拍器生成失败：' + r.error)
      return
    }
    clickRel.value = r.rel
    clickReady.value = true
    await engine.loadBuffer(r.rel, 'click')
    if (!silent) notify('ok', `节拍音轨已生成：${r.bpm} BPM · ${r.beatsPerBar}/4 · 共 ${r.clickCount} 下`)
  } catch (e) {
    void api.log('error', '节拍器生成异常：' + String(e))
    if (!silent) notify('warn', '节拍器生成失败：' + String(e))
  }
}

// ---------------- 编导提示 ----------------
async function addCue(text: string, kind: 'voice' | 'beep' | 'text') {
  const c = cfg.value
  if (!c) return
  const id = newId()
  const cue: Cue = {
    id,
    timeSec: position.value,
    text,
    kind,
    voice: c.voiceName,
    rate: c.voiceRate,
    gain: 1,
    enabled: true,
    audioRel: '',
  }
  if (kind === 'voice' && text) {
    try {
      const r = await api.synthCue(text, c.voiceName, c.voiceRate)
      if (r.error) {
        notify('warn', '语音合成失败，已保存为仅提词：' + r.error)
      } else {
        cue.audioRel = r.rel
        await engine.loadBuffer(r.rel, 'cue:' + id)
      }
    } catch (e) {
      notify('warn', '语音合成失败：' + String(e))
    }
  }
  cues.value = [...cues.value, cue].sort((a, b) => a.timeSec - b.timeSec)
  notify('ok', `已在 ${fmtTime(cue.timeSec)} 插入提示：${text || '提示音'}`)
}

function removeCue(id: string) {
  cues.value = cues.value.filter((x) => x.id !== id)
  engine.dropBuffer('cue:' + id)
}

function toggleCue(id: string) {
  cues.value = cues.value.map((x) => (x.id === id ? { ...x, enabled: !x.enabled } : x))
}

async function synthCueAgain(id: string) {
  const cue = cues.value.find((x) => x.id === id)
  const c = cfg.value
  if (!cue || !c) return
  try {
    const r = await api.synthCue(cue.text, c.voiceName, c.voiceRate)
    if (r.error) {
      notify('warn', r.error)
      return
    }
    engine.dropBuffer('cue:' + id)
    await engine.loadBuffer(r.rel, 'cue:' + id)
    cues.value = cues.value.map((x) => (x.id === id ? { ...x, audioRel: r.rel } : x))
    notify('ok', '已重新合成：' + cue.text)
  } catch (e) {
    notify('bad', String(e))
  }
}

async function previewCue(text: string) {
  const c = cfg.value
  if (!c || !text) return
  try {
    const r = await api.previewCue(text, c.voiceName, c.voiceRate)
    if (r.error) {
      notify('warn', r.error)
      return
    }
    engine.audition(r.rel, 'cue')
  } catch (e) {
    notify('bad', String(e))
  }
}

// ---------------- 播放 ----------------
async function play() {
  const c = cfg.value
  if (!c) return
  await engine.ensure()
  applyGains()
  if (c.enableMic && !micActive.value) await enableMicHere()
  await engine.play(cues.value.filter((x) => x.enabled).map((x) => ({ id: x.id, timeSec: x.timeSec })))
  playing.value = true
}

function pause() {
  engine.pause()
  position.value = engine.position
  playing.value = false
}

async function stop() {
  engine.pause()
  engine.seekTo(0)
  position.value = 0
  playing.value = false
}

async function seekTo(sec: number) {
  const wasPlaying = playing.value
  engine.pause()
  engine.seekTo(sec)
  position.value = engine.position
  playing.value = false
  if (wasPlaying) await play()
}

// ---------------- 麦克风 ----------------
async function enableMicHere() {
  const c = cfg.value
  if (!c) return
  const ok = await engine.enableMic(inputId.value || undefined, c.micDirectOnly)
  micActive.value = ok
  micError.value = engine.micError
  if (ok) {
    engine.attachMicMeter()
    await refreshDevices()
  } else {
    notify('bad', micError.value || '麦克风启动失败')
    if (c.enableMic) await patchConfig({ enableMic: false })
  }
}

async function toggleMic() {
  if (micActive.value) {
    engine.disableMic()
    micActive.value = false
    micLevel.value = 0
    notify('info', '已停用麦克风返听')
    return
  }
  await enableMicHere()
  if (micActive.value) notify('ok', '麦克风已接入左声道耳返母线，对着话筒说话可确认电平。')
}

function micSelfTest() {
  if (!micActive.value) {
    notify('warn', '麦克风尚未启用，请先点「启用麦克风」。')
    return
  }
  micLevel.value = engine.readMicLevel()
  if (micLevel.value > 0.02) {
    notify('ok', `输入电平正常（${(micLevel.value * 100).toFixed(0)}%）`)
  } else {
    notify('warn', '暂时没有检测到输入信号。请对着话筒出声后重试；若始终为 0，请检查系统麦克风隐私设置。')
  }
}

// ---------------- 导出 ----------------
async function doExport() {
  const c = cfg.value
  if (!c || !current.value) {
    notify('warn', '请先导入音乐。')
    return
  }
  const dur = duration.value || sourceDuration.value
  if (dur <= 0) {
    notify('warn', '缺少时长信息，请等待音频加载完成。')
    return
  }
  exporting.value = true
  try {
    // 左声道（耳返母线）如果开着节拍器却还没有音轨，直接导出会得到一条
    // 完全静音的左声道。这里先自动补建，避免「导出来左耳没声」的困惑。
    if (c.enableClick && !clickReady.value) {
      await rebuildClick(true)
      if (!clickReady.value) {
        notify('warn', '节拍音轨还没准备好，本次导出不含节拍器。请检查日志后再试。')
      }
    }
    const res = await api.exportMix({
      fileName: projectName.value,
      format: 'wav',
      durationSec: dur,
      includeInst: true,
      includeVocal: c.enableVocal,
      includeClick: c.enableClick && clickReady.value,
      includeCue: c.enableCue,
      instGain: c.instGain,
      vocalGain: c.vocalMonitorGain,
      clickGain: c.clickGain,
      cueGain: c.cueGain,
      metronome: {
        bpm: c.bpm,
        beatsPerBar: c.beatsPerBar,
        subdivision: c.subdivision,
        accentFirst: c.accentFirst,
        duration: dur,
        sampleRate: c.sampleRate,
        offsetSec: 0,
        gain: 1,
      },
      cues: cues.value,
      instrumentalRel: instRel.value || current.value.playbackRel,
      vocalRel: vocalRel.value,
      openAfter: false,
    })
    lastExport.value = res
    if (!res.ok) notify('bad', '导出失败：' + res.error)
    else notify('ok', res.message || '导出完成')
  } catch (e) {
    notify('bad', '导出失败：' + String(e))
  } finally {
    exporting.value = false
  }
}

// ---------------- 工程 ----------------
async function loadProjectList() {
  try {
    projects.value = await api.listProjects()
  } catch (e) {
    logDebug('读取工程列表失败：' + String(e))
  }
}

function buildProject(): Project {
  const c = cfg.value
  const now = new Date().toISOString()
  return {
    id: current.value?.id || newId(),
    name: projectName.value,
    createdAt: now,
    updatedAt: now,
    sourcePath: current.value?.sourcePath || '',
    sourceName: current.value?.name || '',
    wasNCM: current.value?.wasNCM || false,
    innerFormat: current.value?.innerFormat || '',
    sampleRate: c?.sampleRate || 44100,
    durationSec: duration.value,
    instrumentalRel: instRel.value,
    vocalRel: vocalRel.value,
    playbackRel: current.value?.playbackRel || '',
    engine: c?.engine || '',
    separationAt: separated.value ? now : '',
    sepVersion: sepVersion.value,
    notes: sepNotes.value,
    metronome: {
      bpm: c?.bpm || 100,
      beatsPerBar: c?.beatsPerBar || 4,
      subdivision: c?.subdivision || 1,
      accentFirst: c?.accentFirst ?? true,
      duration: duration.value,
      sampleRate: c?.sampleRate || 44100,
      offsetSec: 0,
      gain: 1,
    },
    cues: cues.value,
  }
}

async function saveProject() {
  try {
    const p = await api.saveProject(buildProject())
    notify('ok', '工程已保存：' + p)
    await loadProjectList()
  } catch (e) {
    notify('bad', '保存工程失败：' + String(e))
  }
}

async function openProject(file: string) {
  try {
    const p = await api.loadProject(file)
    projectName.value = p.name
    cues.value = p.cues || []
    // 切换工程必须清空旧缓冲：否则 'inst' 等键上还挂着上一首歌的素材，
    // 新工程未分离时右声道会播到旧歌的伴奏。
    engine.clearBuffers()
    for (const cue of cues.value) {
      if (cue.audioRel) {
        try {
          await engine.loadBuffer(cue.audioRel, 'cue:' + cue.id)
        } catch {
          /* 素材可能已被清理，忽略 */
        }
      }
    }
    if (p.playbackRel) {
      const buf = await engine.loadBuffer(p.playbackRel, 'src')
      if (buf) {
        duration.value = buf.duration
        sourceDuration.value = buf.duration
        engine.duration = buf.duration
        engine.setBufferAlias('inst', buf, p.playbackRel)
        peaks.value = computePeaks(buf, 900)
      }
    }
    if (p.instrumentalRel) {
      instRel.value = p.instrumentalRel
      vocalRel.value = p.vocalRel
      separated.value = true
      sepVersion.value = p.sepVersion || 0
      const b = await engine.loadBuffer(p.instrumentalRel, 'inst')
      if (b) peaks.value = computePeaks(b, 900)
      if (p.vocalRel) {
        try {
          await engine.loadBuffer(p.vocalRel, 'vocal')
        } catch {
          /* 忽略 */
        }
      }
      // 工程里的伴奏是磁盘上的成品文件：旧引擎产出的必须以显式提示暴露，
      // 否则用户「打开工程直接播放」听到旧结果，会以为新版本没修好。
      if (sepStale.value) {
        notify('warn', '该工程的伴奏是旧版分离引擎生成的，请点击「重新剥离」生成新结果。')
        void api.log('warn', `工程 ${p.name} 的伴奏为旧引擎产物（v${sepVersion.value} → 当前 v${engineVersion.value}）`)
      }
    }
    if (p.metronome && p.metronome.bpm) {
      await patchConfig({
        bpm: p.metronome.bpm,
        beatsPerBar: p.metronome.beatsPerBar,
        subdivision: p.metronome.subdivision,
        accentFirst: p.metronome.accentFirst,
      })
      await rebuildClick(true)
    }
    notify('ok', `已载入工程《${p.name}》，共 ${cues.value.length} 条提示`)
  } catch (e) {
    notify('bad', '载入工程失败：' + String(e))
  }
}

async function deleteProject(id: string) {
  try {
    await api.deleteProject(id)
    await loadProjectList()
  } catch (e) {
    notify('bad', String(e))
  }
}

// ---------------- ncm 批量转码 ----------------
async function convertNCM() {
  try {
    const list = (await api.pickAndConvertNCM(convertFormat.value, true)) || []
    if (list.length === 0) return
    convertResults.value = list
    const ok = list.filter((r) => r.ok).length
    notify(ok ? 'ok' : 'warn', `转码完成：成功 ${ok} / ${list.length}`)
    for (const r of list.filter((x) => !x.ok)) notify('warn', `${r.name}：${r.message}`)
  } catch (e) {
    notify('bad', '转码失败：' + String(e))
  }
}

// ---------------- 工具 ----------------
function newId(): string {
  const a = new Uint8Array(5)
  crypto.getRandomValues(a)
  return Array.from(a, (b) => b.toString(16).padStart(2, '0')).join('')
}

/** 从解码后的 AudioBuffer 计算峰值包络（比回后端读文件更通用，MP3 也能画波形）。 */
function computePeaks(buf: AudioBuffer, buckets: number): number[] {
  const ch = buf.getChannelData(0)
  const n = ch.length
  const out = new Array<number>(buckets).fill(0)
  if (n === 0) return out
  const step = n / buckets
  for (let i = 0; i < buckets; i++) {
    const s = Math.floor(i * step)
    const e = Math.min(n, Math.floor((i + 1) * step) + 1)
    let peak = 0
    for (let j = s; j < e; j++) {
      const v = Math.abs(ch[j])
      if (v > peak) peak = v
    }
    out[i] = peak
  }
  const max = Math.max(...out, 0.0001)
  return out.map((v) => v / max)
}

function onDrop(e: DragEvent) {
  dragOver.value = false
  e.preventDefault()
}

async function doDetectFFmpeg() {
  try {
    const p = await api.detectFFmpeg()
    await patchConfig({ ffmpegPath: p })
    caps.value = await api.capabilities()
    notify('ok', '已找到 ffmpeg：' + p)
  } catch (e) {
    notify('warn', String(e))
  }
}

async function doPickFile(field: 'ffmpegPath' | 'pythonPath') {
  try {
    const p = await api.pickExistingFile(field === 'ffmpegPath' ? '选择 ffmpeg.exe' : '选择 python.exe')
    if (!p) return
    await patchConfig({ [field]: p } as Partial<Config>)
    caps.value = await api.capabilities()
  } catch (e) {
    notify('bad', String(e))
  }
}

async function doRefreshCaps() {
  caps.value = await api.capabilities()
  notify('info', '能力检测已刷新')
}

function stageHint(): string {
  if (!current.value) return '第一步：导入一首音乐'
  if (!separated.value) return '第二步：点击「开始人声剥离」，右声道会切换成纯伴奏'
  if (!clickReady.value) return '第三步：生成节拍音轨'
  if (cues.value.length === 0) return '第四步：编排编导提示（可跳过）'
  return '准备就绪，可以播放或导出'
}
</script>

<template>
  <div
    class="app"
    :class="{ 'drop-active': dragOver }"
    @dragover.prevent="dragOver = true"
    @dragleave="dragOver = false"
    @drop="onDrop"
  >
    <!-- 顶栏 -->
    <div class="topbar">
      <div class="brand"><span class="dot" /> CueMix 耳返工作台</div>
      <span class="badge">v{{ info?.version || '—' }}</span>
      <span class="badge" :class="isMono ? 'warn' : 'ok'">
        {{ isMono ? '单声道输出' : channelCount + ' 声道' }}
      </span>
      <input type="text" v-model="projectName" style="width: 190px" placeholder="工程名称" title="工程名称，导出文件名也用它" />
      <span class="spacer" style="flex: 1" />
      <span class="path" :title="info?.dataDir">{{ info?.dataDir }}</span>
      <button class="tiny ghost" @click="api.openDataFolder('output')">导出目录</button>
      <button
        class="tiny ghost"
        @click="
          theme = theme === 'dark' ? 'light' : 'dark';
          applyTheme()
        "
      >
        {{ theme === 'dark' ? '切换浅色' : '切换深色' }}
      </button>
      <button class="tiny ghost" @click="showSettings = true">设置</button>
    </div>

    <!-- 启动加载中：给首帧一个明确的可见状态，避免窗口短暂全黑 -->
    <div v-if="booting && !bootError" class="boot-splash">
      <div class="boot-spinner" />
      <div>正在启动 CueMix…</div>
      <div class="hint">首次启动会检测语音与外部工具，可能需要几秒</div>
    </div>

    <!-- 启动失败 -->
    <div v-if="bootError" style="padding: 40px">
      <div class="banner bad">
        <div><b>启动异常</b>{{ bootError }}</div>
      </div>
    </div>

    <!-- 主体 -->
    <div v-else class="body">
      <!-- 左栏：导入 / 分离 / 转码 / 工程 -->
      <div class="col side">
        <div class="card">
          <header><span class="idx">1</span> 音源</header>
          <div class="content tight">
            <button class="primary" :disabled="importing" @click="pickImport">
              {{ importing ? '导入中…' : '导入音乐（任意格式）' }}
            </button>
            <div class="hint">
              支持 MP3 / FLAC / WAV / M4A / AAC / OGG / OPUS 等；网易云 <b>.ncm</b> 会先解密再导入。
              也可以把文件直接拖进窗口。
            </div>

            <template v-if="current">
              <div class="toggle on" style="cursor: default">
                <div class="label">
                  <div class="t">{{ current.name }}</div>
                  <div class="d">
                    {{ current.wasNCM ? 'NCM 解密后 · ' : '' }}{{ (current.innerFormat || '').toUpperCase() }} ·
                    {{ fmtTime(sourceDuration) }} · {{ (current.sizeBytes / 1048576).toFixed(1) }} MB
                  </div>
                </div>
                <button class="tiny ghost" @click="api.openPath(current?.sourcePath || '')">定位</button>
              </div>
              <div v-if="current.message" class="hint">{{ current.message }}</div>
              <div v-if="current.needFFmpeg" class="banner warn">
                <div>该格式需要 ffmpeg。到「设置 → 外部工具」指定 ffmpeg.exe 后即可导入。</div>
              </div>
              <div v-if="current.coverRel" style="display: flex; gap: 8px; align-items: center">
                <img
                  :src="mediaURL(current.coverRel)"
                  alt="封面"
                  style="width: 44px; height: 44px; border-radius: 6px; object-fit: cover"
                />
                <span class="hint">已从 ncm 中提取内嵌封面</span>
              </div>
            </template>
          </div>
        </div>

        <div class="card">
          <header>
            <span class="idx">2</span> 人声剥离
            <span class="spacer" style="flex: 1" />
            <span class="badge" :class="sepStale ? 'bad' : separated ? 'ok' : ''">
              {{ sepStale ? '需重新剥离' : separated ? '已完成' : '未处理' }}
            </span>
          </header>
          <div class="content tight">
            <div class="field">
              <label style="width: 40px">引擎</label>
              <select
                style="flex: 1"
                :value="cfg?.engine"
                @change="patchConfig({ engine: ($event.target as HTMLSelectElement).value })"
              >
                <option v-for="b in caps?.backends || []" :key="b.id" :value="b.id" :disabled="!b.available">
                  {{ b.name }}{{ b.available ? '' : '（不可用）' }}
                </option>
              </select>
            </div>
            <div class="field">
              <label style="width: 40px">强度</label>
              <input
                type="range"
                min="0.5"
                max="1"
                step="0.01"
                :value="cfg?.sepStrength ?? 0.92"
                @input="patchConfig({ sepStrength: Number(($event.target as HTMLInputElement).value) })"
              />
              <span class="mono-val" style="width: 34px; text-align: right">
                {{ Math.round((cfg?.sepStrength ?? 0.92) * 100) }}
              </span>
            </div>

            <div v-if="sepRunning" style="display: flex; flex-direction: column; gap: 6px">
              <div class="progress"><i :style="{ width: sepPercent + '%' }" /></div>
              <div class="hint">{{ sepStage }} · {{ sepDetail }}</div>
              <button class="tiny danger" @click="cancelSeparate">取消</button>
            </div>
            <button v-else class="primary" :class="sepStale ? 'danger' : ''" :disabled="!current" @click="runSeparate">
              {{ sepStale ? '重新剥离（分离引擎已升级）' : separated ? '重新剥离' : '开始人声剥离' }}
            </button>

            <div class="kv">
              <dt>右声道</dt>
              <dd style="color: var(--right)">{{ rightLabel }}</dd>
              <dt>左声道</dt>
              <dd style="color: var(--left)">耳返母线</dd>
            </div>

            <div v-if="sepNotes.length" class="hint">
              <div v-for="(n, i) in sepNotes" :key="i">· {{ n }}</div>
            </div>
            <div class="hint">
              内置引擎用中置声道提取 + 谱域掩蔽实现，全离线、秒级完成。左右分轨录制或人声带大量混响的曲目，建议改用
              Demucs 等 AI 后端。
            </div>
          </div>
        </div>

        <div class="card">
          <header><span class="idx">N</span> 网易云 ncm 转码</header>
          <div class="content tight">
            <div class="field">
              <label style="width: 40px">格式</label>
              <select v-model="convertFormat" style="flex: 1">
                <option value="mp3">MP3（内层是 MP3 时无损直接导出）</option>
                <option value="flac">FLAC（无损原样导出）</option>
                <option value="wav">WAV（内置解码，无需外部程序）</option>
                <option value="orig">保持原始内层格式</option>
              </select>
            </div>
            <button @click="convertNCM">选择 ncm 文件并转码</button>
            <div class="hint">输出到源文件所在目录，并自动写入 ID3 标签与内嵌封面。</div>
            <div v-if="convertResults.length" style="max-height: 190px; overflow-y: auto">
              <table class="list">
                <thead>
                  <tr>
                    <th>文件</th>
                    <th style="width: 54px">结果</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(r, i) in convertResults" :key="i">
                    <td>
                      <div style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 210px">
                        {{ r.name }}
                      </div>
                      <div class="hint" style="font-size: 10.5px">{{ r.message }}</div>
                    </td>
                    <td><span class="badge" :class="r.ok ? 'ok' : 'bad'">{{ r.ok ? '成功' : '失败' }}</span></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="card">
          <header><span class="idx">P</span> 工程</header>
          <div class="content tight">
            <div style="display: flex; gap: 7px">
              <button style="flex: 1" @click="saveProject">保存工程</button>
              <button @click="loadProjectList">刷新</button>
            </div>
            <div v-if="projects.length === 0" class="empty">暂无工程文件</div>
            <div v-else style="display: flex; flex-direction: column; gap: 5px; max-height: 180px; overflow-y: auto">
              <div v-for="p in projects" :key="p.id" class="cue-row" style="grid-template-columns: 1fr auto auto">
                <span class="txt" :title="p.sourceName">{{ p.name }}</span>
                <span class="badge">{{ p.cueCount }} 条</span>
                <span style="display: flex; gap: 4px">
                  <button class="tiny" @click="openProject(p.file)">打开</button>
                  <button class="tiny danger" @click="deleteProject(p.id)">删</button>
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 中栏：时间线 / 走带 / 提示 / 导出 -->
      <div class="col mid">
        <div v-if="!current" class="empty" style="margin: 24px">
          还没有载入音乐。点击左侧「导入音乐」，或把文件拖进窗口开始。
        </div>

        <template v-else>
          <div class="banner info">
            <div><b>{{ stageHint() }}</b>{{ projectName }} · {{ fmtTime(duration) }}</div>
          </div>

          <Timeline
            :duration="duration || sourceDuration"
            :position="position"
            :peaks="peaks"
            :cues="cues"
            :bpm="cfg?.bpm || 100"
            :beats-per-bar="cfg?.beatsPerBar || 4"
            :click-enabled="!!cfg?.enableClick"
            :click-ready="clickReady"
            @seek="seekTo"
            @add-cue="addCue($event, 'voice')"
          />

          <TransportBar
            :playing="playing"
            :position="position"
            :duration="duration || sourceDuration"
            :levels-l="levelsL"
            :levels-r="levelsR"
            :master-gain="cfg?.masterGain ?? 0.85"
            :loading="importing"
            @play="play"
            @pause="pause"
            @stop="stop"
            @seek="seekTo"
            @update:master-gain="patchConfig({ masterGain: $event })"
          />

          <CuePanel
            :cues="cues"
            :duration="duration || sourceDuration"
            :position="position"
            :voices="caps?.voices || []"
            :tts-ok="!!caps?.ttsOk"
            :voice-name="cfg?.voiceName || ''"
            :voice-rate="cfg?.voiceRate || 0"
            :enabled="!!cfg?.enableCue"
            :synth-busy="false"
            @add="addCue"
            @remove="removeCue"
            @toggle="toggleCue"
            @preview="previewCue"
            @synth="synthCueAgain"
            @seek="seekTo"
            @patch="patchConfig"
          />

          <div class="card">
            <header>
              <span class="idx">⤓</span> 导出
              <span class="spacer" style="flex: 1" />
              <span class="badge">{{ exporting ? '导出中…' : '就绪' }}</span>
            </header>
            <div class="content tight">
              <div class="hint">
                导出 2 声道 WAV：<b>左 = 耳返母线</b>（人声参考 + 节拍器 + 编导提示），<b>右 = 伴奏</b>。
                现场麦克风是实时信号无法离线导出，这里用分离出的人声轨作为替代，正好适合排练复盘。
              </div>
              <div style="display: flex; gap: 7px">
                <button class="primary" style="flex: 1" :disabled="exporting" @click="doExport">
                  {{ exporting ? '正在渲染…' : '导出双声道耳返文件' }}
                </button>
                <button :disabled="!lastExport?.ok" @click="api.openPath(lastExport!.path)">打开文件</button>
              </div>
              <div v-if="lastExport?.ok" class="banner ok" style="font-size: 11.5px">
                <div>
                  {{ lastExport.message }}
                  <div style="font-family: var(--mono); font-size: 10.5px; margin-top: 3px">
                    {{ lastExport.path }}
                  </div>
                </div>
              </div>
              <div v-else-if="lastExport?.error" class="banner bad" style="font-size: 11.5px">
                {{ lastExport.error }}
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- 右栏：耳返母线 / 设备 -->
      <div class="col side">
        <MonitorPanel
          v-if="cfg"
          :cfg="cfg"
          :mic-active="micActive"
          :mic-error="micError"
          :mic-level="micLevel"
          :click-ready="clickReady"
          :click-rel="clickRel"
          :cue-count="cues.filter((c) => c.enabled).length"
          :vocal-ready="separated"
          :input-count="inputs.length"
          @patch="patchConfig"
          @mic-toggle="toggleMic"
          @rebuild-click="rebuildClick(false)"
          @refresh-mic-level="micSelfTest"
        />

        <div v-if="cfg" class="card">
          <header><span class="idx">◧</span> 输出设备与声道检测</header>
          <div class="content tight">
            <div class="field">
              <label style="width: 46px">输出</label>
              <select
                style="flex: 1"
                :value="outputId"
                @change="onSelectOutput(($event.target as HTMLSelectElement).value)"
              >
                <option value="default">系统默认</option>
                <option v-for="(d, i) in outputs" :key="d.deviceId" :value="d.deviceId">
                  {{ d.label || '输出设备 #' + (i + 1) }}
                </option>
              </select>
            </div>
            <div class="field">
              <label style="width: 46px">输入</label>
              <select style="flex: 1" v-model="inputId">
                <option v-for="(d, i) in inputs" :key="d.deviceId" :value="d.deviceId">
                  {{ d.label || '输入设备 #' + (i + 1) }}
                </option>
              </select>
            </div>
            <div class="field">
              <span class="badge" :class="isMono ? 'warn' : 'ok'">检测到 {{ channelCount }} 个输出声道</span>
              <button class="tiny" @click="refreshDevices">重新检测</button>
            </div>
            <div v-if="isMono" class="banner warn" style="font-size: 11.5px">
              <div>
                <b>单声道输出设备</b>
                无法把耳返与伴奏分送左右耳，已自动降级为「{{ monoPolicyText() }}」。可在设置里改策略，或换成支持立体声的输出设备。
              </div>
            </div>
            <div class="hint">
              声道数由浏览器内核实测当前输出设备得出。若显示不正确，请先在 Windows 声音设置里把设备配置成立体声。
            </div>
          </div>
        </div>

        <div class="card">
          <header><span class="idx">i</span> 运行日志</header>
          <div class="content tight">
            <div
              class="hint"
              style="max-height: 150px; overflow-y: auto; font-family: var(--mono); font-size: 10.5px"
            >
              <div v-for="(l, i) in logLines" :key="i">{{ l }}</div>
              <div v-if="logLines.length === 0">（暂无）</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 状态栏 -->
    <DeviceBar
      v-if="!bootError"
      :outputs="outputs"
      :selected-id="outputId"
      :channel-count="channelCount"
      :mono-policy="cfg?.monoPolicy || 'instrumental'"
      :sample-rate="cfg?.sampleRate || 44100"
      :inst-on="separated"
      :click-bpm="cfg?.bpm || 100"
      :cue-count="cues.filter((c) => c.enabled).length"
      @select="onSelectOutput"
      @update:mono-policy="patchConfig({ monoPolicy: $event })"
      @refresh="refreshDevices"
      @open-settings="showSettings = true"
    />

    <!-- 提示条 -->
    <transition name="fade">
      <div v-if="toast" class="toast" :class="toast.kind">{{ toast.text }}</div>
    </transition>

    <SettingsModal
      v-if="showSettings && cfg"
      :cfg="cfg"
      :caps="caps"
      :info="info"
      :separation-running="sepRunning"
      @close="showSettings = false"
      @patch="patchConfig"
      @persist="saveConfigNow"
      @detect-ffmpeg="doDetectFFmpeg"
      @pick-file="doPickFile"
      @refresh-caps="doRefreshCaps"
      @open-data="(sub: string) => api.openDataFolder(sub)"
    />
  </div>
</template>

<style scoped>
.boot-splash {
  position: absolute;
  inset: 46px 0 0 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: var(--text-dim);
  font-size: 13px;
  z-index: 40;
  background: var(--bg);
}
.boot-spinner {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 3px solid var(--line);
  border-top-color: var(--accent);
  animation: cm-spin 0.9s linear infinite;
}
@keyframes cm-spin {
  to {
    transform: rotate(360deg);
  }
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 54px;
  transform: translateX(-50%);
  max-width: 70vw;
  padding: 9px 16px;
  border-radius: 8px;
  font-size: 12.5px;
  border: 1px solid;
  background: var(--bg-2);
  box-shadow: 0 8px 26px rgba(0, 0, 0, 0.4);
  z-index: 80;
}
.toast.ok {
  border-color: rgba(53, 208, 165, 0.5);
  color: var(--ok);
}
.toast.warn {
  border-color: rgba(255, 193, 77, 0.5);
  color: var(--warn);
}
.toast.bad {
  border-color: rgba(255, 92, 108, 0.5);
  color: var(--danger);
}
.toast.info {
  border-color: rgba(79, 140, 255, 0.5);
  color: var(--text-dim);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>

// 音频引擎：整个工具的耳返核心。
//
// 信号路由（与需求严格对应）：
//
//   伴奏(立体声) ──► instGain ──► 折成单声道 ──► merger[1] ──► 右耳
//   人声参考     ─┐
//   节拍器       ─┼─► iemSum(单声道) ──► iemGain ──► merger[0] ──► 左耳
//   编导提示     ─┤
//   麦克风实时   ─┘
//   merger ──► master ──► analyser ──► destination(可选指定输出设备)
//
// 每只耳朵拿到的本来就是单声道信号（人耳就是单声道），
// 所以这里刻意做单声道折叠，而不是保留立体声宽度。

export type BusName = 'mic' | 'click' | 'cue' | 'vocal' | 'inst' | 'master'

export interface EngineLevels {
  left: number
  right: number
  master: number
}

export class AudioEngine {
  ctx: AudioContext | null = null

  private merger: ChannelMergerNode | null = null
  private master: GainNode | null = null
  private analyserL: AnalyserNode | null = null
  private analyserR: AnalyserNode | null = null
  private instBus: GainNode | null = null // 立体声入，折单声道入右耳
  private iemSum: GainNode | null = null // 耳返母线求和（单声道）
  private iemGain: GainNode | null = null

  private gains: Record<Exclude<BusName, 'inst' | 'master'>, GainNode | null> = {
    mic: null,
    click: null,
    cue: null,
    vocal: null,
  }

  private micStream: MediaStream | null = null
  private micSource: MediaStreamAudioSourceNode | null = null
  private micHighpass: BiquadFilterNode | null = null
  private micComp: DynamicsCompressorNode | null = null

  private buffers = new Map<string, AudioBuffer>()
  /**
   * 记录每个播放 key 当前对应的素材路径（rel）。
   * 必须与 buffers 同步维护：loadBuffer 命中缓存的前提是「key 相同且 rel 相同」。
   * 曾经只查 key 不校验 rel，导致「原曲先挂到 inst 键上占位 → 分离完成后
   * loadBuffer(instrumentalRel, 'inst') 直接命中原曲缓存」，右声道
   * 从头到尾都在播带人声的原曲，分离结果根本没被加载过。
   */
  private bufferSrcs = new Map<string, string>()
  private sources: AudioBufferSourceNode[] = []
  private beepOsc: OscillatorNode | null = null
  private beepGain: GainNode | null = null

  private startCtxTime = 0
  private startOffset = 0
  playing = false

  duration = 0
  private meterTimer: number | null = null
  private meterBuf: Float32Array | null = null

  private lastSinkId = 'default'

  /** 单声道折叠比。stereo→mono 默认取 0.5，这里补回 -3dB 的一半，避免右耳明显偏小。 */
  private readonly FOLD_COMPENSATION = 1.4

  // ---------------------------------------------------------------
  // 生命周期
  // ---------------------------------------------------------------

  async ensure(): Promise<AudioContext> {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') await this.ctx.resume()
      return this.ctx
    }
    const ctx = new AudioContext({ latencyHint: 'interactive', sampleRate: undefined })
    this.ctx = ctx
    this.buildGraph(ctx)
    if (ctx.state === 'suspended') await ctx.resume()
    return ctx
  }

  private buildGraph(ctx: AudioContext) {
    // 左耳：单声道汇总母线
    this.iemSum = ctx.createGain()
    this.iemSum.channelCount = 1
    this.iemSum.channelCountMode = 'explicit'
    this.iemSum.channelInterpretation = 'speakers'

    this.iemGain = ctx.createGain()
    this.iemGain.channelCount = 1
    this.iemGain.channelCountMode = 'explicit'
    this.iemGain.channelInterpretation = 'speakers'
    this.iemGain.gain.value = 1

    // 右耳：伴奏
    this.instBus = ctx.createGain()
    this.instBus.channelCount = 1
    this.instBus.channelCountMode = 'explicit'
    this.instBus.channelInterpretation = 'speakers'
    this.instBus.gain.value = this.FOLD_COMPENSATION

    this.merger = ctx.createChannelMerger(2)
    this.master = ctx.createGain()
    this.master.gain.value = 0.85

    this.analyserL = ctx.createAnalyser()
    this.analyserR = ctx.createAnalyser()
    this.analyserL.fftSize = 1024
    this.analyserR.fftSize = 1024
    this.meterBuf = new Float32Array(1024)

    this.iemSum.connect(this.iemGain)
    this.iemGain.connect(this.merger, 0, 0) // 左声道（耳返）
    this.instBus.connect(this.merger, 0, 1) // 右声道（伴奏）
    this.merger.connect(this.master)

    // 电平表：分流到两个分析器，不参与实际输出
    this.master.connect(this.analyserL)
    this.master.connect(this.analyserR)
    this.master.connect(ctx.destination)

    // 各路耳返内容的独立增益
    this.gains.mic = this.makeBusGain(ctx, 0.8)
    this.gains.click = this.makeBusGain(ctx, 0.45)
    this.gains.cue = this.makeBusGain(ctx, 0.9)
    this.gains.vocal = this.makeBusGain(ctx, 0.6)
  }

  private makeBusGain(ctx: AudioContext, v: number): GainNode {
    const g = ctx.createGain()
    g.gain.value = v
    g.channelCount = 1
    g.channelCountMode = 'explicit'
    g.channelInterpretation = 'speakers'
    g.connect(this.iemSum!)
    return g
  }

  async close() {
    this.stopAll()
    this.disableMic()
    if (this.ctx) {
      try {
        await this.ctx.close()
      } catch {
        /* 忽略关闭异常 */
      }
      this.ctx = null
    }
  }

  // ---------------------------------------------------------------
  // 设备与单声道检测
  // ---------------------------------------------------------------

  /** 当前输出设备的最大声道数。返回 1 表示系统把输出配置成了单声道。 */
  outputChannelCount(): number {
    const ctx = this.ctx
    if (!ctx) return 2
    try {
      return ctx.destination.maxChannelCount || 2
    } catch {
      return 2
    }
  }

  isMonoOutput(): boolean {
    return this.outputChannelCount() < 2
  }

  /** 列出可用的输出设备（不含默认项）。 */
  static async listOutputs(): Promise<MediaDeviceInfo[]> {
    const devs = await navigator.mediaDevices.enumerateDevices()
    return devs.filter((d) => d.kind === 'audiooutput')
  }

  static async listInputs(): Promise<MediaDeviceInfo[]> {
    const devs = await navigator.mediaDevices.enumerateDevices()
    return devs.filter((d) => d.kind === 'audioinput')
  }

  /** 切换输出设备。返回切换后的声道数，供界面重新判断单声道。 */
  async setOutputDevice(deviceId: string): Promise<number> {
    const ctx = await this.ensure()
    const id = deviceId || 'default'
    // AudioContext.setSinkId 是 Chromium 110+ 的能力，类型定义里尚未收录
    const anyCtx = ctx as unknown as { setSinkId?: (id: string) => Promise<void> }
    if (typeof anyCtx.setSinkId === 'function') {
      try {
        await anyCtx.setSinkId(id)
        this.lastSinkId = id
      } catch (e) {
        console.warn('setSinkId 失败，继续使用系统默认输出', e)
      }
    }
    return this.outputChannelCount()
  }

  currentSinkId(): string {
    return this.lastSinkId
  }

  // ---------------------------------------------------------------
  // 麦克风（耳返人声来源）
  // ---------------------------------------------------------------

  micActive = false
  micError = ''

  async enableMic(deviceId?: string, directOnly = true): Promise<boolean> {
    const ctx = await this.ensure()
    this.disableMic()
    this.micError = ''
    try {
      const constraints: MediaStreamConstraints = {
        audio: {
          deviceId: deviceId ? { exact: deviceId } : undefined,
          // 耳返必须关掉这三项：回声消除会把监听信号当回声压掉，
          // 降噪与自动增益会让返听听起来「忽大忽小」
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
          channelCount: 1,
        },
        video: false,
      }
      const stream = await navigator.mediaDevices.getUserMedia(constraints)
      this.micStream = stream
      const src = ctx.createMediaStreamSource(stream)

      // 80Hz 高通：滤掉手持噪声与低频嗡声，不伤男声基频
      const hp = ctx.createBiquadFilter()
      hp.type = 'highpass'
      hp.frequency.value = 80
      hp.Q.value = 0.707

      let tail: AudioNode = hp
      if (!directOnly) {
        const comp = ctx.createDynamicsCompressor()
        comp.threshold.value = -18
        comp.ratio.value = 3
        comp.attack.value = 0.003
        comp.release.value = 0.15
        hp.connect(comp)
        tail = comp
        this.micComp = comp
      }

      src.connect(hp)
      tail.connect(this.gains.mic!)
      this.micSource = src
      this.micHighpass = hp
      this.micActive = true
      return true
    } catch (e) {
      this.micError = explainMicError(e)
      this.micActive = false
      return false
    }
  }

  disableMic() {
    try {
      this.micSource?.disconnect()
    } catch {
      /* ignore */
    }
    this.micSource = null
    if (this.micStream) {
      this.micStream.getTracks().forEach((t) => t.stop())
      this.micStream = null
    }
    this.micActive = false
  }

  /** 麦克风输入电平（0..1），用于自检与界面提示"信号是否进来"。 */
  micLevel(): number {
    if (!this.micSource || !this.ctx) return 0
    // 用一个临时分析器测量，避免污染主输出
    return this.micPeek
  }

  private micPeek = 0
  private micAnalyser: AnalyserNode | null = null

  /** 附着麦克风电平表（在 enableMic 之后调用一次即可）。 */
  attachMicMeter() {
    if (!this.ctx || !this.micSource) return
    if (this.micAnalyser) return
    const a = this.ctx.createAnalyser()
    a.fftSize = 512
    this.micSource.connect(a)
    this.micAnalyser = a
  }

  readMicLevel(): number {
    const a = this.micAnalyser
    if (!a || !this.meterBuf) return 0
    const buf = this.meterBuf.subarray(0, a.fftSize)
    a.getFloatTimeDomainData(buf as Float32Array<ArrayBuffer>)
    let peak = 0
    for (let i = 0; i < buf.length; i++) {
      const v = Math.abs(buf[i])
      if (v > peak) peak = v
    }
    this.micPeek = Math.min(1, peak)
    return this.micPeek
  }

  // ---------------------------------------------------------------
  // 素材加载
  // ---------------------------------------------------------------

  /** 从 media 目录加载并解码一个音频文件到缓存。 */
  async loadBuffer(rel: string, key?: string): Promise<AudioBuffer | null> {
    if (!rel) return null
    const k = key || rel
    // 只有「key 相同且素材路径相同」才允许命中缓存。
    // rel 不同（如 inst 键上的原曲占位被伴奏替换）必须重新拉取；
    // 同名文件被重新生成的情况由调用方先 dropBuffer 保证不命中。
    if (this.bufferSrcs.get(k) === rel) {
      const cached = this.buffers.get(k)
      if (cached) return cached
    }
    const ctx = await this.ensure()
    const url = rel.startsWith('/') ? rel : mediaURL(rel)
    // 加时间戳防串：同名文件在磁盘上被重新生成（再次分离）后，
    // 浏览器 HTTP 缓存可能仍返回旧内容。
    const bust = (url.includes('?') ? '&' : '?') + 't=' + Date.now()
    const resp = await fetch(url + bust)
    if (!resp.ok) throw new Error(`载入音频失败（HTTP ${resp.status}）：${rel}`)
    const raw = await resp.arrayBuffer()
    const buf = await ctx.decodeAudioData(raw)
    this.buffers.set(k, buf)
    this.bufferSrcs.set(k, rel)
    return buf
  }

  getBuffer(key: string): AudioBuffer | undefined {
    return this.buffers.get(key)
  }

  /** 把一份已解码的缓冲挂到指定 key 上（换歌时复用，避免重复解码）。 */
  setBufferAlias(key: string, buf: AudioBuffer, rel?: string) {
    this.buffers.set(key, buf)
    if (rel) {
      this.bufferSrcs.set(key, rel)
    } else {
      this.bufferSrcs.delete(key)
    }
  }

  /** 清空除指定 key 之外的缓冲，用于换歌时释放内存。 */
  clearBuffersExcept(...keep: string[]) {
    for (const k of Array.from(this.buffers.keys())) {
      if (!keep.includes(k)) {
        this.buffers.delete(k)
        this.bufferSrcs.delete(k)
      }
    }
  }

  dropBuffer(key: string) {
    this.buffers.delete(key)
    this.bufferSrcs.delete(key)
  }

  clearBuffers() {
    this.buffers.clear()
    this.bufferSrcs.clear()
    this.stopAll()
  }

  /** 根据已加载素材推算总时长。 */
  recomputeDuration() {
    let d = 0
    this.buffers.forEach((b, k) => {
      // 提示音等短素材不参与时长计算
      if (k.startsWith('cue:') || k.startsWith('beep')) return
      if (b.duration > d) d = b.duration
    })
    this.duration = d
    return d
  }

  // ---------------------------------------------------------------
  // 增益
  // ---------------------------------------------------------------

  setGain(bus: BusName, v: number) {
    const g = bus === 'inst' ? this.instBus : bus === 'master' ? this.master : this.gains[bus]
    if (g) g.gain.value = v
  }

  getGain(bus: BusName): number {
    const g = bus === 'inst' ? this.instBus : bus === 'master' ? this.master : this.gains[bus]
    return g ? g.gain.value : 0
  }

  /** 单声道设备下的降级：只留某一侧内容。 */
  applyMonoFallback(policy: 'instrumental' | 'iem' | 'downmix') {
    if (!this.iemGain || !this.instBus) return
    switch (policy) {
      case 'instrumental':
        this.iemGain.gain.value = 0
        if (this.instBus.gain.value === 0) this.instBus.gain.value = this.FOLD_COMPENSATION
        break
      case 'iem':
        this.iemGain.gain.value = 1
        this.instBus.gain.value = 0
        break
      default:
        this.iemGain.gain.value = 1
        this.instBus.gain.value = this.FOLD_COMPENSATION
    }
  }

  /**
   * 恢复立体声标准路由（左=耳返母线，右=伴奏）。
   *
   * 必须在「设备其实是立体声」时调用——否则单声道降级策略会把 iemGain 永久置 0，
   * 表现就是「左耳完全没声音」，而界面上一切正常，极难排查。
   * 伴奏增益不在这里设置，由 applyGains() 按用户配置回填。
   */
  restoreStereoRouting() {
    if (this.iemGain) this.iemGain.gain.value = 1
  }

  // ---------------------------------------------------------------
  // 传输控制
  // ---------------------------------------------------------------

  position = 0

  /**
   * 开始播放。所有素材共用同一条时间轴，因此除了编导提示之外
   * 都从当前位置同步起播；提示需要按各自的时间点排程。
   */
  async play(cueList: { id: string; timeSec: number }[]) {
    const ctx = await this.ensure()
    if (this.playing) return
    const t0 = ctx.currentTime + 0.14 // 留一点调度余量，保证第一拍不吞
    this.startCtxTime = t0
    this.startOffset = this.position
    this.playing = true

    const seek = (key: string, target: AudioNode | null) => {
      const b = this.buffers.get(key)
      if (!b || !target) return
      const src = ctx.createBufferSource()
      src.buffer = b
      src.connect(target)
      const off = Math.max(0, Math.min(this.startOffset, Math.max(0, b.duration - 0.001)))
      src.start(t0, off)
      this.sources.push(src)
    }

    seek('inst', this.instBus)
    seek('click', this.gains.click)
    seek('vocal', this.gains.vocal)

    // 编导提示：已过时间点的，只补上还没播完的那一段
    for (const c of cueList) {
      const buf = this.buffers.get('cue:' + c.id)
      if (!buf) continue
      const delta = c.timeSec - this.startOffset
      if (delta >= 0) {
        const src = ctx.createBufferSource()
        src.buffer = buf
        src.connect(this.gains.cue!)
        src.start(t0 + delta, 0)
        this.sources.push(src)
      } else if (delta + buf.duration > 0) {
        const src = ctx.createBufferSource()
        src.buffer = buf
        src.connect(this.gains.cue!)
        src.start(t0, -delta)
        this.sources.push(src)
      }
    }
    this.startMeter()
  }

  pause() {
    if (!this.playing) return
    this.position = this.currentPosition()
    this.stopAll()
    this.stopMeter()
    this.playing = false
  }

  seekTo(sec: number) {
    const wasPlaying = this.playing
    this.stopAll()
    this.playing = false
    this.position = Math.max(0, Math.min(sec, this.duration || sec))
    this.startOffset = this.position
    if (wasPlaying) {
      // 交给调用方重新 play()，因为需要重新提供 cues 列表
      return true
    }
    return false
  }

  currentPosition(): number {
    if (!this.playing || !this.ctx) return this.position
    const p = this.ctx.currentTime - this.startCtxTime + this.startOffset
    return Math.max(0, Math.min(p, this.duration || p))
  }

  private stopAll() {
    for (const s of this.sources) {
      try {
        s.stop()
        s.disconnect()
      } catch {
        /* 已停止 */
      }
    }
    this.sources = []
    this.stopBeep()
  }

  // ---------------------------------------------------------------
  // 提示音（蜂鸣）——不消耗磁盘素材，直接在耳返母线里合成
  // ---------------------------------------------------------------

  beep(freq = 880, ms = 120, gain = 0.5) {
    if (!this.ctx) return
    this.stopBeep()
    const osc = this.ctx.createOscillator()
    const g = this.ctx.createGain()
    osc.type = 'sine'
    osc.frequency.value = freq
    const now = this.ctx.currentTime
    g.gain.setValueAtTime(0, now)
    g.gain.linearRampToValueAtTime(gain, now + 0.005)
    g.gain.exponentialRampToValueAtTime(0.0001, now + ms / 1000)
    osc.connect(g)
    g.connect(this.gains.cue!)
    osc.start(now)
    osc.stop(now + ms / 1000 + 0.02)
    this.beepOsc = osc
    this.beepGain = g
  }

  private stopBeep() {
    try {
      this.beepOsc?.stop()
      this.beepOsc?.disconnect()
      this.beepGain?.disconnect()
    } catch {
      /* ignore */
    }
    this.beepOsc = null
    this.beepGain = null
  }

  // ---------------------------------------------------------------
  // 电平表
  // ---------------------------------------------------------------

  onLevels: ((lv: EngineLevels) => void) | null = null

  private startMeter() {
    if (this.meterTimer != null) return
    const tick = () => {
      if (this.onLevels && this.analyserL && this.analyserR && this.master) {
        this.onLevels({
          left: this.readPeak(this.analyserL),
          right: this.readPeak(this.analyserR),
          master: this.master.gain.value,
        })
      }
      this.meterTimer = window.setTimeout(tick, 60)
    }
    tick()
  }

  private stopMeter() {
    if (this.meterTimer != null) {
      clearTimeout(this.meterTimer)
      this.meterTimer = null
    }
    this.onLevels?.({ left: 0, right: 0, master: this.master?.gain.value ?? 0 })
  }

  private readPeak(a: AnalyserNode): number {
    if (!this.meterBuf) return 0
    const buf = this.meterBuf.subarray(0, a.fftSize)
    a.getFloatTimeDomainData(buf as Float32Array<ArrayBuffer>)
    let peak = 0
    for (let i = 0; i < buf.length; i++) {
      const v = Math.abs(buf[i])
      if (v > peak) peak = v
    }
    return Math.min(1, peak)
  }

  // ---------------------------------------------------------------
  // 试听单个素材（不进入传输控制）
  // ---------------------------------------------------------------

  audition(rel: string, bus: BusName = 'cue'): void {
    if (!this.ctx) return
    void (async () => {
      try {
        const buf = await this.loadBuffer(rel, 'audition:' + rel)
        if (!buf) return
        const src = this.ctx!.createBufferSource()
        src.buffer = buf
        src.connect(this.gains[bus as Exclude<BusName, 'inst' | 'master'>] ?? this.master!)
        src.start()
      } catch (e) {
        console.error('试听失败', e)
      }
    })()
  }
}

// 把浏览器的麦克风错误翻译成用户能照着做的中文提示。
export function explainMicError(e: unknown): string {
  const err = e as { name?: string; message?: string }
  switch (err?.name) {
    case 'NotAllowedError':
    case 'SecurityError':
      return '麦克风权限被拒绝。请打开「Windows 设置 → 隐私和安全性 → 麦克风」，确认已开启并允许桌面应用访问。'
    case 'NotFoundError':
    case 'OverconstrainedError':
      return '没有找到可用的麦克风设备，请检查是否已插好麦克风或声卡。'
    case 'NotReadableError':
      return '麦克风被其它程序独占（常见于 OBS、会议软件）。请关闭这些程序后重试。'
    case 'AbortError':
      return '麦克风启动被中断，请重试。'
    default:
      return `麦克风启动失败：${err?.message || String(e)}`
  }
}

// 局部引用，避免与 bridge 形成循环依赖
function mediaURL(rel: string): string {
  const parts = rel.split(/[\\/]/).filter(Boolean)
  return '/media/' + parts.map(encodeURIComponent).join('/')
}

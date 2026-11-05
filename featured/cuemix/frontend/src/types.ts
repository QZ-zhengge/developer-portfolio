// 与 Go 后端共享的类型定义。
// 这些结构在 app.go / internal/* 中都有对应定义，改一处要同步改另一处。

export interface AppInfo {
  version: string
  productName: string
  dataDir: string
  mediaDir: string
  outputDir: string
  projectsDir: string
  cacheDir: string
  configFile: string
  fallback: boolean
  rootCause: string
  exePath: string
  platform: string
  dirCreated: boolean
}

export interface Voice {
  name: string
  culture: string
  gender: string
}

export interface Backend {
  id: string
  name: string
  kind: 'builtin' | 'python' | 'custom' | 'http'
  available: boolean
  detail: string
  quality: string
  requirement: string
}

export interface Capabilities {
  ffmpegPath: string
  ffmpegOk: boolean
  ttsOk: boolean
  voices: Voice[]
  backends: Backend[]
  builtinDecode: string[]
}

export interface Config {
  version: number
  outputDeviceId: string
  outputDevice: string
  monoPolicy: 'instrumental' | 'iem' | 'downmix'
  engine: string
  sepStrength: number
  pythonPath: string
  demucsModel: string
  customCmd: string
  httpEndpoint: string
  ffmpegPath: string
  sampleRate: number
  exportBitDepth: number
  masterGain: number
  instGain: number
  micGain: number
  clickGain: number
  cueGain: number
  vocalMonitorGain: number
  enableMic: boolean
  enableClick: boolean
  enableCue: boolean
  enableVocal: boolean
  micDirectOnly: boolean
  bpm: number
  beatsPerBar: number
  subdivision: number
  accentFirst: boolean
  voiceName: string
  voiceRate: number
  allowMonoSilence: boolean
}

export interface Imported {
  id: string
  name: string
  sourcePath: string
  playbackRel: string
  innerFormat: string
  wasNCM: boolean
  sizeBytes: number
  meta: Record<string, string>
  coverRel: string
  message: string
  needFFmpeg: boolean
  needsDecode: boolean
}

export interface ImportResult {
  ok: boolean
  item: Imported | null
  error: string
  filename: string
}

export interface ConvertItem {
  source: string
  name: string
  output: string
  ok: boolean
  message: string
}

export interface SeparationResult {
  ok: boolean
  instrumentalRel: string
  vocalRel: string
  engine: string
  notes: string[]
  elapsedMs: number
  durationSec: number
  error: string
  instrumentalPath: string
  /** 产出该结果的分离引擎版本，用于识别「旧引擎生成的陈旧伴奏」 */
  sepVersion: number
}

export interface MetronomeSpec {
  bpm: number
  beatsPerBar: number
  subdivision: number
  accentFirst: boolean
  duration: number
  sampleRate: number
  offsetSec: number
  gain: number
}

export interface MetronomeResult {
  rel: string
  durationSec: number
  bpm: number
  beatsPerBar: number
  clickCount: number
  error: string
}

export interface CueAudioResult {
  rel: string
  durationSec: number
  text: string
  error: string
}

export interface Cue {
  id: string
  timeSec: number
  text: string
  kind: 'voice' | 'beep' | 'text'
  voice: string
  rate: number
  gain: number
  enabled: boolean
  audioRel: string
}

export interface Project {
  id: string
  name: string
  createdAt: string
  updatedAt: string
  sourcePath: string
  sourceName: string
  wasNCM: boolean
  innerFormat: string
  sampleRate: number
  durationSec: number
  instrumentalRel: string
  vocalRel: string
  playbackRel: string
  engine: string
  separationAt: string
  /** 分离引擎版本（旧工程没有该字段 → 视为 0，即陈旧） */
  sepVersion?: number
  notes: string[]
  metronome: MetronomeSpec
  cues: Cue[]
}

export interface ProjectSummary {
  id: string
  name: string
  sourceName: string
  durationSec: number
  cueCount: number
  updatedAt: string
  file: string
}

export interface ExportResult {
  ok: boolean
  path: string
  paths: string[]
  message: string
  error: string
  peak: number
}

export interface SeparateProgress {
  percent: number
  stage: string
  detail: string
}

// Wails 注入的运行时对象
export interface GoBindings {
  Info(): Promise<AppInfo>
  Capabilities(): Promise<Capabilities>
  DetectFFmpeg(): Promise<string>
  GetConfig(): Promise<Config>
  SetConfig(c: Config): Promise<void>

  PickAndImport(): Promise<ImportResult[] | null>
  ImportPaths(paths: string[]): Promise<ImportResult[]>
  SetSourceInfo(id: string, duration: number, sampleRate: number, channels: number): Promise<void>
  SourceInfo(): Promise<[number, number, number]>
  Current(): Promise<Imported | null>

  PickAndConvertNCM(format: string, writeTags: boolean): Promise<ConvertItem[] | null>
  ConvertNCM(paths: string[], format: string, writeTags: boolean): Promise<ConvertItem[]>

  Separate(req: { backend: string; strength: number; exportWav: boolean }): Promise<SeparationResult>
  CancelJob(): Promise<void>
  EngineVersion(): Promise<number>

  BuildMetronome(spec: MetronomeSpec, durationSec: number, name: string): Promise<MetronomeResult>
  SynthCue(text: string, voice: string, rate: number): Promise<CueAudioResult>
  PreviewCue(text: string, voice: string, rate: number): Promise<CueAudioResult>
  Waveform(rel: string, buckets: number): Promise<number[]>

  ExportMix(req: unknown): Promise<ExportResult>
  SaveProject(p: Project): Promise<string>
  LoadProject(file: string): Promise<Project>
  ListProjects(): Promise<ProjectSummary[]>
  DeleteProject(id: string): Promise<void>

  OpenPath(path: string): Promise<void>
  OpenDataFolder(sub: string): Promise<void>
  PickExistingFile(title: string): Promise<string>
  Log(level: string, message: string): Promise<void>
}

declare global {
  interface Window {
    go?: { main: { App: GoBindings } }
    /** index.html 内联陷阱暴露的启动探测上报函数 */
    __cmProbe?: (stage: string) => void
    /** Vue 挂载成功标记 */
    __cmVueMounted?: boolean
    runtime?: {
      EventsOn(name: string, cb: (data: unknown) => void): void
      EventsOff(name: string): void
      WindowSetTitle(t: string): void
      /** Wails 把系统拖入窗口的文件路径回传，用它实现拖拽导入 */
      OnFileDrop?(cb: (x: number, y: number, paths: string[]) => void): void
      OnFileDropOff?(): void
    }
  }
}

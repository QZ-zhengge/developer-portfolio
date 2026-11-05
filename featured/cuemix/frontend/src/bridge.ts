// 与 Go 后端通信的统一入口。
//
// 刻意不使用 wails 自动生成的 wailsjs 绑定，改成自己声明类型：
// 生成物在首次构建前不存在，自己声明可以让前端独立编译、也更好读。

import type { GoBindings } from './types'

function bindings(): GoBindings {
  const b = window.go?.main?.App
  if (!b) {
    // 在纯浏览器里打开（例如独立调试前端）时给一个显式的报错，
    // 比满屏 "undefined is not a function" 好排查得多。
    throw new Error('未检测到后端接口。请通过 CueMix.exe 启动，而不是直接用浏览器打开。')
  }
  return b
}

/** 后端是否已就绪（Wails 注入是同步的，但 dev 模式下有极小的时间窗） */
export function isReady(): boolean {
  return !!window.go?.main?.App
}

/** 等待后端注入完成 */
export async function waitReady(timeoutMs = 8000): Promise<boolean> {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (isReady()) return true
    await new Promise((r) => setTimeout(r, 60))
  }
  return isReady()
}

export const api = {
  info: () => bindings().Info(),
  capabilities: () => bindings().Capabilities(),
  detectFFmpeg: () => bindings().DetectFFmpeg(),
  getConfig: () => bindings().GetConfig(),
  setConfig: (c: Parameters<GoBindings['SetConfig']>[0]) => bindings().SetConfig(c),

  pickAndImport: () => bindings().PickAndImport(),
  importPaths: (paths: string[]) => bindings().ImportPaths(paths),
  setSourceInfo: (id: string, d: number, sr: number, ch: number) =>
    bindings().SetSourceInfo(id, d, sr, ch),
  sourceInfo: () => bindings().SourceInfo(),
  current: () => bindings().Current(),

  pickAndConvertNCM: (format: string, tags: boolean) =>
    bindings().PickAndConvertNCM(format, tags),
  convertNCM: (paths: string[], format: string, tags: boolean) =>
    bindings().ConvertNCM(paths, format, tags),

  separate: (backend: string, strength: number, exportWav: boolean) =>
    bindings().Separate({ backend, strength, exportWav }),
  cancelJob: () => bindings().CancelJob(),
  engineVersion: () => bindings().EngineVersion(),

  buildMetronome: (spec: Parameters<GoBindings['BuildMetronome']>[0], dur: number, name: string) =>
    bindings().BuildMetronome(spec, dur, name),
  synthCue: (t: string, v: string, r: number) => bindings().SynthCue(t, v, r),
  previewCue: (t: string, v: string, r: number) => bindings().PreviewCue(t, v, r),
  waveform: (rel: string, buckets: number) => bindings().Waveform(rel, buckets),

  exportMix: (req: unknown) => bindings().ExportMix(req),
  saveProject: (p: Parameters<GoBindings['SaveProject']>[0]) => bindings().SaveProject(p),
  loadProject: (f: string) => bindings().LoadProject(f),
  listProjects: () => bindings().ListProjects(),
  deleteProject: (id: string) => bindings().DeleteProject(id),

  openPath: (p: string) => bindings().OpenPath(p),
  openDataFolder: (sub: string) => bindings().OpenDataFolder(sub),
  pickExistingFile: (t: string) => bindings().PickExistingFile(t),
  log: (level: string, msg: string) => bindings().Log(level, msg),
}

/** media 目录下的文件对应的可播放 URL */
export function mediaURL(rel: string): string {
  if (!rel) return ''
  const parts = rel.split(/[\\/]/).filter(Boolean)
  return '/media/' + parts.map(encodeURIComponent).join('/')
}

/** 监听后端事件 */
export function onEvent(name: string, cb: (data: unknown) => void): () => void {
  window.runtime?.EventsOn(name, cb)
  return () => window.runtime?.EventsOff(name)
}

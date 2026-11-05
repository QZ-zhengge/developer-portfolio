import { listen } from '@tauri-apps/api/event'
import { invoke } from '@tauri-apps/api/tauri'
import type { TerminalData } from '@/types'

// [DEBUG] 前缀的 ssh-output 内容由 Rust 后端用来排错，不能进入终端正文（会破坏 ANSI 渲染）
function stripDebugLines(content: string): string {
  return content
    .split(/(?<=\n)/)
    .filter(line => !/^\[DEBUG\]\s/.test(line))
    .join('')
}

export async function setupSshEventListeners(
  onData: (data: TerminalData) => void,
  onDisconnect: () => void
): Promise<void> {
  await listen('ssh-output', (event) => {
    const payload = event.payload as { content: string }
    const cleaned = stripDebugLines(payload.content)
    if (cleaned.length > 0) {
      onData({ type: 'output', content: cleaned })
    }
  })

  await listen('ssh-disconnected', () => {
    onDisconnect()
  })
}

export async function getPassword(serverId: string): Promise<string | null> {
  try {
    const result = await invoke('get_password', { serverId })
    return result as string | null
  } catch {
    return null
  }
}

export async function savePassword(serverId: string, password: string): Promise<void> {
  await invoke('save_password', { serverId, password })
}

export async function deletePassword(serverId: string): Promise<void> {
  await invoke('delete_password', { serverId })
}

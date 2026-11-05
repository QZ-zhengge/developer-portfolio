import { ref, computed } from 'vue'
import { invoke } from '@tauri-apps/api/tauri'
import type { ServerConfig, ConnectionStatus } from '@/types'

const servers = ref<ServerConfig[]>([])
const connectionStatus = ref<ConnectionStatus>({
  connected: false,
  connecting: false,
  disconnected: true
})
const activeServer = ref<ServerConfig | null>(null)

export function useServerStore() {
  const sortedServers = computed(() => {
    return [...servers.value].sort((a, b) => {
      const aTime = a.lastConnected || 0
      const bTime = b.lastConnected || 0
      return bTime - aTime
    })
  })

  async function loadServers(): Promise<void> {
    try {
      const response = await invoke('get_servers')
      if (response) {
        servers.value = response as ServerConfig[]
      }
    } catch {
      servers.value = []
    }
  }

  async function saveServer(server: ServerConfig): Promise<void> {
    servers.value = servers.value.filter(s => s.id !== server.id)
    servers.value.push(server)
    await invoke('save_server', { server })
  }

  async function deleteServer(id: string): Promise<void> {
    servers.value = servers.value.filter(s => s.id !== id)
    await invoke('delete_server', { id })
    if (activeServer.value?.id === id) {
      activeServer.value = null
    }
  }

  async function connectServer(serverId: string): Promise<void> {
    const server = servers.value.find(s => s.id === serverId)
    if (!server) return

    connectionStatus.value = {
      connected: false,
      connecting: true,
      disconnected: false
    }

    activeServer.value = server

    try {
      await invoke('ssh_connect', { serverId })
      server.lastConnected = Date.now()
      await saveServer(server)
      connectionStatus.value = {
        connected: true,
        connecting: false,
        disconnected: false,
        serverId
      }
    } catch (error) {
      connectionStatus.value = {
        connected: false,
        connecting: false,
        disconnected: true,
        error: error instanceof Error ? error.message : '连接失败'
      }
      activeServer.value = null
    }
  }

  async function disconnectServer(): Promise<void> {
    try {
      await invoke('ssh_disconnect')
    } catch {
    } finally {
      connectionStatus.value = {
        connected: false,
        connecting: false,
        disconnected: true
      }
      activeServer.value = null
    }
  }

  async function sendInput(text: string): Promise<void> {
    await invoke('ssh_send_input', { text })
  }

  async function resizeTerminal(cols: number, rows: number): Promise<void> {
    await invoke('ssh_resize', { cols, rows })
  }

  function generateId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
  }

  return {
    servers,
    sortedServers,
    connectionStatus,
    activeServer,
    loadServers,
    saveServer,
    deleteServer,
    connectServer,
    disconnectServer,
    sendInput,
    resizeTerminal,
    generateId
  }
}

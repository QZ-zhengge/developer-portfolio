export interface ServerConfig {
  id: string
  name: string
  host: string
  port: number
  username: string
  authType: 'password' | 'key'
  keyPath?: string
  lastConnected?: number
}

export interface ConnectionStatus {
  connected: boolean
  connecting: boolean
  disconnected: boolean
  error?: string
  serverId?: string
}

export interface TerminalData {
  type: 'output' | 'input'
  content: string
}

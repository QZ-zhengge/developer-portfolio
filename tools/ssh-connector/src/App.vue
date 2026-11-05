<script setup lang="ts">
import { ref, onMounted, provide } from 'vue'
import ServerCard from '@/components/ServerCard.vue'
import Terminal from '@/components/Terminal.vue'
import ConnectModal from '@/components/ConnectModal.vue'
import AiButton from '@/components/AiButton.vue'
import { useServerStore } from '@/stores/server'
import type { ServerConfig, TerminalData } from '@/types'
import { setupSshEventListeners } from '@/utils/ssh'

const {
  sortedServers,
  connectionStatus,
  activeServer,
  loadServers,
  saveServer,
  deleteServer,
  connectServer,
  disconnectServer
} = useServerStore()

const showModal = ref(false)
const editingServer = ref<ServerConfig | null>(null)
const terminalRef = ref<InstanceType<typeof Terminal> | null>(null)

onMounted(async () => {
  await loadServers()
  
  setupSshEventListeners(
    (data: TerminalData) => {
      if (data.type === 'output' && terminalRef.value) {
        terminalRef.value.write(data.content)
      }
    },
    () => {
      disconnectServer()
    }
  )

  document.addEventListener('contextmenu', (e) => {
    e.preventDefault()
  })
})

function handleAddServer() {
  editingServer.value = null
  showModal.value = true
}

function handleEditServer(server: ServerConfig) {
  editingServer.value = server
  showModal.value = true
}

function handleSaveServer(server: ServerConfig) {
  saveServer(server)
}

async function handleDeleteServer(id: string) {
  if (connectionStatus.value.connected && connectionStatus.value.serverId === id) {
    await disconnectServer()
  }
  deleteServer(id)
}

function handleConnect(serverId: string) {
  if (connectionStatus.value.connected && connectionStatus.value.serverId === serverId) {
    disconnectServer()
  } else {
    connectServer(serverId)
  }
}

provide('terminalRef', terminalRef)
</script>

<template>
  <div class="h-screen flex bg-dark-900">
    <div class="w-80 flex-shrink-0 bg-dark-800 border-r border-dark-700 flex flex-col relative">
      <div class="flex items-center justify-between px-4 py-4 border-b border-dark-700">
        <div class="flex items-center gap-3 min-w-0">
          <div class="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-700 rounded-xl flex items-center justify-center">
            <svg xmlns="http://www.w3.org/2000/svg" class="w-6 h-6 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 20h9"/>
              <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
            </svg>
          </div>
          <div class="min-w-0">
            <h1 class="text-white font-bold text-lg leading-tight">SSH Connector</h1>
            <p class="text-dark-500 text-xs leading-tight">远程服务器管理</p>
          </div>
        </div>
        <AiButton />
      </div>
      
      <div class="p-4">
        <button
          class="w-full flex items-center justify-center gap-2 px-4 py-3 bg-primary-600 hover:bg-primary-500 text-white rounded-xl font-medium transition-all duration-300 hover:shadow-lg hover:shadow-primary-500/30 active:scale-95"
          @click="handleAddServer"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="12" x2="12" y1="5" y2="19"/>
            <line x1="5" x2="19" y1="12" y2="12"/>
          </svg>
          添加服务器
        </button>
      </div>
      
      <div class="flex-1 overflow-y-auto px-4 pb-20">
        <div v-if="sortedServers.length === 0" class="text-center py-12">
          <svg xmlns="http://www.w3.org/2000/svg" class="w-12 h-12 text-dark-600 mx-auto mb-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
            <polyline points="22 4 12 14.01 9 11.01"/>
          </svg>
          <p class="text-dark-500 text-sm">暂无服务器</p>
          <p class="text-dark-600 text-xs mt-1">点击上方按钮添加</p>
        </div>
        
        <div v-else class="space-y-3">
          <ServerCard
            v-for="server in sortedServers"
            :key="server.id"
            :server="server"
            :is-connecting="connectionStatus.connecting && activeServer?.id === server.id"
            :is-connected="connectionStatus.connected && connectionStatus.serverId === server.id"
            @connect="handleConnect"
            @edit="handleEditServer"
            @delete="handleDeleteServer"
          />
        </div>
      </div>
      
      <div v-if="activeServer" class="absolute bottom-0 left-0 right-0 px-4 py-3 bg-dark-800 border-t border-dark-700">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-white font-medium text-sm">{{ activeServer.name }}</p>
            <p class="text-dark-500 text-xs">{{ activeServer.username }}@{{ activeServer.host }}</p>
          </div>
          <button
            class="px-3 py-1.5 text-sm bg-red-900/50 hover:bg-red-900 text-red-400 rounded-lg transition-colors"
            @click="disconnectServer"
          >
            断开连接
          </button>
        </div>
      </div>
    </div>
    
    <div class="flex-1 overflow-hidden relative">
      <Terminal
        ref="terminalRef"
        :connection-status="connectionStatus"
      />
    </div>
    
    <ConnectModal
      :visible="showModal"
      :server="editingServer"
      @save="handleSaveServer"
      @close="showModal = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import type { ServerConfig } from '@/types'
import { getPassword, savePassword, deletePassword } from '@/utils/ssh'

const props = defineProps<{
  visible: boolean
  server?: ServerConfig | null
}>()

const emit = defineEmits<{
  save: [server: ServerConfig]
  close: []
}>()

const form = ref({
  name: '',
  host: '',
  port: 22,
  username: '',
  authType: 'password' as 'password' | 'key',
  password: '',
  keyPath: '',
  savePassword: true
})

watch(() => props.visible, async (visible) => {
  if (visible) {
    if (props.server) {
      form.value = {
        name: props.server.name,
        host: props.server.host,
        port: props.server.port,
        username: props.server.username,
        authType: props.server.authType,
        password: '',
        keyPath: props.server.keyPath || '',
        savePassword: true
      }
      if (props.server.authType === 'password') {
        const savedPassword = await getPassword(props.server.id)
        if (savedPassword) {
          form.value.password = savedPassword
        }
      }
    } else {
      form.value = {
        name: '',
        host: '',
        port: 22,
        username: '',
        authType: 'password',
        password: '',
        keyPath: '',
        savePassword: true
      }
    }
  }
})

async function handleSubmit() {
  if (!form.value.name || !form.value.host || !form.value.username) {
    return
  }

  const server: ServerConfig = {
    id: props.server?.id || `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    name: form.value.name,
    host: form.value.host,
    port: form.value.port,
    username: form.value.username,
    authType: form.value.authType,
    keyPath: form.value.authType === 'key' ? form.value.keyPath : undefined
  }

  if (form.value.authType === 'password') {
    if (form.value.savePassword && form.value.password) {
      await savePassword(server.id, form.value.password)
    } else if (props.server?.id && !form.value.savePassword) {
      await deletePassword(props.server.id)
    }
  }

  emit('save', server)
  emit('close')
}

function handleClose() {
  emit('close')
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="visible"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in"
      @click.self="handleClose"
    >
      <div class="bg-dark-800 rounded-2xl w-full max-w-md mx-4 overflow-hidden animate-slide-up">
        <div class="flex items-center justify-between px-6 py-4 border-b border-dark-700">
          <h2 class="text-lg font-semibold text-white">{{ server ? '编辑服务器' : '新建服务器' }}</h2>
          <button
            class="p-1 rounded-lg hover:bg-dark-700 text-dark-400 hover:text-white transition-colors"
            @click="handleClose"
          >
            <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="18" x2="6" y1="6" y2="18"/>
              <line x1="6" x2="18" y1="6" y2="18"/>
            </svg>
          </button>
        </div>
        
        <form @submit.prevent="handleSubmit" class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium text-dark-300 mb-1.5">服务器名称</label>
            <input
              v-model="form.name"
              type="text"
              placeholder="例如：生产服务器"
              class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
              required
            />
          </div>
          
          <div>
            <label class="block text-sm font-medium text-dark-300 mb-1.5">IP地址</label>
            <input
              v-model="form.host"
              type="text"
              placeholder="例如：192.168.1.100"
              class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
              required
            />
          </div>
          
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-dark-300 mb-1.5">端口</label>
              <input
                v-model.number="form.port"
                type="number"
                min="1"
                max="65535"
                class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
              />
            </div>
            
            <div>
              <label class="block text-sm font-medium text-dark-300 mb-1.5">用户名</label>
              <input
                v-model="form.username"
                type="text"
                placeholder="例如：root"
                class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
                required
              />
            </div>
          </div>
          
          <div>
            <label class="block text-sm font-medium text-dark-300 mb-1.5">认证方式</label>
            <div class="flex gap-2">
              <button
                type="button"
                :class="[
                  'flex-1 px-4 py-2 rounded-lg font-medium transition-all',
                  form.authType === 'password'
                    ? 'bg-primary-600 text-white'
                    : 'bg-dark-900 text-dark-400 border border-dark-600 hover:border-dark-500'
                ]"
                @click="form.authType = 'password'"
              >
                密码认证
              </button>
              <button
                type="button"
                :class="[
                  'flex-1 px-4 py-2 rounded-lg font-medium transition-all',
                  form.authType === 'key'
                    ? 'bg-primary-600 text-white'
                    : 'bg-dark-900 text-dark-400 border border-dark-600 hover:border-dark-500'
                ]"
                @click="form.authType = 'key'"
              >
                密钥认证
              </button>
            </div>
          </div>
          
          <div v-if="form.authType === 'password'">
            <div class="flex items-center justify-between">
              <label class="block text-sm font-medium text-dark-300 mb-1.5">密码</label>
              <label class="flex items-center gap-2 text-sm text-dark-400 cursor-pointer">
                <input
                  v-model="form.savePassword"
                  type="checkbox"
                  class="w-4 h-4 rounded border-dark-600 bg-dark-900 text-primary-600 focus:ring-primary-500"
                />
                记住密码
              </label>
            </div>
            <input
              v-model="form.password"
              type="password"
              placeholder="输入密码"
              class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
            />
          </div>
          
          <div v-if="form.authType === 'key'">
            <label class="block text-sm font-medium text-dark-300 mb-1.5">密钥路径</label>
            <input
              v-model="form.keyPath"
              type="text"
              placeholder="例如：~/.ssh/id_rsa"
              class="w-full px-4 py-2.5 bg-dark-900 border border-dark-600 rounded-lg text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
            />
          </div>
          
          <div class="flex gap-3 pt-4">
            <button
              type="button"
              class="flex-1 px-4 py-2.5 bg-dark-700 hover:bg-dark-600 text-white rounded-lg font-medium transition-colors"
              @click="handleClose"
            >
              取消
            </button>
            <button
              type="submit"
              class="flex-1 px-4 py-2.5 bg-primary-600 hover:bg-primary-500 text-white rounded-lg font-medium transition-colors"
            >
              {{ server ? '保存' : '添加' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

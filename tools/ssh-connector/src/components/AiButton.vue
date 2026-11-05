<script setup lang="ts">
import { ref } from 'vue'
import { invoke } from '@tauri-apps/api/tauri'

const isLoading = ref(false)
const showTooltip = ref(false)

async function handleAiClick() {
  try {
    isLoading.value = true
    await invoke('ai_analyze', { input: 'test' })
  } catch (error) {
    console.error('AI not available:', error)
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="relative">
    <button
      class="flex items-center justify-center gap-1.5 px-2.5 py-1.5 bg-gradient-to-br from-primary-500/20 to-primary-700/20 hover:from-primary-500/30 hover:to-primary-700/30 border border-primary-500/30 hover:border-primary-500/50 text-primary-400 hover:text-primary-300 rounded-lg text-sm font-medium transition-all duration-200 flex-shrink-0"
      :class="{ 'opacity-50 cursor-wait': isLoading }"
      :disabled="isLoading"
      @click="handleAiClick"
      @mouseenter="showTooltip = true"
      @mouseleave="showTooltip = false"
      title="AI助手"
    >
      <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="10"/>
        <path d="M8 14s1.5 2 4 2 4-2 4-2"/>
        <line x1="9" x2="9.01" y1="9" y2="9"/>
        <line x1="15" x2="15.01" y1="9" y2="9"/>
      </svg>
      <span>AI</span>
    </button>

    <div
      v-if="showTooltip && !isLoading"
      class="absolute top-full right-0 mt-1 px-2 py-1 bg-dark-900 border border-dark-600 rounded shadow-lg text-dark-300 text-xs whitespace-nowrap z-50"
    >
      AI功能开发中
    </div>
  </div>
</template>

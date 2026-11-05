<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'

interface MenuItem {
  label: string
  action: string
  icon?: string
  danger?: boolean
}

defineProps<{
  items: MenuItem[]
  x: number
  y: number
  visible: boolean
}>()

const emit = defineEmits<{
  select: [action: string]
  close: []
}>()

function handleClick(action: string) {
  emit('select', action)
  emit('close')
}

function handleOutsideClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (!target.closest('.context-menu')) {
    emit('close')
  }
}

onMounted(() => {
  document.addEventListener('click', handleOutsideClick)
})

onUnmounted(() => {
  document.removeEventListener('click', handleOutsideClick)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="visible"
        class="context-menu fixed z-50 bg-dark-800 rounded-lg shadow-2xl border border-dark-600 py-1 min-w-[160px]"
        :style="{ left: `${x}px`, top: `${y}px` }"
      >
        <button
          v-for="item in items"
          :key="item.action"
          class="w-full px-4 py-2 text-left text-sm flex items-center gap-2 hover:bg-dark-700 transition-colors"
          :class="{ 'text-red-400 hover:bg-red-900/30': item.danger, 'text-white': !item.danger }"
          @click="handleClick(item.action)"
        >
          <svg v-if="item.icon === 'connect'" xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M15 3h6v6"/>
            <path d="M18 3l3 3"/>
            <path d="M21 15v6h-6"/>
            <path d="M15 21l-3-3"/>
            <path d="M3 21h-3v-6"/>
            <path d="M3 18l-3-3"/>
            <path d="M6 3H3v6"/>
            <path d="M3 6l3-3"/>
          </svg>
          <svg v-else-if="item.icon === 'edit'" xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>
            <path d="m15 5 4 4"/>
          </svg>
          <svg v-else-if="item.icon === 'delete'" xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 6h18"/>
            <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>
            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>
          </svg>
          <span>{{ item.label }}</span>
        </button>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: scale(0.95);
}
</style>

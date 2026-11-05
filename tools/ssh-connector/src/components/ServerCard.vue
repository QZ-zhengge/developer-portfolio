<script setup lang="ts">import { ref, computed } from 'vue';
import type { ServerConfig } from '@/types';
import ContextMenu from './ContextMenu.vue';
const props = defineProps<{
 server: ServerConfig;
 isConnecting: boolean;
 isConnected: boolean;
}>();
const emit = defineEmits<{
 connect: [
 id: string
 ];
 edit: [
 server: ServerConfig
 ];
 delete: [
 id: string
 ];
}>();
const menuVisible = ref(false);
const menuX = ref(0);
const menuY = ref(0);
const statusColor = computed(() => {
 if (props.isConnected)
 return 'bg-green-500';
 if (props.isConnecting)
 return 'bg-yellow-500';
 return 'bg-gray-500';
});
const statusText = computed(() => {
 if (props.isConnected)
 return '已连接';
 if (props.isConnecting)
 return '连接中...';
 return '离线';
});
const lastConnectedText = computed(() => {
 if (!props.server.lastConnected)
 return '从未连接';
 const date = new Date(props.server.lastConnected);
 return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
});
const menuItems = computed(() => [
 { label: '连接', action: 'connect', icon: 'connect' },
 { label: '编辑', action: 'edit', icon: 'edit' },
 { label: '删除', action: 'delete', icon: 'delete', danger: true },
]);
function handleRightClick(e: MouseEvent) {
 e.preventDefault();
 e.stopPropagation();
 menuX.value = e.clientX;
 menuY.value = e.clientY;
 menuVisible.value = true;
}
function handleMenuSelect(action: string) {
 switch (action) {
 case 'connect':
 emit('connect', props.server.id);
 break;
 case 'edit':
 emit('edit', props.server);
 break;
 case 'delete':
 emit('delete', props.server.id);
 break;
 }
}
function closeMenu() {
 menuVisible.value = false;
}
</script>

<template>
  <div
    class="relative bg-dark-800 rounded-xl p-4 cursor-pointer transition-all duration-300 hover:bg-dark-700 hover:scale-[1.02] border border-dark-600 hover:border-primary-500/50"
    :class="{ 'ring-2 ring-primary-500': isConnected }"
    @click="emit('connect', server.id)"
    @contextmenu="handleRightClick"
  >
    <div class="flex items-start justify-between mb-3">
      <div class="flex items-center gap-3">
        <div
          class="w-3 h-3 rounded-full animate-pulse"
          :class="statusColor"
        ></div>
        <div>
          <h3 class="text-white font-semibold text-lg">{{ server.name }}</h3>
          <p class="text-dark-400 text-sm">{{ server.username }}@{{ server.host }}</p>
        </div>
      </div>
      <div class="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        <button
          class="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-dark-400 hover:text-white transition-colors"
          @click.stop="emit('edit', server)"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>
            <path d="m15 5 4 4"/>
          </svg>
        </button>
        <button
          class="p-2 rounded-lg bg-dark-700 hover:bg-red-900/50 text-dark-400 hover:text-red-400 transition-colors"
          @click.stop="emit('delete', server.id)"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 6h18"/>
            <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>
            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>
          </svg>
        </button>
      </div>
    </div>
    
    <div class="flex items-center justify-between text-sm">
      <span class="text-dark-500">端口: {{ server.port }}</span>
      <span class="text-dark-500">{{ statusText }}</span>
    </div>
    
    <div class="mt-2 text-xs text-dark-600">
      上次连接: {{ lastConnectedText }}
    </div>
    
    <ContextMenu
      :items="menuItems"
      :x="menuX"
      :y="menuY"
      :visible="menuVisible"
      @select="handleMenuSelect"
      @close="closeMenu"
    />
  </div>
</template>

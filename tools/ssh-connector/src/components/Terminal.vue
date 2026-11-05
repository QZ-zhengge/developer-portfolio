<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import { WebLinksAddon } from '@xterm/addon-web-links';
import type { ConnectionStatus } from '@/types';
import { useServerStore } from '@/stores/server';

const props = defineProps<{
  connectionStatus: ConnectionStatus;
}>();

const terminalContainer = ref<HTMLElement | null>(null);
const { sendInput, resizeTerminal } = useServerStore();

let terminal: Terminal | null = null;
let fitAddon: FitAddon | null = null;
let outputBuffer: string[] = [];
let initTimeoutId: ReturnType<typeof setTimeout> | null = null;

function initTerminal() {
  if (!terminalContainer.value || terminal) return;

  terminal = new Terminal({
    cursorBlink: true,
    cursorStyle: 'bar',
    scrollback: 10000,
    fontSize: 14,
    fontFamily: 'Consolas, Monaco, "Courier New", monospace',
    theme: {
      background: '#0f172a',
      foreground: '#e2e8f0',
      cursor: '#3b82f6',
      selectionBackground: '#3b82f6',
      black: '#0f172a',
      red: '#ef4444',
      green: '#22c55e',
      yellow: '#eab308',
      blue: '#3b82f6',
      magenta: '#a855f7',
      cyan: '#06b6d4',
      white: '#e2e8f0',
      brightBlack: '#334155',
      brightRed: '#f87171',
      brightGreen: '#4ade80',
      brightYellow: '#facc15',
      brightBlue: '#60a5fa',
      brightMagenta: '#c084fc',
      brightCyan: '#22d3ee',
      brightWhite: '#f1f5f9'
    }
  });

  fitAddon = new FitAddon();
  terminal.loadAddon(fitAddon);
  terminal.loadAddon(new WebLinksAddon());
  terminal.open(terminalContainer.value);

  setTimeout(() => {
    fitAddon?.fit();
    if (terminal && props.connectionStatus.connected) {
      resizeTerminal(terminal.cols, terminal.rows);
    }
  }, 100);

  flushBuffer();

  terminal.onData((data) => {
    sendInput(data);
  });
}

function flushBuffer() {
  if (!terminal) return;
  for (const content of outputBuffer) {
    terminal.write(content);
  }
  outputBuffer = [];
}

function destroyTerminal() {
  terminal?.dispose();
  terminal = null;
  fitAddon = null;
  outputBuffer = [];
}

function handleResize() {
  fitAddon?.fit();
  if (terminal && props.connectionStatus.connected) {
    resizeTerminal(terminal.cols, terminal.rows);
  }
}

function handlePaste(event: ClipboardEvent) {
  event.preventDefault();
  const text = event.clipboardData?.getData('text');
  if (text && terminal && props.connectionStatus.connected) {
    sendInput(text);
  }
}

async function handlePasteAndEnter() {
  try {
    const text = await navigator.clipboard.readText();
    if (text && props.connectionStatus.connected) {
      await sendInput(text + '\r');
    }
  } catch (e) {
    console.error('Clipboard access failed:', e);
  }
}

onMounted(() => {
  window.addEventListener('resize', handleResize);
  window.addEventListener('paste', handlePaste);
});

onUnmounted(() => {
  window.removeEventListener('resize', handleResize);
  window.removeEventListener('paste', handlePaste);
  if (initTimeoutId) {
    clearTimeout(initTimeoutId);
    initTimeoutId = null;
  }
  destroyTerminal();
});

watch(() => props.connectionStatus.connected, async (connected) => {
  if (initTimeoutId) {
    clearTimeout(initTimeoutId);
    initTimeoutId = null;
  }

  if (connected) {
    await nextTick();
    initTimeoutId = setTimeout(() => {
      initTerminal();
      if (terminal) {
        terminal.focus();
      }
    }, 100);
  } else {
    destroyTerminal();
  }
});

watch(() => props.connectionStatus.error, (error) => {
  if (error) {
    destroyTerminal();
  }
});

defineExpose({
  write: (data: string) => {
    if (terminal) {
      terminal.write(data);
    } else {
      outputBuffer.push(data);
    }
  },
  focus: () => {
    terminal?.focus();
  },
  init: () => {
    initTerminal();
  }
});
</script>

<template>
  <div class="h-full flex flex-col bg-dark-900 relative overflow-hidden">
    <div class="flex items-center justify-between px-4 py-2 bg-dark-800 border-b border-dark-700 flex-shrink-0">
      <div class="flex items-center gap-3">
        <div class="flex gap-1.5">
          <div class="w-3 h-3 rounded-full bg-red-500"></div>
          <div class="w-3 h-3 rounded-full bg-yellow-500"></div>
          <div class="w-3 h-3 rounded-full bg-green-500"></div>
        </div>
        <span class="text-dark-400 text-sm">SSH Terminal</span>
      </div>
      <button
        class="px-3 py-1.5 text-sm bg-primary-600 hover:bg-primary-500 text-white rounded-lg transition-colors flex items-center gap-2"
        @click="handlePasteAndEnter"
      >
        <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
        </svg>
        粘贴并执行
      </button>
    </div>

    <div class="flex-1 w-full p-4 overflow-hidden" style="min-height: 0;">
      <div ref="terminalContainer" class="w-full h-full" style="min-height: 0;"></div>
    </div>

    <div 
      v-if="connectionStatus.connecting || (connectionStatus.disconnected && !connectionStatus.error) || connectionStatus.error" 
      class="absolute inset-0 bg-dark-900/95 flex items-center justify-center z-10 flex-col"
    >
      <div v-if="connectionStatus.connecting" class="text-center">
        <div class="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p class="text-dark-300">正在连接服务器...</p>
      </div>

      <div v-else-if="connectionStatus.disconnected && !connectionStatus.error" class="text-center">
        <svg xmlns="http://www.w3.org/2000/svg" class="w-16 h-16 text-dark-600 mx-auto mb-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="2" y="3" width="20" height="14" rx="2" ry="2"/>
          <line x1="8" x2="16" y1="21" y2="21"/>
          <line x1="12" x2="12" y1="17" y2="21"/>
        </svg>
        <p class="text-dark-500 text-lg">选择服务器开始连接</p>
        <p class="text-dark-600 text-sm mt-2">点击左侧服务器卡片即可连接</p>
      </div>

      <div v-else-if="connectionStatus.error" class="text-center">
        <svg xmlns="http://www.w3.org/2000/svg" class="w-16 h-16 text-red-500 mx-auto mb-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="12" cy="12" r="10"/>
          <line x1="15" x2="9" y1="9" y2="15"/>
          <line x1="9" x2="15" y1="9" y2="15"/>
        </svg>
        <p class="text-red-400 text-lg">{{ connectionStatus.error }}</p>
        <p class="text-dark-600 text-sm mt-2">请检查服务器配置后重试</p>
      </div>
    </div>
  </div>
</template>

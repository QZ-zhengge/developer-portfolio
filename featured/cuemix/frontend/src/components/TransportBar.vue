<script setup lang="ts">
// 走带控制条：播放/暂停/停止、进度、时间码、主输出电平与总音量。
import { computed } from 'vue'

const props = defineProps<{
  playing: boolean
  position: number
  duration: number
  levelsL: number
  levelsR: number
  masterGain: number
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'play'): void
  (e: 'pause'): void
  (e: 'stop'): void
  (e: 'seek', sec: number): void
  (e: 'update:masterGain', v: number): void
}>()

function fmt(sec: number): string {
  if (!isFinite(sec) || sec < 0) sec = 0
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  const ms = Math.floor((sec % 1) * 100)
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(ms).padStart(2, '0')}`
}

const posText = computed(() => fmt(props.position))
const durText = computed(() => fmt(props.duration))
const percent = computed(() =>
  props.duration > 0 ? Math.min(100, (props.position / props.duration) * 100) : 0,
)

/** 拖动进度条（点按 / 拖拽都支持） */
function onSeek(e: MouseEvent) {
  const el = e.currentTarget as HTMLElement
  const rect = el.getBoundingClientRect()
  const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width))
  emit('seek', ratio * props.duration)
}
</script>

<template>
  <div class="transport">
    <button class="primary" :disabled="loading || duration <= 0" @click="playing ? emit('pause') : emit('play')">
      {{ playing ? '⏸ 暂停' : '▶ 播放' }}
    </button>
    <button :disabled="loading" @click="emit('stop')">⏹ 回到开头</button>

    <div class="time">{{ posText }} <small>/ {{ durText }}</small></div>

    <div
      class="seekbar"
      style="flex: 1; height: 22px; display: flex; align-items: center; cursor: pointer"
      @click="onSeek"
    >
      <div style="position: relative; width: 100%; height: 6px; background: var(--bg); border-radius: 3px; border: 1px solid var(--line-soft)">
        <div
          style="position: absolute; left: 0; top: 0; bottom: 0; background: var(--accent); border-radius: 3px"
          :style="{ width: percent + '%' }"
        />
        <div
          style="position: absolute; top: -4px; width: 2px; height: 14px; background: var(--text)"
          :style="{ left: `calc(${percent}% - 1px)` }"
        />
      </div>
    </div>

    <div style="width: 96px">
      <div style="display: flex; gap: 6px; align-items: center; margin-bottom: 3px">
        <span class="mono-val" style="width: 30px">主输出</span>
        <span class="mono-val" style="color: var(--text-faint)">{{ Math.round(masterGain * 100) }}</span>
      </div>
      <input
        type="range"
        min="0"
        max="1.5"
        step="0.01"
        :value="masterGain"
        @input="emit('update:masterGain', Number(($event.target as HTMLInputElement).value))"
      />
    </div>

    <div style="width: 78px; display: flex; flex-direction: column; gap: 4px">
      <div style="display: flex; align-items: center; gap: 5px">
        <span class="badge left" style="padding: 0 5px; font-size: 9.5px">L 耳返</span>
        <div class="meter" style="flex: 1">
          <i :style="{ width: Math.min(100, levelsL * 100) + '%', background: 'var(--left)' }" />
        </div>
      </div>
      <div style="display: flex; align-items: center; gap: 5px">
        <span class="badge right" style="padding: 0 5px; font-size: 9.5px">R 伴奏</span>
        <div class="meter" style="flex: 1">
          <i :style="{ width: Math.min(100, levelsR * 100) + '%', background: 'var(--right)' }" />
        </div>
      </div>
    </div>
  </div>
</template>

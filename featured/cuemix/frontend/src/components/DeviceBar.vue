<script setup lang="ts">
// 底部状态栏：输出设备选择、声道数检测、单声道降级策略、左右声道说明。
import { computed } from 'vue'

const props = defineProps<{
  outputs: MediaDeviceInfo[]
  selectedId: string
  channelCount: number
  monoPolicy: 'instrumental' | 'iem' | 'downmix'
  sampleRate: number
  instOn: boolean
  clickBpm: number
  cueCount: number
}>()

const emit = defineEmits<{
  (e: 'select', id: string): void
  (e: 'update:monoPolicy', p: 'instrumental' | 'iem' | 'downmix'): void
  (e: 'refresh'): void
  (e: 'open-settings'): void
}>()

const isMono = computed(() => props.channelCount < 2)

function label(d: MediaDeviceInfo, i: number): string {
  return d.label || `输出设备 #${i + 1}（${d.deviceId.slice(0, 6)}）`
}

const policyText = computed(() => {
  switch (props.monoPolicy) {
    case 'instrumental':
      return '仅播放伴奏'
    case 'iem':
      return '仅播放耳返'
    default:
      return '耳返 + 伴奏下混'
  }
})
</script>

<template>
  <div class="statusbar">
    <span class="badge" :class="isMono ? 'warn' : 'ok'">
      {{ isMono ? '单声道输出' : channelCount + ' 声道输出' }}
    </span>

    <span class="mono-val">设备</span>
    <select
      style="width: 200px"
      :value="selectedId"
      @change="emit('select', ($event.target as HTMLSelectElement).value)"
    >
      <option value="default">系统默认输出</option>
      <option v-for="(d, i) in outputs" :key="d.deviceId" :value="d.deviceId">
        {{ label(d, i) }}
      </option>
    </select>
    <button class="tiny ghost" title="重新枚举设备" @click="emit('refresh')">刷新</button>

    <template v-if="isMono">
      <span style="color: var(--warn)">⚠ 检测到输出为单声道，已按需求自动降级：</span>
      <select
        style="width: 150px"
        :value="monoPolicy"
        @change="
          emit('update:monoPolicy', ($event.target as HTMLSelectElement).value as 'instrumental' | 'iem' | 'downmix')
        "
      >
        <option value="instrumental">仅播放伴奏</option>
        <option value="iem">仅播放耳返</option>
        <option value="downmix">两者下混</option>
      </select>
      <span class="mono-val" style="color: var(--text-faint)">当前：{{ policyText }}</span>
    </template>

    <span class="spacer" />

    <span class="badge left">左 = 耳返（提示 {{ cueCount }} 条 / 节拍 {{ clickBpm }}BPM）</span>
    <span class="badge right">右 = {{ instOn ? '伴奏 · 人声已剥离' : '伴奏（未分离）' }}</span>
    <span class="mono-val">{{ sampleRate }} Hz</span>
    <button class="tiny ghost" @click="emit('open-settings')">设置</button>
  </div>
</template>

<style scoped>
.statusbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 14px;
  background: var(--bg-2);
  border-top: 1px solid var(--line);
  font-size: 12px;
  flex-wrap: wrap;
}
.statusbar .spacer {
  flex: 1;
}
</style>

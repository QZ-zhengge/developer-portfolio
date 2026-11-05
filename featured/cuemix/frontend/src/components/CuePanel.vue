<script setup lang="ts">
// 编导提示面板：像演出监督一样管理时间轴上的语音口令。
import { computed, ref } from 'vue'
import type { Cue, Voice } from '../types'

const props = defineProps<{
  cues: Cue[]
  duration: number
  position: number
  voices: Voice[]
  ttsOk: boolean
  voiceName: string
  voiceRate: number
  enabled: boolean
  synthBusy: boolean
}>()

const emit = defineEmits<{
  (e: 'add', text: string, kind: 'voice' | 'beep' | 'text'): void
  (e: 'remove', id: string): void
  (e: 'toggle', id: string): void
  (e: 'preview', text: string): void
  (e: 'synth', id: string): void
  (e: 'seek', sec: number): void
  (e: 'update', cue: Cue): void
  (e: 'patch', v: { voiceName?: string; voiceRate?: number }): void
}>()

const draft = ref('')
const kind = ref<'voice' | 'beep' | 'text'>('voice')

// 常用口令模板：演出监督实际最常喊的几句话
const presets = [
  '准备',
  '还有一分钟',
  '还有三十秒',
  '十秒倒计时',
  '三、二、一，开始',
  '副歌，进',
  '注意音准',
  '结尾收',
  '掌声，退场',
]

const sorted = computed(() => [...props.cues].sort((a, b) => a.timeSec - b.timeSec))
const nextCue = computed(() => sorted.value.find((c) => c.timeSec > props.position))

function fmt(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function add() {
  const t = draft.value.trim()
  if (kind.value !== 'beep' && !t) return
  emit('add', t, kind.value)
  draft.value = ''
}
</script>

<template>
  <div class="card">
    <header>
      <span class="idx">③</span>
      编导提示
      <span class="spacer" />
      <span v-if="nextCue" class="badge left">下一条 {{ fmt(nextCue.timeSec) }} · {{ nextCue.text }}</span>
      <span v-else class="badge">已到最后一条</span>
    </header>

    <div class="content tight">
      <div v-if="!enabled" class="hint">编导提示当前已关闭（在左侧耳返母线中开启后才会播出）。</div>
      <div v-if="!ttsOk" class="banner warn" style="font-size: 11.5px">
        未检测到系统语音引擎，语音类提示将无法合成。可改用「提示音」类型，或在 Windows 设置里安装中文语音包。
      </div>

      <div class="field">
        <select v-model="kind" style="width: 92px">
          <option value="voice">语音播报</option>
          <option value="beep">提示音</option>
          <option value="text">仅提词</option>
        </select>
        <input
          v-model="draft"
          type="text"
          class="grow"
          placeholder="例如：副歌进，注意气息"
          :disabled="kind === 'beep'"
          @keyup.enter="add"
        />
        <button class="primary" :disabled="synthBusy" @click="add">加到 {{ fmt(position) }}</button>
      </div>

      <div style="display: flex; gap: 5px; flex-wrap: wrap">
        <button
          v-for="p in presets"
          :key="p"
          class="tiny ghost"
          :disabled="synthBusy"
          @click="draft = p"
        >
          {{ p }}
        </button>
      </div>

      <div class="field" v-if="voices.length > 0">
        <label style="width: 52px">语音</label>
        <select
          :value="voiceName"
          class="grow"
          @change="emit('patch', { voiceName: ($event.target as HTMLSelectElement).value })"
        >
          <option value="">系统默认</option>
          <option v-for="v in voices" :key="v.name" :value="v.name">
            {{ v.name }} · {{ v.culture }} {{ v.gender }}
          </option>
        </select>
        <label style="width: 44px">语速</label>
        <input
          type="number"
          min="-10"
          max="10"
          style="width: 62px"
          :value="voiceRate"
          @change="emit('patch', { voiceRate: Number(($event.target as HTMLInputElement).value) })"
        />
        <button class="tiny" :disabled="!draft.trim() || !ttsOk" @click="emit('preview', draft.trim())">
          试听
        </button>
      </div>

      <div v-if="sorted.length === 0" class="empty">
        还没有提示。把播放头移到需要的时刻，输入口令后点「加到」即可。
      </div>

      <div v-else style="display: flex; flex-direction: column; gap: 5px; max-height: 320px; overflow-y: auto">
        <div v-for="c in sorted" :key="c.id" class="cue-row" :class="{ off: !c.enabled }">
          <input
            type="checkbox"
            :checked="c.enabled"
            @change="emit('toggle', c.id)"
            :title="c.enabled ? '点击暂停这条提示' : '点击启用'"
          />
          <span class="t" @click="emit('seek', c.timeSec)" :title="'跳到 ' + fmt(c.timeSec)">{{
            fmt(c.timeSec)
          }}</span>
          <span class="txt" :title="c.text || '提示音'">
            <span v-if="c.kind === 'beep'" class="badge" style="margin-right: 5px">音</span>
            {{ c.text || '（纯提示音）' }}
          </span>
          <span style="display: flex; gap: 4px">
            <button class="tiny ghost" :disabled="!ttsOk" title="重新合成语音" @click="emit('synth', c.id)">合成</button>
            <button class="tiny danger" @click="emit('remove', c.id)">删</button>
          </span>
        </div>
      </div>

      <div class="hint">
        提示只出现在左声道耳返里。语音内容是离线用系统语音引擎合成的，现场没有网络也能用。
      </div>
    </div>
  </div>
</template>

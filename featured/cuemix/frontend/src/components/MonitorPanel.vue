<script setup lang="ts">
// 耳返母线面板：四路内容的独立开关与增益 + 节拍器设置。
// 「用户可选择是否开启某个功能」这条需求就落在这个面板上。
import { computed } from 'vue'
import type { Config } from '../types'

const props = defineProps<{
  cfg: Config
  micActive: boolean
  micError: string
  micLevel: number
  clickReady: boolean
  clickRel: string
  cueCount: number
  vocalReady: boolean
  inputCount: number
}>()

const emit = defineEmits<{
  (e: 'patch', v: Partial<Config>): void
  (e: 'mic-toggle'): void
  (e: 'rebuild-click'): void
  (e: 'refresh-mic-level'): void
}>()

const micBadge = computed(() => {
  if (props.cfg.enableMic && props.micActive) return { cls: 'ok', text: '实时返听中' }
  if (props.cfg.enableMic && props.micError) return { cls: 'bad', text: '启动失败' }
  return { cls: '', text: '未开启' }
})
</script>

<template>
  <div class="card">
    <header>
      <span class="idx">L</span>
      耳返母线（只送左声道）
      <span class="spacer" />
      <span class="badge left">{{ 4 }} 路素材</span>
    </header>

    <div class="content tight">
      <!-- 1. 用户人声（麦克风实时输入） -->
      <div class="toggle" :class="{ on: cfg.enableMic }">
        <input
          type="checkbox"
          :checked="cfg.enableMic"
          @change="emit('patch', { enableMic: ($event.target as HTMLInputElement).checked })"
        />
        <div class="label">
          <div class="t">① 用户人声（麦克风实时输入）</div>
          <div class="d">
            {{ inputCount }} 个输入设备可用 · 已关闭回声消除与降噪，保证返听真实
          </div>
        </div>
        <span class="badge" :class="micBadge.cls">{{ micBadge.text }}</span>
      </div>

      <div v-if="cfg.enableMic" style="padding-left: 10px; display: flex; flex-direction: column; gap: 6px">
        <div class="field">
          <label style="width: 42px">增益</label>
          <input
            type="range"
            min="0"
            max="2"
            step="0.01"
            :value="cfg.micGain"
            @input="emit('patch', { micGain: Number(($event.target as HTMLInputElement).value) })"
          />
          <span class="mono-val" style="width: 34px; text-align: right">{{ Math.round(cfg.micGain * 100) }}</span>
        </div>

        <div class="field">
          <label style="width: 42px">电平</label>
          <div class="meter" style="flex: 1">
            <i :style="{ width: Math.min(100, micLevel * 100) + '%', background: micLevel > 0.05 ? 'var(--left)' : 'var(--line)' }" />
          </div>
          <button class="tiny ghost" @click="emit('refresh-mic-level')">检测</button>
        </div>

        <div class="toggle" :class="{ on: cfg.micDirectOnly }" style="padding: 5px 8px">
          <input
            type="checkbox"
            :checked="cfg.micDirectOnly"
            @change="emit('patch', { micDirectOnly: ($event.target as HTMLInputElement).checked })"
          />
          <div class="label">
            <div class="t" style="font-size: 12px">低延迟直通（推荐）</div>
            <div class="d">关闭压缩处理，延迟最低；关闭后可开启三级压缩防爆音</div>
          </div>
        </div>

        <div v-if="micError" class="banner bad" style="font-size: 11.5px">
          <div>{{ micError }}</div>
        </div>

        <button class="tiny" @click="emit('mic-toggle')">
          {{ micActive ? '停用麦克风' : '启用麦克风' }}
        </button>
      </div>

      <!-- 2. 节拍器 -->
      <div class="toggle" :class="{ on: cfg.enableClick }">
        <input
          type="checkbox"
          :checked="cfg.enableClick"
          @change="emit('patch', { enableClick: ($event.target as HTMLInputElement).checked })"
        />
        <div class="label">
          <div class="t">② 节拍器</div>
          <div class="d">
            {{ cfg.bpm }} BPM · {{ cfg.beatsPerBar }}/4 ·
            {{ cfg.subdivision === 1 ? '四分音符' : cfg.subdivision === 2 ? '八分音符' : cfg.subdivision === 3 ? '三连音' : '十六分音符' }}
            <template v-if="cfg.accentFirst"> · 首拍重音</template>
          </div>
        </div>
        <span class="badge" :class="clickReady ? 'ok' : 'warn'">{{ clickReady ? '已生成' : '未生成' }}</span>
      </div>

      <div v-if="cfg.enableClick" style="padding-left: 10px; display: flex; flex-direction: column; gap: 8px">
        <div class="grid3">
          <div>
            <div class="section-title">BPM</div>
            <input
              type="number"
              min="20"
              max="400"
              :value="cfg.bpm"
              @change="emit('patch', { bpm: Number(($event.target as HTMLInputElement).value) })"
            />
          </div>
          <div>
            <div class="section-title">拍号</div>
            <select
              :value="cfg.beatsPerBar"
              @change="emit('patch', { beatsPerBar: Number(($event.target as HTMLSelectElement).value) })"
            >
              <option :value="2">2/4</option>
              <option :value="3">3/4</option>
              <option :value="4">4/4</option>
              <option :value="6">6/8</option>
              <option :value="8">8/8</option>
            </select>
          </div>
          <div>
            <div class="section-title">细分</div>
            <select
              :value="cfg.subdivision"
              @change="emit('patch', { subdivision: Number(($event.target as HTMLSelectElement).value) })"
            >
              <option :value="1">♩ 一拍一声</option>
              <option :value="2">♫ 八分</option>
              <option :value="3">♪³ 三连</option>
              <option :value="4">♬ 十六分</option>
            </select>
          </div>
        </div>

        <div class="field">
          <label style="width: 42px">音量</label>
          <input
            type="range"
            min="0"
            max="1.2"
            step="0.01"
            :value="cfg.clickGain"
            @input="emit('patch', { clickGain: Number(($event.target as HTMLInputElement).value) })"
          />
          <span class="mono-val" style="width: 34px; text-align: right">{{ Math.round(cfg.clickGain * 100) }}</span>
        </div>

        <div class="field">
          <label class="tiny" style="display: flex; gap: 5px; align-items: center; color: var(--text-dim)">
            <input
              type="checkbox"
              :checked="cfg.accentFirst"
              @change="emit('patch', { accentFirst: ($event.target as HTMLInputElement).checked })"
            />
            首拍重音
          </label>
          <span class="spacer" style="flex: 1" />
          <button class="tiny" @click="emit('rebuild-click')">重新生成节拍音轨</button>
        </div>
      </div>

      <!-- 3. 编导提示 -->
      <div class="toggle" :class="{ on: cfg.enableCue }">
        <input
          type="checkbox"
          :checked="cfg.enableCue"
          @change="emit('patch', { enableCue: ($event.target as HTMLInputElement).checked })"
        />
        <div class="label">
          <div class="t">③ 编导提示</div>
          <div class="d">按时间轴播报语音口令，只在左耳出现，观众听不到</div>
        </div>
        <span class="badge" :class="cueCount > 0 ? 'ok' : ''">{{ cueCount }} 条</span>
      </div>

      <div v-if="cfg.enableCue" style="padding-left: 10px">
        <div class="field">
          <label style="width: 42px">音量</label>
          <input
            type="range"
            min="0"
            max="1.5"
            step="0.01"
            :value="cfg.cueGain"
            @input="emit('patch', { cueGain: Number(($event.target as HTMLInputElement).value) })"
          />
          <span class="mono-val" style="width: 34px; text-align: right">{{ Math.round(cfg.cueGain * 100) }}</span>
        </div>
      </div>

      <!-- 4. 人声参考 -->
      <div class="toggle" :class="{ on: cfg.enableVocal }">
        <input
          type="checkbox"
          :checked="cfg.enableVocal"
          :disabled="!vocalReady"
          @change="emit('patch', { enableVocal: ($event.target as HTMLInputElement).checked })"
        />
        <div class="label">
          <div class="t">④ 人声参考轨</div>
          <div class="d">
            {{ vocalReady ? '使用剥离出的人声当返听参考（排练复盘）' : '需要先完成人声剥离' }}
          </div>
        </div>
        <span class="badge" :class="vocalReady ? 'ok' : 'warn'">{{ vocalReady ? '可用' : '不可用' }}</span>
      </div>

      <div v-if="cfg.enableVocal && vocalReady" style="padding-left: 10px">
        <div class="field">
          <label style="width: 42px">音量</label>
          <input
            type="range"
            min="0"
            max="1.5"
            step="0.01"
            :value="cfg.vocalMonitorGain"
            @input="emit('patch', { vocalMonitorGain: Number(($event.target as HTMLInputElement).value) })"
          />
          <span class="mono-val" style="width: 34px; text-align: right">
            {{ Math.round(cfg.vocalMonitorGain * 100) }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

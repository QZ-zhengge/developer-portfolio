<script setup lang="ts">
// 设置面板：输出路由、分离引擎挂载、外部工具、导出默认值。
import { computed, ref } from 'vue'
import type { AppInfo, Backend, Capabilities, Config } from '../types'

const props = defineProps<{
  cfg: Config
  caps: Capabilities | null
  info: AppInfo | null
  separationRunning: boolean
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'patch', v: Partial<Config>): void
  (e: 'persist'): void
  (e: 'detect-ffmpeg'): void
  (e: 'pick-file', field: 'ffmpegPath' | 'pythonPath'): void
  (e: 'refresh-caps'): void
  (e: 'open-data', sub: string): void
}>()

const tab = ref<'device' | 'engine' | 'tools' | 'about'>('device')

const availableBackends = computed<Backend[]>(() => props.caps?.backends ?? [])

const engineTip = computed(() => {
  const b = availableBackends.value.find((x) => x.id === props.cfg.engine)
  return b ? b.detail : '未选择'
})
</script>

<template>
  <div class="modal-mask" @click.self="emit('close')">
    <div class="modal">
      <header>
        设置
        <span class="spacer" style="flex: 1" />
        <button class="tiny ghost" @click="emit('close')">关闭</button>
      </header>

      <div style="display: flex; gap: 4px; padding: 10px 16px 0">
        <button class="tiny" :class="{ primary: tab === 'device' }" @click="tab = 'device'">输出路由</button>
        <button class="tiny" :class="{ primary: tab === 'engine' }" @click="tab = 'engine'">分离引擎</button>
        <button class="tiny" :class="{ primary: tab === 'tools' }" @click="tab = 'tools'">外部工具</button>
        <button class="tiny" :class="{ primary: tab === 'about' }" @click="tab = 'about'">关于与目录</button>
      </div>

      <div class="content">
        <!-- 输出路由 -->
        <template v-if="tab === 'device'">
          <div class="banner info">
            <div>
              <b>声道约定</b>
              左声道 = 耳返母线（人声 / 节拍器 / 编导提示 / 人声参考）；右声道 = 伴奏。
              每只耳朵收到的是单声道信号，这是耳返的标准做法。
            </div>
          </div>

          <div class="section-title">单声道设备降级策略</div>
          <select
            :value="cfg.monoPolicy"
            @change="
              emit('patch', { monoPolicy: ($event.target as HTMLSelectElement).value as Config['monoPolicy'] })
            "
          >
            <option value="instrumental">仅播放伴奏（默认，符合需求约定）</option>
            <option value="iem">仅播放耳返内容</option>
            <option value="downmix">耳返与伴奏下混成单声道</option>
          </select>
          <div class="hint">
            当检测到输出设备只有 1 个声道时，工具会弹出提醒并按这里的策略自动降级，避免把耳返信号错误地串进观众听到的伴奏里。
          </div>

          <div class="section-title">默认音量</div>
          <div class="grid2">
            <div class="field">
              <label style="width: 74px">总输出</label>
              <input
                type="range"
                min="0"
                max="1.5"
                step="0.01"
                :value="cfg.masterGain"
                @input="emit('patch', { masterGain: Number(($event.target as HTMLInputElement).value) })"
              />
            </div>
            <div class="field">
              <label style="width: 74px">伴奏</label>
              <input
                type="range"
                min="0"
                max="1.5"
                step="0.01"
                :value="cfg.instGain"
                @input="emit('patch', { instGain: Number(($event.target as HTMLInputElement).value) })"
              />
            </div>
          </div>
        </template>

        <!-- 分离引擎 -->
        <template v-else-if="tab === 'engine'">
          <div class="hint">
            内置引擎零依赖、离线可用；追求录音棚级质量时可以挂载 AI 后端。切换后对下一次分离生效。
          </div>

          <div style="display: flex; flex-direction: column; gap: 7px">
            <div
              v-for="b in availableBackends"
              :key="b.id"
              class="toggle"
              :class="{ on: cfg.engine === b.id }"
              @click="b.available && emit('patch', { engine: b.id })"
            >
              <input type="radio" :checked="cfg.engine === b.id" :disabled="!b.available" @change="emit('patch', { engine: b.id })" />
              <div class="label">
                <div class="t">
                  {{ b.name }}
                  <span class="badge" :class="b.available ? 'ok' : 'bad'" style="margin-left: 6px">
                    {{ b.available ? '可用' : '不可用' }}
                  </span>
                  <span class="badge" style="margin-left: 4px">{{ b.quality }}</span>
                </div>
                <div class="d">{{ b.detail }}</div>
              </div>
            </div>
          </div>

          <div class="section-title">内置引擎强度</div>
          <div class="field">
            <label style="width: 74px">剥离强度</label>
            <input
              type="range"
              min="0.5"
              max="1"
              step="0.01"
              :value="cfg.sepStrength"
              @input="emit('patch', { sepStrength: Number(($event.target as HTMLInputElement).value) })"
            />
            <span class="mono-val" style="width: 36px">{{ Math.round(cfg.sepStrength * 100) }}%</span>
          </div>
          <div class="hint">
            强度直接决定人声压制的最大深度（100% ≈ −45dB）。默认满值即可；调低只会让人声残留更明显，
            不会更好地保护伴奏。若满值仍能听到人声，说明该曲人声未居中（左右分轨录制），请改用下方 AI 引擎。
          </div>

          <template v-if="cfg.engine === 'demucs'">
            <div class="section-title">Demucs 配置</div>
            <div class="field">
              <label style="width: 74px">Python</label>
              <input
                class="grow"
                type="text"
                :value="cfg.pythonPath"
                placeholder="留空自动查找 python / py"
                @change="emit('patch', { pythonPath: ($event.target as HTMLInputElement).value })"
              />
              <button class="tiny" @click="emit('pick-file', 'pythonPath')">浏览</button>
            </div>
            <div class="field">
              <label style="width: 74px">模型</label>
              <select
                :value="cfg.demucsModel"
                @change="emit('patch', { demucsModel: ($event.target as HTMLSelectElement).value })"
              >
                <option value="htdemucs">htdemucs（默认，均衡）</option>
                <option value="htdemucs_ft">htdemucs_ft（微调，质量最高最慢）</option>
                <option value="mdx_extra">mdx_extra（人声干净）</option>
                <option value="hdemucs_mmi">hdemucs_mmi</option>
              </select>
            </div>
            <div class="hint">
              需要先执行 <code>pip install demucs</code>。首次分离会自动下载模型文件（约 80MB），之后可完全离线使用。
            </div>
          </template>

          <template v-if="cfg.engine === 'custom'">
            <div class="section-title">自定义命令</div>
            <input
              type="text"
              :value="cfg.customCmd"
              placeholder="mysplitter --in {in} --out {out} --name {name}"
              @change="emit('patch', { customCmd: ($event.target as HTMLInputElement).value })"
            />
            <div class="hint">
              支持占位符 {in} 输入文件、{out} 输出目录、{name} 曲名。程序会在 {out} 下寻找伴奏与人声两个
              WAV/MP3（文件名可为 no_vocals / accompaniment / instrumental 与 vocals）。
            </div>
          </template>

          <template v-if="cfg.engine === 'http'">
            <div class="section-title">远程分离服务</div>
            <input
              type="text"
              :value="cfg.httpEndpoint"
              placeholder="https://your-host/separate"
              @change="emit('patch', { httpEndpoint: ($event.target as HTMLInputElement).value })"
            />
            <div class="hint">
              约定：POST multipart/form-data，字段名 file；返回 JSON
              <code>{ "instrumental": "&lt;base64&gt;", "vocals": "&lt;base64&gt;" }</code>
              或 <code>{ "instrumental_url": "...", "vocals_url": "..." }</code>。
            </div>
          </template>

          <div class="hint">当前引擎：{{ cfg.engine }} —— {{ engineTip }}</div>
        </template>

        <!-- 外部工具 -->
        <template v-else-if="tab === 'tools'">
          <div class="section-title">ffmpeg（可选）</div>
          <div class="field">
            <span class="badge" :class="caps?.ffmpegOk ? 'ok' : 'warn'">
              {{ caps?.ffmpegOk ? '已就绪' : '未配置' }}
            </span>
            <input
              class="grow"
              type="text"
              :value="cfg.ffmpegPath"
              placeholder="C:\ffmpeg\bin\ffmpeg.exe"
              @change="emit('patch', { ffmpegPath: ($event.target as HTMLInputElement).value })"
            />
            <button class="tiny" @click="emit('pick-file', 'ffmpegPath')">浏览</button>
            <button class="tiny" @click="emit('detect-ffmpeg')">自动查找</button>
          </div>
          <div class="hint">
            内置解码器已覆盖 WAV / MP3 / FLAC / OGG，ncm 还能直接解出原始 MP3。
            ffmpeg 只在两种情况需要：导入 m4a/aac/wma/ape 等格式，以及把成品转成 MP3。
          </div>

          <div class="section-title">系统语音引擎（SAPI）</div>
          <div class="field">
            <span class="badge" :class="caps?.ttsOk ? 'ok' : 'bad'">
              {{ caps?.ttsOk ? '可用' : '不可用' }}
            </span>
            <span class="hint">
              已安装 {{ caps?.voices?.length ?? 0 }} 个语音
              <template v-if="caps?.voices?.length">
                · 中文语音：{{ caps.voices.filter((v) => v.culture.startsWith('zh')).length }} 个
              </template>
            </span>
          </div>

          <div class="section-title">能力检测</div>
          <button class="tiny" @click="emit('refresh-caps')">重新检测全部能力</button>
        </template>

        <!-- 关于 -->
        <template v-else>
          <dl class="kv">
            <dt>版本</dt>
            <dd>{{ info?.version }}</dd>
            <dt>数据目录</dt>
            <dd>{{ info?.dataDir }}</dd>
            <dt>工作音频</dt>
            <dd>{{ info?.mediaDir }}</dd>
            <dt>导出成品</dt>
            <dd>{{ info?.outputDir }}</dd>
            <dt>工程文件</dt>
            <dd>{{ info?.projectsDir }}</dd>
            <dt>配置文件</dt>
            <dd>{{ info?.configFile }}</dd>
            <dt>程序位置</dt>
            <dd>{{ info?.exePath }}</dd>
          </dl>

          <div v-if="info?.fallback" class="banner warn">
            <div>
              <b>数据目录已自动迁移</b>
              程序所在目录不可写（{{ info.rootCause }}），已改用用户目录。把 exe 放到有写权限的文件夹（例如
              D:\CueMix）即可恢复「同目录创建文件夹」的行为。
            </div>
          </div>

          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button class="tiny" @click="emit('open-data', 'root')">打开数据目录</button>
            <button class="tiny" @click="emit('open-data', 'media')">打开 media</button>
            <button class="tiny" @click="emit('open-data', 'output')">打开 output</button>
            <button class="tiny" @click="emit('open-data', 'projects')">打开 projects</button>
          </div>
        </template>
      </div>

      <footer>
        <span class="hint" style="flex: 1">设置改动会自动保存到 config.json</span>
        <button @click="emit('close')">完成</button>
      </footer>
    </div>
  </div>
</template>

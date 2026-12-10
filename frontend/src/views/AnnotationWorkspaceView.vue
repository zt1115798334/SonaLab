<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">ANNOTATION WORKSPACE · STAGE 03</div>
      <h1>标注工作台</h1>
      <p>选择音频，播放并查看分声道波形。下一步将接入可重叠声音事件轨道。</p>
    </div>
    <el-tag type="success" effect="plain">波形预览</el-tag>
  </div>

  <section class="workspace-panel">
    <div class="workspace-toolbar">
      <div class="file-picker">
        <span class="field-label">当前音频</span>
        <el-select v-model="selectedId" placeholder="选择音频文件" filterable :loading="filesLoading" style="width: min(420px, 100%)">
          <el-option
            v-for="file in files"
            :key="file.id"
            :label="file.original_filename"
            :value="file.id"
          >
            <div class="option-row">
              <span>{{ file.original_filename }}</span>
              <small>{{ formatDuration(file.duration_seconds) }}</small>
            </div>
          </el-option>
        </el-select>
      </div>
      <div v-if="selectedFile" class="audio-metadata">
        <span>{{ selectedFile.file_format.toUpperCase() }}</span>
        <span>{{ selectedFile.sample_rate ? formatRate(selectedFile.sample_rate) : '采样率未知' }}</span>
        <span>{{ selectedFile.channels || '—' }} 声道</span>
      </div>
    </div>

    <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon :closable="false" />
    <div v-if="!filesLoading && files.length === 0" class="empty-workspace">
      <div class="empty-symbol">♫</div>
      <h3>音频库还是空的</h3>
      <p>先导入一段 WAV、MP3 或 FLAC 音频，再回来进行试听和波形查看。</p>
      <el-button type="primary" @click="$router.push('/audio')">前往音频库</el-button>
    </div>
    <div v-else-if="!selectedId" class="empty-workspace compact">
      <div class="empty-symbol">⌁</div>
      <h3>选择一段音频开始</h3>
      <p>波形数据会按需从后端生成并缓存。</p>
    </div>

    <template v-else>
      <div class="waveform-card">
        <div class="section-bar">
          <div>
            <strong>音频波形</strong>
            <span class="section-hint">每个时间桶显示最小值与最大值</span>
          </div>
          <div class="waveform-actions">
            <el-button size="small" :disabled="!waveform || waveformLoading" @click="loadWaveform">重新加载</el-button>
            <span class="duration-chip">{{ formatDuration(waveform?.duration_seconds || selectedFile?.duration_seconds || 0) }}</span>
          </div>
        </div>

        <div v-loading="waveformLoading" class="waveform-stage">
          <div v-if="waveform && waveformBars.length" class="waveform-scroll">
            <svg
              class="waveform-svg"
              viewBox="0 0 1000 180"
              preserveAspectRatio="none"
              role="img"
              aria-label="音频振幅波形，点击波形可跳转播放位置"
              @click="seekFromWaveform"
            >
              <line x1="0" y1="45" x2="1000" y2="45" class="center-line" />
              <line x1="0" y1="135" x2="1000" y2="135" class="center-line" />
              <line
                v-for="bar in waveformBars"
                :key="bar.key"
                :x1="bar.x"
                :x2="bar.x"
                :y1="bar.y1"
                :y2="bar.y2"
                class="waveform-bar"
              />
              <line
                :x1="playheadX"
                :x2="playheadX"
                y1="5"
                y2="175"
                class="playhead-line"
              />
            </svg>
            <div class="waveform-scale"><span>00:00</span><span>{{ formatDuration((waveform?.duration_seconds || 0) / 2) }}</span><span>{{ formatDuration(waveform?.duration_seconds || 0) }}</span></div>
          </div>
          <div v-else-if="!waveformLoading" class="waveform-empty">当前音频没有可显示的波形数据。</div>
        </div>
        <div class="channel-legend" v-if="waveform">
          <span v-for="channel in waveform.channels_data" :key="channel.channel">
            <i></i>声道 {{ channel.channel + 1 }}
          </span>
          <span class="click-hint">点击波形可定位播放</span>
        </div>
      </div>

      <div class="player-panel">
        <audio
          ref="audioElement"
          class="native-audio"
          controls
          preload="metadata"
          :src="selectedFile ? getAudioContentUrl(selectedFile.id) : undefined"
          @timeupdate="syncPlayhead"
          @loadedmetadata="syncPlayhead"
          @durationchange="syncPlayhead"
        />
        <div class="player-time">
          <span>{{ formatClock(currentTime) }}</span>
          <span>{{ formatClock(playerDuration) }}</span>
        </div>
      </div>
    </template>
  </section>

  <section class="future-panel">
    <div class="future-header">
      <div><strong>声音事件轨道</strong><el-tag size="small" effect="plain">下一步开发</el-tag></div>
      <p>标注将以独立事件保存。婴儿哭声、成人说话、电视声等事件允许在同一时间段重叠。</p>
    </div>
    <div class="track-placeholder">
      <div class="track-ruler"><span>00:00</span><span>时间轴</span><span>音频结束</span></div>
      <div class="track-empty"><span class="track-plus">＋</span><span>波形与播放器基础已接入，下一步实现事件列表、创建和编辑。</span></div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getAudioContentUrl,
  getAudioFiles,
  getAudioWaveform,
  type AudioFile,
  type Waveform,
} from '../api/client'

type WaveformBar = { key: string; x: number; y1: number; y2: number }

const files = ref<AudioFile[]>([])
const filesLoading = ref(false)
const selectedId = ref<number>()
const waveform = ref<Waveform>()
const waveformLoading = ref(false)
const errorMessage = ref('')
const audioElement = ref<HTMLAudioElement>()
const currentTime = ref(0)
const playerDuration = ref(0)

const selectedFile = computed(() => files.value.find(file => file.id === selectedId.value))
const waveformBars = computed<WaveformBar[]>(() => {
  if (!waveform.value) return []
  const result: WaveformBar[] = []
  const channelCount = waveform.value.channels_data.length
  const bandHeight = 82 / Math.max(channelCount, 1)
  const topPadding = 4
  waveform.value.channels_data.forEach((channel, channelIndex) => {
    const center = topPadding + bandHeight * (channelIndex + 0.5)
    const scale = bandHeight * 0.46
    channel.min.forEach((minimum, index) => {
      const maximum = channel.max[index] ?? minimum
      result.push({
        key: `${channel.channel}-${index}`,
        x: (index / Math.max(channel.min.length - 1, 1)) * 1000,
        y1: center - maximum * scale,
        y2: center - minimum * scale,
      })
    })
  })
  return result
})
const playheadX = computed(() => {
  const duration = playerDuration.value || waveform.value?.duration_seconds || 0
  if (!duration) return 0
  return Math.min(1000, Math.max(0, currentTime.value / duration * 1000))
})

async function loadFiles() {
  filesLoading.value = true
  try {
    files.value = await getAudioFiles()
    if (files.value.length && !selectedId.value) selectedId.value = files.value[0].id
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '加载音频列表失败')
  } finally {
    filesLoading.value = false
  }
}

async function loadWaveform() {
  if (!selectedId.value) return
  waveformLoading.value = true
  errorMessage.value = ''
  waveform.value = undefined
  currentTime.value = 0
  playerDuration.value = selectedFile.value?.duration_seconds || 0
  if (audioElement.value) audioElement.value.currentTime = 0
  try {
    waveform.value = await getAudioWaveform(selectedId.value, 2000)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '波形加载失败'
  } finally {
    waveformLoading.value = false
  }
}

function syncPlayhead() {
  if (!audioElement.value) return
  currentTime.value = audioElement.value.currentTime
  if (Number.isFinite(audioElement.value.duration)) playerDuration.value = audioElement.value.duration
}

function seekFromWaveform(event: MouseEvent) {
  const svg = event.currentTarget as SVGSVGElement
  const bounds = svg.getBoundingClientRect()
  if (!bounds.width || !audioElement.value) return
  const ratio = Math.min(1, Math.max(0, (event.clientX - bounds.left) / bounds.width))
  const duration = playerDuration.value || waveform.value?.duration_seconds || 0
  if (!duration) return
  audioElement.value.currentTime = ratio * duration
  syncPlayhead()
}

function formatDuration(seconds: number) {
  if (!Number.isFinite(seconds) || seconds <= 0) return '0秒'
  const total = Math.floor(seconds)
  const minutes = Math.floor(total / 60)
  const remainder = total % 60
  return minutes ? `${minutes}分${String(remainder).padStart(2, '0')}秒` : `${remainder}秒`
}

function formatClock(seconds: number) {
  const safe = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0
  return `${String(Math.floor(safe / 60)).padStart(2, '0')}:${String(safe % 60).padStart(2, '0')}`
}

function formatRate(rate: number) {
  return rate >= 1000 ? `${(rate / 1000).toFixed(rate % 1000 ? 1 : 0)} kHz` : `${rate} Hz`
}

watch(selectedId, () => {
  void loadWaveform()
})

onMounted(loadFiles)
</script>

<style scoped>
.workspace-panel, .future-panel { background: #fff; border: 1px solid #edf0f4; border-radius: 12px; padding: 22px; }
.workspace-toolbar { display: flex; justify-content: space-between; align-items: end; gap: 20px; padding-bottom: 20px; border-bottom: 1px solid #edf0f4; }
.file-picker { display: flex; flex-direction: column; gap: 8px; min-width: 280px; }
.field-label { color: #64748b; font-size: 12px; font-weight: 600; }
.option-row { display: flex; justify-content: space-between; gap: 18px; }
.option-row small { color: #98a2b3; }
.audio-metadata { display: flex; gap: 8px; flex-wrap: wrap; }
.audio-metadata span, .duration-chip { padding: 5px 9px; border-radius: 6px; background: #f4f6fa; color: #657184; font-size: 11px; }
.waveform-card { margin-top: 20px; border: 1px solid #edf0f4; border-radius: 9px; padding: 16px; }
.section-bar, .section-bar > div:first-child { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.section-bar strong, .future-header strong { font-size: 13px; color: #273449; }
.section-hint { font-size: 11px; color: #9aa4b2; }
.waveform-actions { display: flex; align-items: center; gap: 10px; }
.waveform-stage { min-height: 205px; margin-top: 12px; background: #fafbfe; border: 1px solid #f0f2f6; border-radius: 8px; }
.waveform-scroll { padding: 12px 12px 4px; }
.waveform-svg { width: 100%; height: 180px; display: block; cursor: crosshair; }
.center-line { stroke: #e7ebf2; stroke-width: 1; stroke-dasharray: 4 5; }
.waveform-bar { stroke: #6879db; stroke-width: .85; stroke-linecap: round; opacity: .86; }
.playhead-line { stroke: #e45e68; stroke-width: 1.5; pointer-events: none; }
.waveform-scale { display: flex; justify-content: space-between; color: #a0a9b7; font-size: 10px; padding: 4px 0 2px; }
.channel-legend { display: flex; align-items: center; gap: 16px; margin-top: 11px; color: #748094; font-size: 11px; }
.channel-legend span { display: inline-flex; align-items: center; gap: 6px; }
.channel-legend i { width: 7px; height: 7px; border-radius: 50%; background: #6879db; }
.channel-legend .click-hint { margin-left: auto; color: #a0a9b7; }
.waveform-empty { min-height: 205px; display: grid; place-items: center; color: #9aa4b2; font-size: 12px; }
.player-panel { margin-top: 18px; padding: 15px 16px; border: 1px solid #edf0f4; border-radius: 9px; background: #fcfcfe; }
.native-audio { width: 100%; height: 38px; }
.player-time { display: flex; justify-content: space-between; color: #788397; font-size: 11px; margin-top: 6px; font-variant-numeric: tabular-nums; }
.empty-workspace { padding: 58px 20px; text-align: center; }
.empty-workspace.compact { padding: 46px 20px; }
.empty-symbol { font-size: 38px; color: #7b89df; }
.empty-workspace h3 { font-size: 15px; margin: 12px 0 7px; }
.empty-workspace p { font-size: 12px; color: #8b95a4; margin: 0 0 18px; }
.future-panel { margin-top: 17px; }
.future-header > div { display: flex; align-items: center; gap: 10px; }
.future-header p { color: #8993a2; font-size: 12px; margin: 8px 0 16px; }
.track-placeholder { border: 1px dashed #dce2ec; border-radius: 8px; padding: 12px; background: #fcfdff; }
.track-ruler { display: flex; justify-content: space-between; color: #9aa4b2; font-size: 10px; padding-bottom: 10px; border-bottom: 1px solid #e9edf3; }
.track-empty { min-height: 66px; display: flex; align-items: center; gap: 10px; color: #a0a9b7; font-size: 12px; }
.track-plus { width: 25px; height: 25px; display: grid; place-items: center; border-radius: 6px; background: #f0f2ff; color: #6577d6; font-size: 17px; }
@media (max-width: 1100px) { .workspace-toolbar { align-items: flex-start; flex-direction: column; } .file-picker { width: 100%; } .file-picker :deep(.el-select) { width: 100% !important; } .section-bar { align-items: flex-start; flex-direction: column; } }
</style>

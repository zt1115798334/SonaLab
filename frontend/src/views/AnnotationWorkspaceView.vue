<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">ANNOTATION WORKSPACE · STAGE 03</div>
      <h1>标注工作台</h1>
      <p>播放音频、查看分声道波形，并在时间轴上创建和管理可重叠的声音事件。</p>
    </div>
    <el-tag type="success" effect="plain">事件标注</el-tag>
  </div>

  <section class="workspace-panel">
    <div class="workspace-toolbar">
      <div class="file-picker">
        <span class="field-label">当前音频</span>
        <el-select v-model="selectedId" placeholder="选择音频文件" filterable :loading="filesLoading" style="width: min(420px, 100%)">
          <el-option v-for="file in files" :key="file.id" :label="file.original_filename" :value="file.id">
            <div class="option-row"><span>{{ file.original_filename }}</span><small>{{ formatDuration(file.duration_seconds) }}</small></div>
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
      <p>先导入一段 WAV、MP3 或 FLAC 音频，再回来进行试听和标注。</p>
      <el-button type="primary" @click="$router.push('/audio')">前往音频库</el-button>
    </div>
    <div v-else-if="!selectedId" class="empty-workspace compact">
      <div class="empty-symbol">⌁</div>
      <h3>选择一段音频开始</h3>
      <p>波形和标注事件会按需从后端加载。</p>
    </div>

    <template v-else>
      <div class="waveform-card">
        <div class="section-bar">
          <div><strong>音频波形</strong><span class="section-hint">每个时间桶显示最小值与最大值</span></div>
          <div class="waveform-actions">
            <el-button size="small" :disabled="waveformLoading" @click="loadWorkspace">重新加载</el-button>
            <span class="duration-chip">{{ formatDuration(duration) }}</span>
          </div>
        </div>
        <div v-loading="waveformLoading" class="waveform-stage">
          <div v-if="waveform && waveformBars.length" class="waveform-scroll">
            <svg class="waveform-svg" viewBox="0 0 1000 180" preserveAspectRatio="none"
              role="img" aria-label="音频振幅波形，点击波形可跳转播放位置" @click="seekFromWaveform">
              <line x1="0" y1="45" x2="1000" y2="45" class="center-line" />
              <line x1="0" y1="135" x2="1000" y2="135" class="center-line" />
              <line v-for="bar in waveformBars" :key="bar.key" :x1="bar.x" :x2="bar.x" :y1="bar.y1" :y2="bar.y2" class="waveform-bar" />
              <line :x1="playheadX" :x2="playheadX" y1="5" y2="175" class="playhead-line" />
            </svg>
            <div class="waveform-scale"><span>00:00</span><span>{{ formatClock(duration / 2) }}</span><span>{{ formatClock(duration) }}</span></div>
          </div>
          <div v-else-if="!waveformLoading" class="waveform-empty">当前音频没有可显示的波形数据。</div>
        </div>
        <div v-if="waveform" class="channel-legend">
          <span v-for="channel in waveform.channels_data" :key="channel.channel"><i></i>声道 {{ channel.channel + 1 }}</span>
          <span class="click-hint">点击波形可定位播放</span>
        </div>
      </div>

      <div class="player-panel">
        <audio :key="selectedId" ref="audioElement" class="native-audio" controls preload="metadata"
          :src="selectedFile ? getAudioContentUrl(selectedFile.id) : undefined"
          @timeupdate="syncPlayhead" @loadedmetadata="syncPlayhead" @durationchange="syncPlayhead" />
        <div class="player-time"><span>{{ formatClock(currentTime) }}</span><span>{{ formatClock(duration) }}</span></div>
      </div>

      <div class="annotation-toolbar">
        <div><strong>标注事件</strong><span>{{ annotations.length }} 个独立事件</span></div>
        <el-button type="primary" size="small" :disabled="!duration" @click="createAtPlayhead">＋ 新建事件</el-button>
      </div>
      <AnnotationTimeline
        :events="annotations"
        :duration="duration"
        :current-time="currentTime"
        @create="openCreateDialog"
        @edit="openEditDialog"
        @remove="removeAnnotation"
        @resize="resizeAnnotation"
        @seek="seekTo"
      />
      <div v-if="annotationsLoading" class="loading-note">正在加载标注事件…</div>
      <div v-if="annotationsError" class="inline-error">{{ annotationsError }}</div>
    </template>
  </section>

  <AnnotationEventDialog
    v-model="dialogVisible"
    :duration="duration"
    :initial-event="editingEvent"
    :initial-range="dialogRange"
    :saving="saving"
    @save="saveAnnotation"
  />
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import AnnotationEventDialog from '../components/AnnotationEventDialog.vue'
import AnnotationTimeline from '../components/AnnotationTimeline.vue'
import {
  createAnnotation,
  deleteAnnotation,
  getAudioContentUrl,
  getAudioFiles,
  getAudioWaveform,
  getAnnotations,
  updateAnnotation,
  type AnnotationEvent,
  type AnnotationPayload,
  type AudioFile,
  type Waveform,
} from '../api/client'

type WaveformBar = { key: string; x: number; y1: number; y2: number }

const files = ref<AudioFile[]>([])
const filesLoading = ref(false)
const selectedId = ref<number>()
const waveform = ref<Waveform>()
const waveformLoading = ref(false)
const annotations = ref<AnnotationEvent[]>([])
const annotationsLoading = ref(false)
const annotationsError = ref('')
const errorMessage = ref('')
const audioElement = ref<HTMLAudioElement>()
const currentTime = ref(0)
const playerDuration = ref(0)
const dialogVisible = ref(false)
const editingEvent = ref<AnnotationEvent | null>(null)
const dialogRange = ref<[number, number] | null>(null)
const saving = ref(false)
let loadSequence = 0

const selectedFile = computed(() => files.value.find(file => file.id === selectedId.value))
const duration = computed(() => playerDuration.value || waveform.value?.duration_seconds || selectedFile.value?.duration_seconds || 0)
const waveformBars = computed<WaveformBar[]>(() => {
  if (!waveform.value) return []
  const result: WaveformBar[] = []
  const channelCount = waveform.value.channels_data.length
  const bandHeight = 82 / Math.max(channelCount, 1)
  waveform.value.channels_data.forEach((channel, channelIndex) => {
    const center = 4 + bandHeight * (channelIndex + 0.5)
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
const playheadX = computed(() => duration.value > 0 ? Math.min(1000, Math.max(0, currentTime.value / duration.value * 1000)) : 0)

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

async function loadWorkspace() {
  const audioId = selectedId.value
  if (!audioId) return
  const sequence = ++loadSequence
  waveformLoading.value = true
  annotationsLoading.value = true
  errorMessage.value = ''
  annotationsError.value = ''
  waveform.value = undefined
  annotations.value = []
  currentTime.value = 0
  playerDuration.value = selectedFile.value?.duration_seconds || 0
  if (audioElement.value) audioElement.value.currentTime = 0

  const [waveResult, annotationResult] = await Promise.allSettled([
    getAudioWaveform(audioId, 2000),
    getAnnotations(audioId),
  ])
  if (sequence !== loadSequence || selectedId.value !== audioId) return
  if (waveResult.status === 'fulfilled') waveform.value = waveResult.value
  else errorMessage.value = waveResult.reason instanceof Error ? waveResult.reason.message : '波形加载失败'
  if (annotationResult.status === 'fulfilled') annotations.value = annotationResult.value
  else annotationsError.value = annotationResult.reason instanceof Error ? annotationResult.reason.message : '标注事件加载失败'
  waveformLoading.value = false
  annotationsLoading.value = false
}

function syncPlayhead() {
  if (!audioElement.value) return
  currentTime.value = audioElement.value.currentTime
  if (Number.isFinite(audioElement.value.duration)) playerDuration.value = audioElement.value.duration
}

function seekTo(seconds: number) {
  if (!audioElement.value) return
  audioElement.value.currentTime = Math.max(0, Math.min(duration.value, seconds))
  syncPlayhead()
}

function seekFromWaveform(event: MouseEvent) {
  const svg = event.currentTarget as SVGSVGElement
  const bounds = svg.getBoundingClientRect()
  if (!bounds.width || !duration.value) return
  seekTo((event.clientX - bounds.left) / bounds.width * duration.value)
}

function createAtPlayhead() {
  const start = Math.min(currentTime.value, Math.max(0, duration.value - 0.1))
  const end = Math.min(duration.value, start + Math.min(2, Math.max(0.1, duration.value - start)))
  openCreateDialog(Number(start.toFixed(3)), Number(end.toFixed(3)))
}

function openCreateDialog(start: number, end: number) {
  editingEvent.value = null
  dialogRange.value = [start, end]
  dialogVisible.value = true
}

function openEditDialog(event: AnnotationEvent) {
  editingEvent.value = event
  dialogRange.value = null
  dialogVisible.value = true
}

async function saveAnnotation(payload: AnnotationPayload) {
  if (!selectedId.value) return
  saving.value = true
  try {
    if (editingEvent.value) {
      const updated = await updateAnnotation(editingEvent.value.id, payload)
      annotations.value = annotations.value.map(item => item.id === updated.id ? updated : item)
      ElMessage.success('标注事件已更新')
    } else {
      const created = await createAnnotation(selectedId.value, payload)
      annotations.value = [...annotations.value, created].sort((a, b) =>
        a.start_seconds - b.start_seconds || a.end_seconds - b.end_seconds || a.id - b.id,
      )
      ElMessage.success('标注事件已创建')
    }
    dialogVisible.value = false
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存标注事件失败')
  } finally {
    saving.value = false
  }
}

async function resizeAnnotation(event: AnnotationEvent, startSeconds: number, endSeconds: number) {
  try {
    const updated = await updateAnnotation(event.id, {
      start_seconds: startSeconds,
      end_seconds: endSeconds,
    })
    annotations.value = annotations.value.map(item => item.id === updated.id ? updated : item)
    ElMessage.success('事件时间范围已更新')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '调整事件时间失败')
  }
}

async function removeAnnotation(event: AnnotationEvent) {
  try {
    await ElMessageBox.confirm(`确定删除“${event.label}”这个标注事件吗？此操作不可撤销。`, '删除标注事件', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  try {
    await deleteAnnotation(event.id)
    annotations.value = annotations.value.filter(item => item.id !== event.id)
    ElMessage.success('标注事件已删除')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除标注事件失败')
  }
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
  const minutes = Math.floor(safe / 60)
  const remainder = safe % 60
  return `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`
}

function formatRate(rate: number) {
  return rate >= 1000 ? `${(rate / 1000).toFixed(rate % 1000 ? 1 : 0)} kHz` : `${rate} Hz`
}

watch(selectedId, () => {
  void loadWorkspace()
})

onMounted(loadFiles)
</script>

<style scoped>
.workspace-panel { background: #fff; border: 1px solid #edf0f4; border-radius: 12px; padding: 22px; }
.workspace-toolbar { display: flex; justify-content: space-between; align-items: end; gap: 20px; padding-bottom: 20px; border-bottom: 1px solid #edf0f4; }
.file-picker { display: flex; flex-direction: column; gap: 8px; min-width: 280px; }
.field-label { color: #64748b; font-size: 12px; font-weight: 600; }
.option-row { display: flex; justify-content: space-between; gap: 18px; }
.option-row small { color: #98a2b3; }
.audio-metadata { display: flex; gap: 8px; flex-wrap: wrap; }
.audio-metadata span, .duration-chip { padding: 5px 9px; border-radius: 6px; background: #f4f6fa; color: #657184; font-size: 11px; }
.waveform-card { margin-top: 20px; border: 1px solid #edf0f4; border-radius: 9px; padding: 16px; }
.section-bar, .section-bar > div:first-child { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.section-bar strong { font-size: 13px; color: #273449; }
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
.annotation-toolbar { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 22px; }
.annotation-toolbar > div { display: flex; align-items: center; gap: 10px; }
.annotation-toolbar strong { color: #273449; font-size: 13px; }
.annotation-toolbar span, .loading-note { color: #929cac; font-size: 11px; }
.loading-note { margin-top: 10px; text-align: center; }
.inline-error { margin-top: 10px; color: #d34d56; font-size: 12px; }
.empty-workspace { padding: 58px 20px; text-align: center; }
.empty-workspace.compact { padding: 46px 20px; }
.empty-symbol { font-size: 38px; color: #7b89df; }
.empty-workspace h3 { font-size: 15px; margin: 12px 0 7px; }
.empty-workspace p { font-size: 12px; color: #8b95a4; margin: 0 0 18px; }
@media (max-width: 1100px) { .workspace-toolbar { align-items: flex-start; flex-direction: column; } .file-picker { width: 100%; } .file-picker :deep(.el-select) { width: 100% !important; } .section-bar { align-items: flex-start; flex-direction: column; } }
</style>

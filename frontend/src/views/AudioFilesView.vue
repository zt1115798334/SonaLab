<template>
  <div class="page-heading">
    <div>
      <div class="eyebrow">AUDIO LIBRARY</div>
      <h1>音频文件</h1>
      <p>导入并管理原始音频。当前支持 WAV、MP3、FLAC，单文件默认最大 500 MB。</p>
    </div>
    <div class="heading-actions">
      <input ref="fileInput" class="file-input" type="file" accept=".wav,.mp3,.flac,audio/wav,audio/mpeg,audio/flac" multiple @change="handleFileChange" />
      <el-button type="primary" :loading="uploading" @click="chooseFiles">导入音频</el-button>
    </div>
  </div>

  <div class="content-card audio-library-card">
    <div class="audio-toolbar">
      <div class="card-title">音频库 <el-tag>{{ files.length }} 个文件</el-tag></div>
      <div class="audio-tools">
        <el-input v-model="searchText" clearable placeholder="搜索文件名" style="width: 230px" @keyup.enter="loadFiles" @clear="loadFiles" />
        <el-button @click="loadFiles">搜索</el-button>
        <el-button text @click="loadFiles">刷新</el-button>
      </div>
    </div>

    <el-alert v-if="uploadErrors.length" type="warning" :closable="true" show-icon class="upload-alert" @close="uploadErrors = []">
      <template #title>部分文件未能导入</template>
      <div v-for="item in uploadErrors" :key="item.name">{{ item.name }}：{{ item.message }}</div>
    </el-alert>

    <el-table v-loading="loading" :data="files" row-key="id" empty-text="还没有音频文件，点击右上角「导入音频」开始添加。">
      <el-table-column label="文件名称" min-width="190">
        <template #default="{ row }">
          <div class="audio-name">{{ row.original_filename }}</div>
          <div class="audio-sub">SHA-256：{{ row.sha256.slice(0, 12) }}…</div>
        </template>
      </el-table-column>
      <el-table-column label="格式" width="85">
        <template #default="{ row }"><el-tag effect="plain">{{ row.file_format.toUpperCase() }}</el-tag></template>
      </el-table-column>
      <el-table-column label="时长" width="100">
        <template #default="{ row }">{{ formatDuration(row.duration_seconds) }}</template>
      </el-table-column>
      <el-table-column label="音频参数" min-width="135">
        <template #default="{ row }">{{ row.sample_rate ? formatRate(row.sample_rate) : '—' }} / {{ row.channels ? row.channels + ' 声道' : '—' }}</template>
      </el-table-column>
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ formatSize(row.size_bytes) }}</template>
      </el-table-column>
      <el-table-column label="试听" min-width="220">
        <template #default="{ row }"><audio class="audio-player" controls preload="none" :src="getAudioContentUrl(row.id)"></audio></template>
      </el-table-column>
      <el-table-column label="导入时间" width="170">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="85" fixed="right">
        <template #default="{ row }"><el-button type="danger" text @click="removeFile(row.id, row.original_filename)">删除</el-button></template>
      </el-table-column>
    </el-table>
  </div>
  <div class="audio-footnote">原始音频保存在本地 storage/raw 目录；文件实体不会上传到 GitHub。波形编辑和重叠事件标注将在阶段 03 实现。</div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  deleteAudioFile,
  getAudioContentUrl,
  getAudioFiles,
  uploadAudioFile,
  type AudioFile,
} from '../api/client'

const files = ref<AudioFile[]>([])
const loading = ref(false)
const uploading = ref(false)
const searchText = ref('')
const fileInput = ref<HTMLInputElement>()
const uploadErrors = ref<{ name: string; message: string }[]>([])

function chooseFiles() {
  fileInput.value?.click()
}

async function loadFiles() {
  loading.value = true
  try {
    files.value = await getAudioFiles(searchText.value.trim())
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '加载音频列表失败')
  } finally {
    loading.value = false
  }
}

async function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const selected = Array.from(input.files || [])
  if (!selected.length) return

  uploading.value = true
  uploadErrors.value = []
  let successCount = 0
  try {
    for (const file of selected) {
      try {
        await uploadAudioFile(file)
        successCount += 1
      } catch (error) {
        uploadErrors.value.push({
          name: file.name,
          message: error instanceof Error ? error.message : '上传失败',
        })
      }
    }
    if (successCount) ElMessage.success(`成功导入 ${successCount} 个音频文件`)
    await loadFiles()
  } finally {
    uploading.value = false
    input.value = ''
  }
}

async function removeFile(id: number, name: string) {
  try {
    await ElMessageBox.confirm(`确定删除「${name}」及其本地原始文件吗？此操作不可撤销。`, '删除音频', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await deleteAudioFile(id)
    ElMessage.success('音频文件已删除')
    await loadFiles()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error(error instanceof Error ? error.message : '删除失败')
    }
  }
}

function formatDuration(seconds: number) {
  const total = Math.floor(seconds)
  const minutes = Math.floor(total / 60)
  const remainder = total % 60
  return minutes ? `${minutes}分${String(remainder).padStart(2, '0')}秒` : `${remainder}秒`
}

function formatRate(rate: number) {
  return rate >= 1000 ? `${(rate / 1000).toFixed(rate % 1000 ? 1 : 0)} kHz` : `${rate} Hz`
}

function formatSize(bytes: number) {
  if (bytes >= 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  return `${(bytes / 1024).toFixed(0)} KB`
}

function formatDate(value: string) {
  return new Date(value).toLocaleString()
}

onMounted(loadFiles)
</script>

<style scoped>
.heading-actions { display: flex; gap: 10px; }
.file-input { display: none; }
.audio-library-card { padding: 20px 20px 8px; }
.audio-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.audio-toolbar .card-title { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
.audio-tools { display: flex; align-items: center; gap: 8px; margin-bottom: 16px; }
.audio-name { color: #263247; font-weight: 600; overflow-wrap: anywhere; }
.audio-sub { color: #a0a9b7; font-size: 10px; margin-top: 5px; }
.audio-player { width: 205px; height: 34px; }
.upload-alert { margin-bottom: 16px; }
.audio-footnote { color: #98a2b3; font-size: 12px; margin: 14px 2px; }
@media (max-width: 1100px) {
  .audio-toolbar { align-items: flex-start; flex-direction: column; }
  .audio-tools { width: 100%; }
}
</style>

<template>
  <el-dialog
    :model-value="modelValue"
    :title="initialEvent ? '编辑声音事件' : '创建声音事件'"
    width="min(560px, 92vw)"
    destroy-on-close
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form label-position="top" @submit.prevent="save">
      <el-form-item label="事件标签" required>
        <el-input v-model="form.label" maxlength="120" show-word-limit placeholder="例如：婴儿哭声、成人说话、电视声" />
      </el-form-item>
      <div class="time-fields">
        <el-form-item label="开始时间（秒）" required>
          <el-input-number v-model="form.start_seconds" :min="0" :max="duration" :precision="3" :step="0.1" controls-position="right" />
        </el-form-item>
        <el-form-item label="结束时间（秒）" required>
          <el-input-number v-model="form.end_seconds" :min="0" :max="duration" :precision="3" :step="0.1" controls-position="right" />
        </el-form-item>
      </div>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="3" maxlength="4000" show-word-limit placeholder="可选，记录声音特征或上下文" />
      </el-form-item>
      <div class="time-fields">
        <el-form-item label="置信度（0–1，可选）">
          <el-input-number v-model="form.confidence" :min="0" :max="1" :precision="2" :step="0.05" :controls="true" />
          <el-button v-if="form.confidence !== null" text type="info" @click="form.confidence = null">清空</el-button>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="草稿" value="draft" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="待复核" value="needs_review" />
          </el-select>
        </el-form-item>
      </div>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="save">保存事件</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'
import type { AnnotationEvent, AnnotationPayload, AnnotationStatus } from '../api/client'

const props = defineProps<{
  modelValue: boolean
  duration: number
  initialEvent?: AnnotationEvent | null
  initialRange?: [number, number] | null
  saving?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  save: [payload: AnnotationPayload]
}>()

const form = reactive<{
  label: string
  start_seconds: number
  end_seconds: number
  description: string
  confidence: number | null
  status: AnnotationStatus
}>({
  label: '',
  start_seconds: 0,
  end_seconds: 1,
  description: '',
  confidence: null,
  status: 'draft',
})

watch(() => props.modelValue, open => {
  if (!open) return
  const event = props.initialEvent
  form.label = event?.label ?? ''
  form.start_seconds = event?.start_seconds ?? props.initialRange?.[0] ?? 0
  form.end_seconds = event?.end_seconds ?? props.initialRange?.[1] ?? Math.min(1, props.duration)
  form.description = event?.description ?? ''
  form.confidence = event?.confidence ?? null
  form.status = event?.status ?? 'draft'
})

function save() {
  const label = form.label.trim()
  if (!label) return ElMessage.warning('请填写事件标签。')
  if (!Number.isFinite(form.start_seconds) || !Number.isFinite(form.end_seconds)
    || form.start_seconds < 0 || form.end_seconds <= form.start_seconds
    || form.end_seconds > props.duration) {
    return ElMessage.warning('时间范围无效：需满足 0 ≤ 开始时间 < 结束时间 ≤ 音频时长。')
  }
  if (form.confidence !== null && (form.confidence < 0 || form.confidence > 1)) {
    return ElMessage.warning('置信度必须在 0 到 1 之间。')
  }
  emit('save', {
    label,
    start_seconds: Number(form.start_seconds.toFixed(3)),
    end_seconds: Number(form.end_seconds.toFixed(3)),
    description: form.description.trim() || null,
    confidence: form.confidence,
    status: form.status,
  })
}
</script>

<style scoped>
.time-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.time-fields :deep(.el-input-number) { width: 100%; }
@media (max-width: 520px) { .time-fields { grid-template-columns: 1fr; gap: 0; } }
</style>

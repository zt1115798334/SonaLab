<template>
  <section class="timeline-card">
    <div class="timeline-heading">
      <div>
        <strong>声音事件轨道</strong>
        <span class="timeline-hint">拖动空白区域创建事件；拖动事件两端调整时间；点击定位，双击编辑</span>
      </div>
      <span class="event-count">{{ events.length }} 个事件 · {{ laneCount }} 条轨道</span>
    </div>

    <div class="timeline-controls">
      <div class="zoom-controls">
        <span>缩放</span>
        <button type="button" :disabled="zoom <= 1" @click="changeZoom(-1)">−</button>
        <strong>{{ zoom }}×</strong>
        <button type="button" :disabled="zoom >= 16" @click="changeZoom(1)">＋</button>
        <button type="button" class="fit-button" :disabled="zoom === 1" @click="fitTimeline">适应全长</button>
      </div>
      <span class="scroll-hint">可使用底部滚动条或 Shift + 滚轮横向浏览</span>
    </div>

    <div ref="scrollViewport" class="timeline-scroll" @wheel="handleWheel">
      <div class="timeline-content" :style="{ width: `${zoom * 100}%` }">
        <div class="timeline-ruler">
          <span v-for="tick in ticks" :key="tick.seconds" :style="{ left: `${tick.position}%` }">
            {{ formatTime(tick.seconds) }}
          </span>
        </div>

        <div
          ref="canvas"
          class="timeline-canvas"
          :class="{ selecting: interaction?.kind === 'create' }"
          :style="{ minHeight: `${Math.max(50, laneCount * 38 + 6)}px` }"
          @pointerdown="beginPointerInteraction"
          @pointermove="movePointerInteraction"
          @pointerup="finishPointerInteraction"
          @pointercancel="cancelPointerInteraction"
          @dblclick.self="cancelPointerInteraction"
        >
          <div v-for="lane in laneCount" :key="lane" class="timeline-lane">
            <span class="lane-number">{{ lane }}</span>
          </div>

          <div
            v-for="item in positionedEvents"
            :key="item.event.id"
            class="event-block"
            :class="`status-${item.event.status}`"
            :style="eventStyle(item)"
            :title="`${item.event.label} · ${formatTime(item.event.start_seconds)}–${formatTime(item.event.end_seconds)}`"
            role="group"
            @click.stop="emit('seek', item.event.start_seconds)"
            @dblclick.stop="emit('edit', item.event)"
          >
            <span class="resize-handle handle-start" role="button" tabindex="0" aria-label="调整开始时间"
              @pointerdown.stop.prevent="beginResize($event, item.event, 'start')"></span>
            <span class="event-label">{{ item.event.label }}</span>
            <span class="event-time">{{ formatTime(item.event.start_seconds) }}–{{ formatTime(item.event.end_seconds) }}</span>
            <span class="event-actions">
              <button type="button" aria-label="编辑事件" @click.stop="emit('edit', item.event)">✎</button>
              <button type="button" aria-label="删除事件" @click.stop="emit('remove', item.event)">×</button>
            </span>
            <span class="resize-handle handle-end" role="button" tabindex="0" aria-label="调整结束时间"
              @pointerdown.stop.prevent="beginResize($event, item.event, 'end')"></span>
          </div>

          <div v-if="selection" class="selection-range" :style="selectionStyle"></div>
          <div class="timeline-playhead" :style="{ left: `${playheadPosition}%` }"></div>
        </div>
      </div>
    </div>

    <div v-if="events.length === 0" class="timeline-empty">
      暂无声音事件。按住鼠标在时间轨道上拖动，即可选择一个时间范围。
    </div>
    <div class="timeline-footer">
      <span><i class="legend-dot draft"></i>草稿</span>
      <span><i class="legend-dot confirmed"></i>已确认</span>
      <span><i class="legend-dot review"></i>待复核</span>
      <span class="overlap-note">不同轨道仅用于展示重叠事件，不代表事件互斥。</span>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import type { AnnotationEvent } from '../api/client'

const props = defineProps<{
  events: AnnotationEvent[]
  duration: number
  currentTime: number
}>()

const emit = defineEmits<{
  create: [startSeconds: number, endSeconds: number]
  edit: [event: AnnotationEvent]
  remove: [event: AnnotationEvent]
  resize: [event: AnnotationEvent, startSeconds: number, endSeconds: number]
  seek: [seconds: number]
}>()

type PositionedEvent = { event: AnnotationEvent; lane: number }
type Interaction =
  | { kind: 'create'; start: number; current: number }
  | { kind: 'resize-start' | 'resize-end'; event: AnnotationEvent; start: number; end: number; current: number }

const canvas = ref<HTMLElement>()
const scrollViewport = ref<HTMLElement>()
const zoom = ref(1)
const interaction = ref<Interaction | null>(null)

const positionedEvents = computed<PositionedEvent[]>(() => {
  const sorted = [...props.events].sort((a, b) =>
    a.start_seconds - b.start_seconds || a.end_seconds - b.end_seconds || a.id - b.id,
  )
  const laneEnds: number[] = []
  const result: PositionedEvent[] = []
  for (const event of sorted) {
    let lane = laneEnds.findIndex(end => end <= event.start_seconds)
    if (lane < 0) lane = laneEnds.length
    laneEnds[lane] = event.end_seconds
    result.push({ event, lane })
  }
  return result
})

const laneCount = computed(() => Math.max(1, ...positionedEvents.value.map(item => item.lane + 1)))
const ticks = computed(() => {
  const duration = Math.max(props.duration, 0)
  const count = Math.max(4, Math.round(4 * zoom.value))
  const step = duration / count
  return Array.from({ length: count + 1 }, (_, index) => ({
    position: index / count * 100,
    seconds: step * index,
  }))
})
const playheadPosition = computed(() => props.duration > 0
  ? Math.max(0, Math.min(100, props.currentTime / props.duration * 100))
  : 0)
const selection = computed(() => interaction.value?.kind === 'create')
const selectionStyle = computed(() => {
  if (interaction.value?.kind !== 'create' || props.duration <= 0) return {}
  const left = Math.min(interaction.value.start, interaction.value.current) / props.duration * 100
  const right = Math.max(interaction.value.start, interaction.value.current) / props.duration * 100
  return { left: `${left}%`, width: `${right - left}%` }
})

function eventStyle(item: PositionedEvent) {
  const duration = Math.max(props.duration, 0.001)
  const left = Math.max(0, item.event.start_seconds / duration * 100)
  const right = Math.min(100, item.event.end_seconds / duration * 100)
  return {
    left: `${left}%`,
    width: `${Math.max(0.25, right - left)}%`,
    top: `${item.lane * 38 + 6}px`,
  }
}

function secondsFromPointer(event: PointerEvent) {
  const bounds = canvas.value?.getBoundingClientRect()
  if (!bounds || !bounds.width || props.duration <= 0) return null
  return Math.max(0, Math.min(props.duration, (event.clientX - bounds.left) / bounds.width * props.duration))
}

function beginPointerInteraction(event: PointerEvent) {
  if (event.button !== 0 || (event.target as HTMLElement).closest('.event-block')) return
  const seconds = secondsFromPointer(event)
  if (seconds === null) return
  interaction.value = { kind: 'create', start: seconds, current: seconds }
  ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
}

function beginResize(event: PointerEvent, annotation: AnnotationEvent, edge: 'start' | 'end') {
  const seconds = secondsFromPointer(event)
  if (seconds === null) return
  interaction.value = {
    kind: edge === 'start' ? 'resize-start' : 'resize-end',
    event: annotation,
    start: annotation.start_seconds,
    end: annotation.end_seconds,
    current: seconds,
  }
  ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
}

function movePointerInteraction(event: PointerEvent) {
  if (!interaction.value) return
  const seconds = secondsFromPointer(event)
  if (seconds === null) return
  interaction.value.current = seconds
}

function finishPointerInteraction(event: PointerEvent) {
  const active = interaction.value
  if (!active) return
  const seconds = secondsFromPointer(event)
  interaction.value = null
  if (seconds === null) return

  if (active.kind === 'create') {
    if (Math.abs(seconds - active.start) < 0.08) return
    const start = Math.min(active.start, seconds)
    const end = Math.max(active.start, seconds)
    emit('create', Number(start.toFixed(3)), Number(end.toFixed(3)))
    return
  }

  const minGap = 0.02
  const start = active.kind === 'resize-start'
    ? Math.min(seconds, active.end - minGap)
    : active.start
  const end = active.kind === 'resize-end'
    ? Math.max(seconds, active.start + minGap)
    : active.end
  const boundedStart = Math.max(0, Math.min(start, props.duration))
  const boundedEnd = Math.max(boundedStart + minGap, Math.min(end, props.duration))
  if (Math.abs(boundedStart - active.start) < 0.001 && Math.abs(boundedEnd - active.end) < 0.001) return
  emit('resize', active.event, Number(boundedStart.toFixed(3)), Number(boundedEnd.toFixed(3)))
}

function cancelPointerInteraction() {
  interaction.value = null
}

async function changeZoom(direction: -1 | 1) {
  const levels = [1, 2, 4, 8, 16]
  const currentIndex = levels.indexOf(zoom.value)
  const next = levels[Math.max(0, Math.min(levels.length - 1, currentIndex + direction))]
  if (next === zoom.value) return
  const viewport = scrollViewport.value
  const centerRatio = viewport && viewport.scrollWidth > viewport.clientWidth
    ? (viewport.scrollLeft + viewport.clientWidth / 2) / viewport.scrollWidth
    : 0.5
  zoom.value = next
  await nextTick()
  if (viewport) viewport.scrollLeft = Math.max(0, centerRatio * viewport.scrollWidth - viewport.clientWidth / 2)
}

function fitTimeline() {
  zoom.value = 1
  if (scrollViewport.value) scrollViewport.value.scrollLeft = 0
}

function handleWheel(event: WheelEvent) {
  if (event.shiftKey && scrollViewport.value) {
    event.preventDefault()
    scrollViewport.value.scrollLeft += event.deltaY || event.deltaX
  }
}

function formatTime(seconds: number) {
  const safe = Math.max(0, Math.floor(seconds))
  const minutes = Math.floor(safe / 60)
  const remainder = safe % 60
  return `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`
}
</script>

<style scoped>
.timeline-card { margin-top: 18px; padding: 16px; border: 1px solid #edf0f4; border-radius: 9px; background: #fff; }
.timeline-heading, .timeline-heading > div { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.timeline-heading strong { color: #273449; font-size: 13px; }
.timeline-hint, .event-count { color: #929cac; font-size: 11px; }
.timeline-controls { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 14px 0 6px 28px; }
.zoom-controls { display: flex; align-items: center; gap: 7px; color: #7d899b; font-size: 11px; }
.zoom-controls button { width: 25px; height: 24px; border: 1px solid #e3e7ee; border-radius: 5px; background: #fff; color: #53617a; cursor: pointer; }
.zoom-controls button:disabled { opacity: .35; cursor: not-allowed; }
.zoom-controls strong { min-width: 28px; text-align: center; color: #4f5d78; }
.zoom-controls .fit-button { width: auto; padding: 0 8px; margin-left: 4px; }
.scroll-hint { color: #a0a9b7; font-size: 10px; }
.timeline-scroll { overflow-x: auto; overflow-y: hidden; margin-left: 28px; scrollbar-color: #c8cfdd #f2f4f8; scrollbar-width: thin; }
.timeline-content { min-width: 100%; }
.timeline-ruler { height: 27px; position: relative; color: #8994a5; font-size: 10px; }
.timeline-ruler span { position: absolute; transform: translateX(-50%); top: 7px; white-space: nowrap; }
.timeline-ruler span:first-child { transform: none; }
.timeline-ruler span:last-child { transform: translateX(-100%); }
.timeline-canvas { position: relative; min-height: 50px; border-left: 1px solid #e6eaf1; border-right: 1px solid #e6eaf1; background: repeating-linear-gradient(to right, transparent 0, transparent calc(25% - 1px), #edf0f5 calc(25% - 1px), #edf0f5 25%); cursor: crosshair; user-select: none; touch-action: pan-y; }
.timeline-lane { height: 38px; border-top: 1px solid #edf0f4; position: relative; }
.lane-number { position: absolute; right: calc(100% + 9px); top: 11px; color: #a3adbb; font-size: 10px; }
.event-block { position: absolute; height: 28px; border: 1px solid #aab5ed; border-radius: 5px; padding: 2px 10px; overflow: hidden; display: flex; flex-direction: column; align-items: flex-start; justify-content: center; gap: 1px; cursor: pointer; text-align: left; min-width: 5px; z-index: 2; }
.event-block.status-draft { background: #eef1ff; color: #4d5eb6; }
.event-block.status-confirmed { background: #e8f7ef; border-color: #a8d9bc; color: #28764a; }
.event-block.status-needs_review { background: #fff4e5; border-color: #f0ce94; color: #95621b; }
.event-label { font-size: 10px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.event-time { font-size: 9px; opacity: .72; white-space: nowrap; }
.event-actions { position: absolute; right: 8px; top: 2px; display: flex; gap: 2px; opacity: 0; }
.event-block:hover .event-actions, .event-block:focus-within .event-actions { opacity: 1; }
.event-actions button { border: 0; border-radius: 3px; padding: 0 3px; line-height: 14px; color: inherit; background: rgba(255,255,255,.8); cursor: pointer; }
.resize-handle { position: absolute; top: 0; bottom: 0; width: 7px; z-index: 4; cursor: ew-resize; touch-action: none; }
.handle-start { left: 0; }
.handle-end { right: 0; }
.event-block:hover .resize-handle { background: rgba(63, 82, 170, .22); }
.timeline-playhead { position: absolute; top: 0; bottom: 0; width: 2px; background: #e45e68; z-index: 3; pointer-events: none; }
.selection-range { position: absolute; top: 0; bottom: 0; background: #7788e2; opacity: .22; border: 1px solid #6879db; z-index: 4; pointer-events: none; }
.timeline-empty { margin: 12px 0 0 28px; color: #9aa4b2; font-size: 11px; }
.timeline-footer { display: flex; align-items: center; gap: 14px; margin: 13px 0 0 28px; color: #8792a2; font-size: 10px; flex-wrap: wrap; }
.timeline-footer span { display: inline-flex; align-items: center; gap: 5px; }
.legend-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.legend-dot.draft { background: #8795e4; }
.legend-dot.confirmed { background: #61b783; }
.legend-dot.review { background: #e4ad58; }
.overlap-note { margin-left: auto; }
@media (max-width: 800px) { .timeline-heading, .timeline-heading > div { align-items: flex-start; flex-direction: column; } .timeline-hint { line-height: 1.5; } .timeline-controls { align-items: flex-start; flex-direction: column; } .overlap-note { margin-left: 0; } }
</style>

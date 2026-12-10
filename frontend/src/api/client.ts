const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  const isFormData = typeof FormData !== 'undefined' && init?.body instanceof FormData
  if (!isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE}${path}`, { ...init, headers })
  if (!response.ok) {
    let detail = `Request failed: ${response.status}`
    try {
      const payload = await response.json()
      detail = payload.detail || detail
    } catch {
      // Keep the generic status message when the response is not JSON.
    }
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export type Project = {
  id: number
  name: string
  description: string | null
  created_at: string
  updated_at: string
}

export type AudioFile = {
  id: number
  project_id: number | null
  original_filename: string
  file_format: string
  mime_type: string
  size_bytes: number
  duration_seconds: number
  sample_rate: number | null
  channels: number | null
  bitrate: number | null
  sha256: string
  created_at: string
  content_url: string
}

export const getProjects = () => apiRequest<Project[]>('/projects')
export const createProject = (payload: { name: string; description?: string }) =>
  apiRequest<Project>('/projects', { method: 'POST', body: JSON.stringify(payload) })

export const getAudioFiles = (query = '') =>
  apiRequest<AudioFile[]>(`/audio-files${query ? `?q=${encodeURIComponent(query)}` : ''}`)

export const uploadAudioFile = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return apiRequest<AudioFile>('/audio-files', { method: 'POST', body: form })
}

export const deleteAudioFile = (id: number) =>
  apiRequest<void>(`/audio-files/${id}`, { method: 'DELETE' })

export const getAudioContentUrl = (id: number) => `${API_BASE}/audio-files/${id}/content`


export type WaveformChannel = {
  channel: number
  min: number[]
  max: number[]
}

export type Waveform = {
  audio_file_id: number
  sample_rate: number
  channels: number
  frame_count: number
  duration_seconds: number
  points_per_channel: number
  channels_data: WaveformChannel[]
}

export const getAudioWaveform = (id: number, points = 2000) =>
  apiRequest<Waveform>(`/audio-files/${id}/waveform?points=${points}`)

export type AnnotationStatus = 'draft' | 'confirmed' | 'needs_review'

export type AnnotationEvent = {
  id: number
  audio_file_id: number
  label: string
  start_seconds: number
  end_seconds: number
  description: string | null
  confidence: number | null
  status: AnnotationStatus
  created_at: string
  updated_at: string
}

export type AnnotationPayload = {
  label: string
  start_seconds: number
  end_seconds: number
  description?: string | null
  confidence?: number | null
  status?: AnnotationStatus
}

export type AnnotationUpdatePayload = Partial<AnnotationPayload>

export const getAnnotations = (audioFileId: number) =>
  apiRequest<AnnotationEvent[]>(`/audio-files/${audioFileId}/annotations`)

export const createAnnotation = (audioFileId: number, payload: AnnotationPayload) =>
  apiRequest<AnnotationEvent>(`/audio-files/${audioFileId}/annotations`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })

export const updateAnnotation = (annotationId: number, payload: AnnotationUpdatePayload) =>
  apiRequest<AnnotationEvent>(`/annotations/${annotationId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })

export const deleteAnnotation = (annotationId: number) =>
  apiRequest<void>(`/annotations/${annotationId}`, { method: 'DELETE' })


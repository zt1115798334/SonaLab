const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(detail || `Request failed: ${response.status}`)
  }
  return response.json() as Promise<T>
}

export type Project = {
  id: number
  name: string
  description: string | null
  created_at: string
  updated_at: string
}

export const getProjects = () => apiRequest<Project[]>('/projects')
export const createProject = (payload: { name: string; description?: string }) =>
  apiRequest<Project>('/projects', { method: 'POST', body: JSON.stringify(payload) })

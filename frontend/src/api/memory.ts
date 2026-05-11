import { get, post, patch, del } from './client'
import type { UserFact, MemoryTask } from '../types/memory'

export async function fetchFacts(category?: string) {
  const params = category ? `?category=${category}` : ''
  return get<{ facts: UserFact[]; total: number; categories: string[] }>(`/memory/facts${params}`)
}

export async function createFact(data: Partial<UserFact>) {
  return post<UserFact>('/memory/facts', data)
}

export async function deleteFact(id: string) {
  return del<{ deleted: boolean }>(`/memory/facts/${id}`)
}

export async function fetchTasks(status?: string) {
  const params = status ? `?status=${status}` : ''
  return get<{ tasks: MemoryTask[]; total: number }>(`/memory/tasks${params}`)
}

export async function createTask(data: Partial<MemoryTask>) {
  return post<MemoryTask>('/memory/tasks', data)
}

export async function updateTask(id: string, data: Partial<MemoryTask>) {
  return patch<MemoryTask>(`/memory/tasks/${id}`, data)
}

export async function deleteTask(id: string) {
  return del<{ deleted: boolean }>(`/memory/tasks/${id}`)
}

export async function fetchEvents(fromDate?: string, toDate?: string) {
  const params = new URLSearchParams()
  if (fromDate) params.set('from_date', fromDate)
  if (toDate) params.set('to_date', toDate)
  const qs = params.toString()
  return get<{ events: import('../types/memory').CalendarEvent[]; total: number }>(`/memory/events${qs ? '?' + qs : ''}`)
}

export async function deleteEvent(id: string) {
  return del<{ deleted: boolean }>(`/memory/events/${id}`)
}

export async function fetchMemoryStats() {
  return get<import('../types/memory').MemoryStats>('/memory/stats')
}

export async function searchMemory(q: string, limit = 5) {
  return get<{ results: import('../types/memory').MemorySearchResult[]; total: number }>(`/memory/search?q=${encodeURIComponent(q)}&limit=${limit}`)
}

export async function fetchConversations(limit = 20) {
  return get<{ conversations: any[]; total: number; has_more: boolean }>(`/conversations?limit=${limit}`)
}

export async function fetchConversationMessages(convId: string, limit = 50, before?: string) {
  const params = new URLSearchParams({ limit: String(limit) })
  if (before) params.set('before', before)
  return get<{ messages: import('../types/chat').ChatMessage[]; total: number; has_more: boolean }>(`/conversations/${convId}/messages?${params}`)
}

/* Preferences */
export async function fetchPreferences(domain?: string) {
  const params = domain ? `?domain=${domain}` : ''
  return get<{ preferences: any[]; total: number }>(`/memory/preferences${params}`)
}

export async function createPreference(data: { domain: string; key: string; value: string }) {
  return post<any>('/memory/preferences', data)
}

export async function deletePreference(id: string) {
  return del<{ deleted: boolean }>(`/memory/preferences/${id}`)
}

export async function exportMemory() {
  return post<{ exported_at: string; facts: any[]; tasks: any[]; events: any[]; preferences: any[] }>('/memory/export', {})
}

export async function purgeMemory() {
  return del<{ purged: boolean }>('/memory/purge')
}

import { get, post } from './client'
import type { EmailMessage } from '../types/email'

export async function fetchEmails(params?: {
  limit?: number
  offset?: number
  classification?: string
  is_read?: boolean
}) {
  const qs = new URLSearchParams()
  if (params?.limit) qs.set('limit', String(params.limit))
  if (params?.offset) qs.set('offset', String(params.offset))
  if (params?.classification) qs.set('classification', params.classification)
  if (params?.is_read !== undefined) qs.set('is_read', String(params.is_read))
  const query = qs.toString()
  return get<{ emails: EmailMessage[]; total: number; unread: number }>(`/email${query ? '?' + query : ''}`)
}

export async function getEmail(id: string) {
  return get<EmailMessage>(`/email/${id}`)
}

export async function fetchNewEmails() {
  return post<{ fetched: number; emails: EmailMessage[] }>('/email/fetch', {})
}

export async function markRead(id: string) {
  return post<{ marked_read: boolean }>(`/email/${id}/read`, {})
}

export async function summarizeEmail(id: string) {
  return post<{ summary: string }>(`/email/${id}/summarize`, {})
}

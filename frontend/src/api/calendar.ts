import { get, post, del } from './client'

export async function fetchEvents(fromDate?: string, toDate?: string) {
  const params = new URLSearchParams()
  if (fromDate) params.set('from_date', fromDate)
  if (toDate) params.set('to_date', toDate)
  const qs = params.toString()
  return get<{ events: any[]; total: number }>(`/calendar/events${qs ? '?' + qs : ''}`)
}

export async function createEvent(data: any) {
  return post<{ id: string; title: string; start_time: string; end_time?: string; message: string; conflicts?: any[] }>('/calendar/events', data)
}

export async function deleteEvent(id: string) {
  return del<{ deleted: boolean }>(`/calendar/events/${id}`)
}

export async function getTodayEvents() {
  return get<{ summary: string; events: any[] }>('/calendar/today')
}

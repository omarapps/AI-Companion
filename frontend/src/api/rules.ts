import { get, post, del } from './client'

export async function fetchRules() {
  return get<{ rules: any[]; total: number }>('/rules')
}

export async function createRule(data: any) {
  return post<any>('/rules', data)
}

export async function deleteRule(id: string) {
  return del<{ deleted: boolean }>(`/rules/${id}`)
}

export async function toggleRule(id: string) {
  return post<{ is_active: boolean }>(`/rules/${id}/toggle`, {})
}

import { get, post, del } from './client'

export async function fetchSkills() {
  return get<{ skills: any[]; total: number }>('/skills')
}

export async function generateSkill(name: string, description: string) {
  return post<{ name: string; code: string; message: string }>('/skills/generate', { name, description })
}

export async function deleteSkill(name: string) {
  return del<{ deleted: boolean }>(`/skills/${encodeURIComponent(name)}`)
}

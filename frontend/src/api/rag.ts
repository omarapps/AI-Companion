import { get, post } from './client'

export async function indexDirectory(directory: string, extensions?: string[]) {
  return post<{ indexed: number; directory: string }>('/rag/index', { directory, extensions })
}

export async function searchRag(query: string, topK: number = 5) {
  return get<{ results: any[]; total: number }>(`/rag/search?query=${encodeURIComponent(query)}&top_k=${topK}`)
}

export async function ragStatus() {
  return get<{ status: string }>('/rag/status')
}

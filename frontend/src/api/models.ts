import type { ModelInfo } from '../types/chat'
import { get, post } from './client'

interface ModelsResponse {
  models: ModelInfo[]
  default_model: string
}

export async function fetchModels(): Promise<ModelsResponse> {
  return get<ModelsResponse>('/models')
}

export interface SuggestRequest {
  message: string
  preferred_provider?: string
  has_image?: boolean
}

export interface SuggestResponse {
  model_id: string
  model_name: string
  provider: string
  task_type: string
  reason: string
}

export async function suggestModel(req: SuggestRequest): Promise<SuggestResponse> {
  return post<SuggestResponse>('/models/suggest', req)
}

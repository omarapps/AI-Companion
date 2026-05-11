export interface Attachment {
  type: 'image' | 'file'
  name: string
  thumbnailUrl?: string
  localUrl?: string
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp?: string
  attachments?: Attachment[]
}

export interface ChatState {
  messages: ChatMessage[]
  isStreaming: boolean
  currentStreamId: string | null
  error: string | null
  selectedModel: string
}

export type ChatAction =
  | { type: 'ADD_USER_MESSAGE'; payload: string }
  | { type: 'START_STREAMING'; payload: string }
  | { type: 'APPEND_TOKEN'; payload: string }
  | { type: 'FINISH_STREAMING' }
  | { type: 'SET_ERROR'; payload: string }
  | { type: 'SET_MODEL'; payload: string }
  | { type: 'CLEAR_MESSAGES' }

export interface SSEEvent {
  type: 'token' | 'metadata' | 'error' | 'done'
  data: Record<string, unknown>
}

export interface ChatRequest {
  message: string
  model?: string
  history?: { role: string; content: string; timestamp?: string }[]
  options?: {
    temperature?: number
    max_tokens?: number
    stream?: boolean
  }
}

export interface ModelInfo {
  id: string
  name: string
  provider: string
  capabilities: string[]
  max_tokens: number
  is_default: boolean
  context_window: number
  cost_tier: string
  speed_tier: string
  supports_streaming: boolean
  supports_tools: boolean
  supports_vision: boolean
  supports_image_generation: boolean
  supports_code_execution: boolean
  strengths: string[]
  weaknesses: string[]
}

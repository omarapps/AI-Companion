import { API_BASE_URL, MAX_HISTORY } from '../utils/constants'
import { parseSSEBuffer } from '../utils/formatters'
import type { ChatMessage, ChatRequest } from '../types/chat'

export async function streamChat(
  message: string,
  history: ChatMessage[],
  model: string,
  onToken: (token: string) => void,
  onMetadata: (data: Record<string, unknown>) => void,
  onDone: (data: Record<string, unknown>) => void,
  onError: (error: string) => void,
): Promise<void> {
  const historyBody = history.slice(-MAX_HISTORY).map(m => ({
    role: m.role,
    content: m.content,
    timestamp: m.timestamp,
  }))

  const body: ChatRequest = {
    message,
    model,
    history: historyBody,
    options: { stream: true },
  }

  try {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'text/event-stream' },
      body: JSON.stringify(body),
    })

    if (!response.ok) {
      const err = await response.json().catch(() => ({}))
      onError(err?.error?.message || `HTTP ${response.status}`)
      return
    }

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const { parsed, remaining } = parseSSEBuffer(buffer)
      buffer = remaining

      for (const event of parsed) {
        switch (event.type) {
          case 'token':
            onToken(event.data.content as string)
            break
          case 'metadata':
            onMetadata(event.data)
            break
          case 'error':
            onError((event.data.message as string) || 'Unknown error')
            break
          case 'done':
            onDone(event.data)
            break
        }
      }
    }
  } catch (err) {
    onError(err instanceof Error ? err.message : 'Network error')
  }
}

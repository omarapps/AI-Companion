export function formatTimestamp(iso?: string): string {
  if (!iso) return ''
  const date = new Date(iso)
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export function generateId(): string {
  return `msg_${Math.random().toString(36).substring(2, 14)}`
}

export function parseSSEBuffer(buffer: string): { parsed: { type: string; data: Record<string, unknown> }[]; remaining: string } {
  const lines = buffer.split('\n')
  const parsed: { type: string; data: Record<string, unknown> }[] = []
  let currentEvent = ''
  let currentData = ''
  let remaining = ''

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]
    if (line.startsWith('event: ')) {
      currentEvent = line.slice(7).trim()
    } else if (line.startsWith('data: ')) {
      currentData = line.slice(6).trim()
      if (currentEvent && currentData) {
        try {
          parsed.push({ type: currentEvent, data: JSON.parse(currentData) })
        } catch {
          parsed.push({ type: currentEvent, data: { raw: currentData } })
        }
        currentEvent = ''
        currentData = ''
      }
    } else if (line === '' && currentData) {
      if (currentEvent) {
        try {
          parsed.push({ type: currentEvent, data: JSON.parse(currentData) })
        } catch {
          parsed.push({ type: currentEvent, data: { raw: currentData } })
        }
      }
      currentEvent = ''
      currentData = ''
    }
  }

  if (currentData || currentEvent) {
    remaining = `event: ${currentEvent}\ndata: ${currentData}\n`
  }

  return { parsed, remaining }
}

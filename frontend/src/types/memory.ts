export interface UserFact {
  id: string
  category: string
  key: string
  value: string
  confidence: number
  source_summary?: string
  learned_at?: string
  updated_at?: string
}

export interface MemoryTask {
  id: string
  title: string
  description?: string
  status: 'open' | 'in_progress' | 'done' | 'cancelled' | 'deferred'
  priority: 'low' | 'medium' | 'high' | 'urgent'
  due_date?: string
  tags?: string[]
  source_summary?: string
  created_at?: string
  completed_at?: string
}

export interface CalendarEvent {
  id: string
  title: string
  description?: string
  start_time: string
  end_time?: string
  location?: string
  source_summary?: string
  created_at?: string
}

export interface MemoryStats {
  total_messages: number
  total_facts: number
  total_tasks: Record<string, number>
  total_events: { upcoming: number }
}

export interface MemorySearchResult {
  id: string
  content: string
  relevance_score: number
  metadata?: Record<string, unknown>
}

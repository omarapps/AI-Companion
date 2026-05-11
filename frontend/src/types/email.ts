export interface EmailMessage {
  id: string
  message_id: string
  thread_id?: string
  from_address: string
  from_name?: string
  to_addresses?: string
  subject?: string
  body_preview?: string
  body_text?: string
  body_html?: string
  classification?: string
  summary?: string
  is_read: boolean
  notified: boolean
  received_at: string
  fetched_at?: string
}

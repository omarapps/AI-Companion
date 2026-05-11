import { useState, useEffect, useCallback, useRef } from 'react'
import { API_BASE_URL } from '../utils/constants'

export interface AppNotification {
  id: string
  title: string
  body: string
  category: string
  priority: number
  dismissed: boolean
  created_at: string
}

export function useNotifications() {
  const [notifications, setNotifications] = useState<AppNotification[]>([])
  const [unread, setUnread] = useState(0)
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectRef = useRef<ReturnType<typeof setTimeout>>()

  const fetchNotifications = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/notifications`)
      const data = await res.json()
      setNotifications(data.notifications)
      setUnread(data.unread)
    } catch { /* ignore */ }
  }, [])

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const ws = new WebSocket(`${protocol}//${window.location.host}/api/ws`)

    ws.onopen = () => {
      setConnected(true)
      fetchNotifications()
    }

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data)
        if (msg.type === 'notification') {
          setNotifications(prev => [msg.data, ...prev].slice(0, 100))
          setUnread(prev => prev + 1)
        }
      } catch { /* ignore */ }
    }

    ws.onclose = () => {
      setConnected(false)
      wsRef.current = null
      reconnectRef.current = setTimeout(connect, 3000)
    }

    wsRef.current = ws
  }, [fetchNotifications])

  useEffect(() => {
    connect()
    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  const dismiss = useCallback(async (id: string) => {
    try {
      await fetch(`${API_BASE_URL}/notifications/${encodeURIComponent(id)}/dismiss`, { method: 'POST' })
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, dismissed: true } : n))
      setUnread(prev => Math.max(0, prev - 1))
    } catch { /* ignore */ }
  }, [])

  const dismissAll = useCallback(async () => {
    try {
      await fetch(`${API_BASE_URL}/notifications/dismiss-all`, { method: 'POST' })
      setNotifications(prev => prev.map(n => ({ ...n, dismissed: true })))
      setUnread(0)
    } catch { /* ignore */ }
  }, [])

  return { notifications, unread, connected, dismiss, dismissAll }
}

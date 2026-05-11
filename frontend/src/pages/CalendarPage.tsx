import React, { useState, useEffect, useCallback } from 'react'
import { Calendar, Plus, X, Loader2, Trash2, Sun, AlertTriangle } from 'lucide-react'
import * as calendarApi from '../api/calendar'
import '../styles/email.css'

export function CalendarPage() {
  const [events, setEvents] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [nlpInput, setNlpInput] = useState('')
  const [conflicts, setConflicts] = useState<any[] | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await calendarApi.fetchEvents()
      setEvents(data.events)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const handleCreate = async () => {
    if (!nlpInput.trim()) return
    try {
      const result = await calendarApi.createEvent({ message: nlpInput })
      if (result.conflicts && result.conflicts.length > 0) {
        setConflicts(result.conflicts)
      }
      setNlpInput('')
      setShowCreate(false)
      await load()
    } catch { /* ignore */ }
  }

  const handleDelete = async (id: string) => {
    try {
      await calendarApi.deleteEvent(id)
      await load()
    } catch { /* ignore */ }
  }

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><Calendar size={20} /> Calendar</h2>
        <div className="email-page__actions">
          <button className="email-page__fetch-btn" onClick={() => setShowCreate(!showCreate)}>
            <Plus size={16} /> New Event
          </button>
        </div>
      </div>

      {showCreate && (
        <div style={{ padding: 'var(--space-4) var(--space-6)', borderBottom: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
            <input
              style={{ flex: 1, padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
              placeholder='e.g. "Meeting tomorrow at 3pm" or "Dinner on Friday 7pm"'
              value={nlpInput}
              onChange={e => setNlpInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleCreate()}
            />
            <button className="email-page__fetch-btn" onClick={handleCreate}>Create</button>
          </div>
        </div>
      )}

      {conflicts && conflicts.length > 0 && (
        <div style={{
          padding: 'var(--space-3) var(--space-6)',
          background: 'var(--warning-bg, #fff3cd)',
          borderBottom: '1px solid var(--warning-border, #ffc107)',
          display: 'flex', alignItems: 'center', gap: 'var(--space-2)',
          fontSize: 'var(--font-size-sm)',
        }}>
          <AlertTriangle size={16} color="#856404" />
          <span style={{ color: '#856404' }}>
            ⚠️ This event overlaps with: {conflicts.map(c => c.title).join(', ')}. Created anyway.
          </span>
          <button
            onClick={() => setConflicts(null)}
            style={{ marginLeft: 'auto', background: 'none', border: 'none', cursor: 'pointer', color: '#856404' }}
          ><X size={14} /></button>
        </div>
      )}

      <div className="email-page__body" style={{ flexDirection: 'column', padding: 'var(--space-4) var(--space-6)' }}>
        {loading ? (
          <div className="email-list__empty"><Loader2 size={24} className="spin" /> Loading...</div>
        ) : events.length === 0 ? (
          <div className="email-list__empty">
            <Calendar size={32} />
            <p>No events yet. Create one with natural language!</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            {events.map(e => (
              <div key={e.id} style={{
                display: 'flex', alignItems: 'center', gap: 'var(--space-3)',
                padding: 'var(--space-3) var(--space-4)',
                background: 'var(--bg-muted)', borderRadius: 'var(--radius-md)',
              }}>
                <Sun size={18} style={{ opacity: 0.5, flexShrink: 0 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>{e.title}</div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                    {e.start_time ? new Date(e.start_time).toLocaleString() : ''}
                    {e.location ? ` at ${e.location}` : ''}
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(e.id)}
                  style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', padding: 4 }}
                ><Trash2 size={14} /></button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

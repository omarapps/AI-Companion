import React, { useState, useEffect, useCallback } from 'react'
import { Mail, RefreshCw, ChevronDown, ChevronUp, FileText, AlertTriangle, Info, Loader2 } from 'lucide-react'
import * as emailApi from '../api/email'
import type { EmailMessage } from '../types/email'
import '../styles/email.css'

export function EmailPage() {
  const [emails, setEmails] = useState<EmailMessage[]>([])
  const [unread, setUnread] = useState(0)
  const [loading, setLoading] = useState(true)
  const [fetching, setFetching] = useState(false)
  const [selected, setSelected] = useState<string | null>(null)
  const [detail, setDetail] = useState<EmailMessage | null>(null)
  const [filter, setFilter] = useState<string>('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await emailApi.fetchEmails({ limit: 50 })
      setEmails(data.emails)
      setUnread(data.unread)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const handleFetch = async () => {
    setFetching(true)
    try {
      await emailApi.fetchNewEmails()
      await load()
    } catch { /* ignore */ }
    setFetching(false)
  }

  const handleSelect = async (id: string) => {
    setSelected(id)
    setDetail(null)
    try {
      const data = await emailApi.getEmail(id)
      setDetail(data)
      if (!data.is_read) {
        setUnread(prev => Math.max(0, prev - 1))
        setEmails(prev => prev.map(e => e.id === id ? { ...e, is_read: true } : e))
      }
    } catch { /* ignore */ }
  }

  const handleSummarize = async (id: string) => {
    try {
      const data = await emailApi.summarizeEmail(id)
      setDetail(prev => prev ? { ...prev, summary: data.summary } : null)
      setEmails(prev => prev.map(e => e.id === id ? { ...e, summary: data.summary } : e))
    } catch { /* ignore */ }
  }

  const filtered = filter
    ? emails.filter(e => {
        const f = filter.toLowerCase()
        return (e.subject?.toLowerCase().includes(f) ||
          e.from_address?.toLowerCase().includes(f) ||
          e.from_name?.toLowerCase().includes(f))
      })
    : emails

  const classifyIcon = (c?: string) => {
    switch (c) {
      case 'urgent': return <AlertTriangle size={14} className="email-card__icon email-card__icon--urgent" />
      case 'important': return <Info size={14} className="email-card__icon email-card__icon--important" />
      default: return null
    }
  }

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><Mail size={20} /> Email</h2>
        <div className="email-page__actions">
          <span className="email-page__unread">{unread} unread</span>
          <input
            className="email-page__search"
            placeholder="Search emails..."
            value={filter}
            onChange={e => setFilter(e.target.value)}
          />
          <button className="email-page__fetch-btn" onClick={handleFetch} disabled={fetching}>
            {fetching ? <Loader2 size={16} className="spin" /> : <RefreshCw size={16} />}
            Fetch
          </button>
        </div>
      </div>

      <div className="email-page__body">
        <div className="email-list">
          {loading ? (
            <div className="email-list__empty"><Loader2 size={24} className="spin" /> Loading...</div>
          ) : filtered.length === 0 ? (
            <div className="email-list__empty">
              <Mail size={32} />
              <p>{filter ? 'No matching emails.' : 'No emails yet. Click "Fetch" to check your inbox.'}</p>
            </div>
          ) : (
            filtered.map(e => (
              <div
                key={e.id}
                className={`email-card ${e.id === selected ? 'email-card--selected' : ''} ${!e.is_read ? 'email-card--unread' : ''}`}
                onClick={() => handleSelect(e.id)}
              >
                <div className="email-card__header">
                  <span className="email-card__from">{e.from_name || e.from_address}</span>
                  <span className="email-card__date">
                    {e.received_at ? new Date(e.received_at).toLocaleDateString() : ''}
                  </span>
                </div>
                <div className="email-card__subject">
                  {!e.is_read && <span className="email-card__dot" />}
                  {classifyIcon(e.classification)}
                  {e.subject || '(No subject)'}
                </div>
                <div className="email-card__preview">{e.body_preview || ''}</div>
                {e.summary && <div className="email-card__summary">{e.summary}</div>}
              </div>
            ))
          )}
        </div>

        {detail && (
          <div className="email-detail">
            <div className="email-detail__header">
              <h3>{detail.subject || '(No subject)'}</h3>
              <span className={`email-detail__classification email-detail__classification--${detail.classification || 'normal'}`}>
                {detail.classification || 'normal'}
              </span>
            </div>
            <div className="email-detail__meta">
              <div><strong>From:</strong> {detail.from_name ? `${detail.from_name} <${detail.from_address}>` : detail.from_address}</div>
              <div><strong>To:</strong> {detail.to_addresses || ''}</div>
              <div><strong>Date:</strong> {detail.received_at ? new Date(detail.received_at).toLocaleString() : ''}</div>
            </div>
            {detail.summary ? (
              <div className="email-detail__summary">
                <strong>Summary:</strong>
                <p>{detail.summary}</p>
              </div>
            ) : (
              <button className="email-detail__summarize-btn" onClick={() => handleSummarize(detail.id)}>
                <FileText size={14} /> Summarize
              </button>
            )}
            <div className="email-detail__body">
              {detail.body_text?.split('\n').map((line, i) => <p key={i}>{line || '\u00A0'}</p>)}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

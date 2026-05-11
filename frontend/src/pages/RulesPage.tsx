import React, { useState, useEffect, useCallback } from 'react'
import { GitBranch, Plus, X, Trash2, Loader2, ToggleLeft, ToggleRight } from 'lucide-react'
import * as rulesApi from '../api/rules'
import '../styles/email.css'

export function RulesPage() {
  const [rules, setRules] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [nlpInput, setNlpInput] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await rulesApi.fetchRules()
      setRules(data.rules)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const handleCreate = async () => {
    if (!nlpInput.trim()) return
    try {
      await rulesApi.createRule({ message: nlpInput })
      setNlpInput('')
      setShowCreate(false)
      await load()
    } catch { /* ignore */ }
  }

  const handleDelete = async (id: string) => {
    try { await rulesApi.deleteRule(id); await load() } catch { /* ignore */ }
  }

  const handleToggle = async (id: string) => {
    try { await rulesApi.toggleRule(id); await load() } catch { /* ignore */ }
  }

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><GitBranch size={20} /> Rules</h2>
        <div className="email-page__actions">
          <button className="email-page__fetch-btn" onClick={() => setShowCreate(!showCreate)}>
            <Plus size={16} /> New Rule
          </button>
        </div>
      </div>

      {showCreate && (
        <div style={{ padding: 'var(--space-4) var(--space-6)', borderBottom: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
            <input
              style={{ flex: 1, padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
              placeholder='e.g. "If I get an email from my boss, notify me" or "Remind me to drink water every hour"'
              value={nlpInput}
              onChange={e => setNlpInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleCreate()}
            />
            <button className="email-page__fetch-btn" onClick={handleCreate}>Create</button>
          </div>
        </div>
      )}

      <div className="email-page__body" style={{ flexDirection: 'column', padding: 'var(--space-4) var(--space-6)' }}>
        {loading ? (
          <div className="email-list__empty"><Loader2 size={24} className="spin" /> Loading...</div>
        ) : rules.length === 0 ? (
          <div className="email-list__empty">
            <GitBranch size={32} />
            <p>No rules yet. Create one with natural language!</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            {rules.map(r => (
              <div key={r.id} style={{
                display: 'flex', alignItems: 'center', gap: 'var(--space-3)',
                padding: 'var(--space-3) var(--space-4)',
                background: 'var(--bg-muted)', borderRadius: 'var(--radius-md)',
                opacity: r.is_active ? 1 : 0.5,
              }}>
                <button onClick={() => handleToggle(r.id)} style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 4 }}>
                  {r.is_active ? <ToggleRight size={18} style={{ color: 'var(--color-primary-600)' }} /> : <ToggleLeft size={18} style={{ color: 'var(--text-muted)' }} />}
                </button>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>{r.name || r.condition}</div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                    {r.condition} → {r.action}
                  </div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
                    Type: {r.trigger_type}
                  </div>
                </div>
                <button onClick={() => handleDelete(r.id)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', padding: 4 }}>
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

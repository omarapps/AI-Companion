import React, { useState, useEffect, useCallback } from 'react'
import { Puzzle, Plus, X, Trash2, Loader2, Code, CheckCircle, AlertCircle } from 'lucide-react'
import * as skillsApi from '../api/skills'
import '../styles/email.css'

export function SkillsPage() {
  const [skills, setSkills] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showGenerate, setShowGenerate] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [generating, setGenerating] = useState(false)
  const [generatedCode, setGeneratedCode] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await skillsApi.fetchSkills()
      setSkills(data.skills)
    } catch { /* ignore */ }
    setLoading(false)
  }, [])

  useEffect(() => { load() }, [load])

  const handleGenerate = async () => {
    if (!name.trim() || !description.trim()) return
    setGenerating(true)
    setError('')
    setGeneratedCode('')
    try {
      const data = await skillsApi.generateSkill(name.trim(), description.trim())
      setGeneratedCode(data.code)
      setName('')
      setDescription('')
      await load()
    } catch (e: any) {
      setError(e?.message || 'Failed to generate skill')
    }
    setGenerating(false)
  }

  const handleDelete = async (skillName: string) => {
    try { await skillsApi.deleteSkill(skillName); await load() } catch { /* ignore */ }
  }

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><Puzzle size={20} /> Skills</h2>
        <div className="email-page__actions">
          <button className="email-page__fetch-btn" onClick={() => setShowGenerate(!showGenerate)}>
            <Plus size={16} /> Generate Skill
          </button>
        </div>
      </div>

      {showGenerate && (
        <div style={{ padding: 'var(--space-4) var(--space-6)', borderBottom: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            <input
              style={{ padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
              placeholder="Skill name (e.g. weather_check)"
              value={name}
              onChange={e => setName(e.target.value)}
            />
            <input
              style={{ padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
              placeholder="Describe what the skill should do"
              value={description}
              onChange={e => setDescription(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleGenerate()}
            />
            <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
              <button className="email-page__fetch-btn" onClick={handleGenerate} disabled={generating}>
                {generating ? <Loader2 size={16} className="spin" /> : <Code size={16} />}
                {generating ? ' Generating...' : ' Generate with AI'}
              </button>
            </div>
            {error && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--color-red-500)', fontSize: 'var(--font-size-sm)' }}>
                <AlertCircle size={14} /> {error}
              </div>
            )}
            {generatedCode && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--color-green-500)', fontSize: 'var(--font-size-sm)' }}>
                <CheckCircle size={14} /> Skill generated and installed
              </div>
            )}
          </div>
        </div>
      )}

      <div className="email-page__body" style={{ flexDirection: 'column', padding: 'var(--space-4) var(--space-6)' }}>
        {loading ? (
          <div className="email-list__empty"><Loader2 size={24} className="spin" /> Loading...</div>
        ) : skills.length === 0 ? (
          <div className="email-list__empty">
            <Puzzle size={32} />
            <p>No skills installed. Generate one with AI!</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            {skills.map(s => (
              <div key={s.name} style={{
                display: 'flex', alignItems: 'center', gap: 'var(--space-3)',
                padding: 'var(--space-3) var(--space-4)',
                background: 'var(--bg-muted)', borderRadius: 'var(--radius-md)',
              }}>
                <Puzzle size={18} style={{ opacity: 0.5, flexShrink: 0 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>{s.name}</div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                    {s.description} — v{s.version} by {s.author}
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(s.name)}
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

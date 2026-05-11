import React, { useState, useCallback } from 'react'
import { Library, Search, FolderOpen, Loader2, FileText, AlertCircle, CheckCircle } from 'lucide-react'
import * as ragApi from '../api/rag'
import '../styles/email.css'

export function RagPage() {
  const [directory, setDirectory] = useState('')
  const [indexing, setIndexing] = useState(false)
  const [indexResult, setIndexResult] = useState<{ indexed: number; directory: string } | null>(null)
  const [indexError, setIndexError] = useState('')

  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [results, setResults] = useState<any[]>([])
  const [searched, setSearched] = useState(false)

  const handleIndex = async () => {
    if (!directory.trim()) return
    setIndexing(true)
    setIndexError('')
    setIndexResult(null)
    try {
      const data = await ragApi.indexDirectory(directory.trim())
      setIndexResult(data)
    } catch (e: any) {
      setIndexError(e?.message || 'Failed to index directory')
    }
    setIndexing(false)
  }

  const handleSearch = useCallback(async () => {
    if (!query.trim()) return
    setSearching(true)
    setSearched(false)
    try {
      const data = await ragApi.searchRag(query.trim())
      setResults(data.results)
      setSearched(true)
    } catch { /* ignore */ }
    setSearching(false)
  }, [query])

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><Library size={20} /> Local RAG</h2>
      </div>

      <div style={{ padding: 'var(--space-4) var(--space-6)', borderBottom: '1px solid var(--border-color)' }}>
        <h3 style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, marginBottom: 'var(--space-2)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <FolderOpen size={16} /> Index Directory
        </h3>
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          <input
            style={{ flex: 1, padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
            placeholder="Path to directory (e.g. C:\docs)"
            value={directory}
            onChange={e => setDirectory(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleIndex()}
          />
          <button className="email-page__fetch-btn" onClick={handleIndex} disabled={indexing}>
            {indexing ? <Loader2 size={16} className="spin" /> : <FolderOpen size={16} />}
            {' '}Index
          </button>
        </div>
        {indexError && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--color-red-500)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
            <AlertCircle size={14} /> {indexError}
          </div>
        )}
        {indexResult && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--color-green-500)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
            <CheckCircle size={14} /> Indexed {indexResult.indexed} files from {indexResult.directory}
          </div>
        )}
      </div>

      <div className="email-page__body" style={{ flexDirection: 'column', padding: 'var(--space-4) var(--space-6)' }}>
        <h3 style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, marginBottom: 'var(--space-2)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <Search size={16} /> Search Indexed Documents
        </h3>
        <div style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>
          <input
            style={{ flex: 1, padding: 'var(--space-2) var(--space-3)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
            placeholder="Search query..."
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSearch()}
          />
          <button className="email-page__fetch-btn" onClick={handleSearch} disabled={searching}>
            {searching ? <Loader2 size={16} className="spin" /> : <Search size={16} />}
            {' '}Search
          </button>
        </div>

        {searching ? (
          <div className="email-list__empty"><Loader2 size={24} className="spin" /> Searching...</div>
        ) : searched && results.length === 0 ? (
          <div className="email-list__empty">
            <Search size={32} />
            <p>No results found</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
            {results.map((r, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'flex-start', gap: 'var(--space-3)',
                padding: 'var(--space-3) var(--space-4)',
                background: 'var(--bg-muted)', borderRadius: 'var(--radius-md)',
              }}>
                <FileText size={18} style={{ opacity: 0.5, flexShrink: 0, marginTop: 2 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>
                    {r.metadata?.filename || r.metadata?.source || `Result ${i + 1}`}
                  </div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
                    {(r.content || r.text || '').substring(0, 300)}
                  </div>
                  {r.similarity !== undefined && (
                    <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
                      Score: {(r.similarity * 100).toFixed(1)}%
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

import React, { useState, useEffect, useCallback } from 'react'
import { Shield, Users, ScrollText, Loader2, CheckCircle2, XCircle, RefreshCw } from 'lucide-react'
import * as adminApi from '../api/admin'
import '../styles/email.css'

export function AdminPage() {
  const [tab, setTab] = useState<'users' | 'audit'>('users')
  const [users, setUsers] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadUsers = useCallback(async () => {
    setLoading(true)
    try {
      const data = await adminApi.fetchUsers()
      setUsers(data.users)
    } catch (e: any) { setError(e.message) }
    setLoading(false)
  }, [])

  const loadAudit = useCallback(async () => {
    setLoading(true)
    try {
      const data = await adminApi.fetchAuditLogs()
      setLogs(data.logs)
    } catch (e: any) { setError(e.message) }
    setLoading(false)
  }, [])

  useEffect(() => {
    if (tab === 'users') loadUsers()
    else loadAudit()
  }, [tab, loadUsers, loadAudit])

  const handleUpdateUser = async (userId: string, updates: any) => {
    try {
      await adminApi.updateUser(userId, updates)
      await loadUsers()
    } catch (e: any) { setError(e.message) }
  }

  return (
    <div className="email-page">
      <div className="email-page__header">
        <h2><Shield size={20} /> Admin Dashboard</h2>
        <div className="email-page__actions">
          <button className={`email-page__fetch-btn`} style={{ background: tab === 'users' ? 'var(--color-primary-600)' : 'var(--bg-muted)', color: tab === 'users' ? 'white' : 'var(--text-primary)' }} onClick={() => setTab('users')}>
            <Users size={16} /> Users
          </button>
          <button className={`email-page__fetch-btn`} style={{ background: tab === 'audit' ? 'var(--color-primary-600)' : 'var(--bg-muted)', color: tab === 'audit' ? 'white' : 'var(--text-primary)' }} onClick={() => setTab('audit')}>
            <ScrollText size={16} /> Audit Log
          </button>
          <button className="email-page__fetch-btn" onClick={() => tab === 'users' ? loadUsers() : loadAudit()}>
            <RefreshCw size={16} /> Refresh
          </button>
        </div>
      </div>

      {error && (
        <div style={{ padding: 'var(--space-2) var(--space-4)', background: '#fef2f2', color: '#dc2626', fontSize: 'var(--font-size-xs)' }}>
          {error}
        </div>
      )}

      <div className="email-page__body" style={{ flexDirection: 'column', padding: 'var(--space-4) var(--space-6)', overflow: 'auto' }}>
        {loading ? (
          <div className="email-list__empty"><Loader2 size={24} className="spin" /> Loading...</div>
        ) : tab === 'users' ? (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'var(--font-size-sm)' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border-color)', textAlign: 'left' }}>
                <th style={{ padding: 'var(--space-2)' }}>Username</th>
                <th style={{ padding: 'var(--space-2)' }}>Role</th>
                <th style={{ padding: 'var(--space-2)' }}>Active</th>
                <th style={{ padding: 'var(--space-2)' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ padding: 'var(--space-2)' }}>{u.display_name || u.username}</td>
                  <td style={{ padding: 'var(--space-2)' }}>
                    <select
                      value={u.role}
                      onChange={e => handleUpdateUser(u.id, { role: e.target.value })}
                      style={{ padding: '2px 4px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
                    >
                      <option value="admin">Admin</option>
                      <option value="adult">Adult</option>
                      <option value="child">Child</option>
                      <option value="guardian">Guardian</option>
                    </select>
                  </td>
                  <td style={{ padding: 'var(--space-2)' }}>
                    {u.is_active ? <CheckCircle2 size={16} style={{ color: '#059669' }} /> : <XCircle size={16} style={{ color: '#dc2626' }} />}
                  </td>
                  <td style={{ padding: 'var(--space-2)' }}>
                    <button
                      onClick={() => handleUpdateUser(u.id, { is_active: !u.is_active })}
                      style={{ padding: '2px 8px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', cursor: 'pointer', fontSize: 'var(--font-size-xs)' }}
                    >
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'var(--font-size-sm)' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border-color)', textAlign: 'left' }}>
                <th style={{ padding: 'var(--space-2)' }}>Time</th>
                <th style={{ padding: 'var(--space-2)' }}>User</th>
                <th style={{ padding: 'var(--space-2)' }}>Action</th>
                <th style={{ padding: 'var(--space-2)' }}>Resource</th>
                <th style={{ padding: 'var(--space-2)' }}>Allowed</th>
              </tr>
            </thead>
            <tbody>
              {logs.map(l => (
                <tr key={l.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ padding: 'var(--space-2)' }}>{l.created_at ? new Date(l.created_at).toLocaleString() : ''}</td>
                  <td style={{ padding: 'var(--space-2)' }}>{l.user_id?.slice(0, 8)}</td>
                  <td style={{ padding: 'var(--space-2)' }}>{l.action}</td>
                  <td style={{ padding: 'var(--space-2)' }}>{l.resource || '-'}</td>
                  <td style={{ padding: 'var(--space-2)' }}>
                    {l.allowed ? <CheckCircle2 size={14} style={{ color: '#059669' }} /> : <XCircle size={14} style={{ color: '#dc2626' }} />}
                  </td>
                </tr>
              ))}
              {logs.length === 0 && (
                <tr><td colSpan={5} style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>No audit logs yet</td></tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

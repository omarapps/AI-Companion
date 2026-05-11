import React, { useState } from 'react'
import { LogIn, UserPlus, Loader2 } from 'lucide-react'
import * as adminApi from '../api/admin'

interface LoginPageProps {
  onLogin: (token: string, user: any) => void
}

export function LoginPage({ onLogin }: LoginPageProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      if (mode === 'login') {
        const result = await adminApi.login(username, password)
        localStorage.setItem('auth_token', result.token)
        localStorage.setItem('auth_user', JSON.stringify(result))
        onLogin(result.token, result)
      } else {
        await adminApi.register(username, password)
        setMode('login')
        setError('Account created! Please log in.')
      }
    } catch (err: any) {
      setError(err.message)
    }
    setLoading(false)
  }

  return (
    <div style={{
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      height: '100vh', background: 'var(--bg-secondary)',
    }}>
      <form onSubmit={handleSubmit} style={{
        background: 'var(--bg-primary)', padding: '2rem', borderRadius: 'var(--radius-lg)',
        boxShadow: '0 4px 24px rgba(0,0,0,0.1)', width: 360, maxWidth: '90vw',
      }}>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.5rem' }}>
          {mode === 'login' ? <LogIn size={20} /> : <UserPlus size={20} />}
          {mode === 'login' ? 'Sign In' : 'Create Account'}
        </h2>

        {error && (
          <div style={{
            padding: '0.5rem 1rem', marginBottom: '1rem', borderRadius: 'var(--radius-md)',
            background: error.includes('created') ? '#ecfdf5' : '#fef2f2',
            color: error.includes('created') ? '#059669' : '#dc2626',
            fontSize: 'var(--font-size-sm)',
          }}>{error}</div>
        )}

        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.25rem', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>Username</label>
          <input
            style={{ width: '100%', padding: '0.5rem 0.75rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
            value={username} onChange={e => setUsername(e.target.value)} required
          />
        </div>
        <div style={{ marginBottom: '1.5rem' }}>
          <label style={{ display: 'block', marginBottom: '0.25rem', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>Password</label>
          <input
            type="password"
            style={{ width: '100%', padding: '0.5rem 0.75rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}
            value={password} onChange={e => setPassword(e.target.value)} required
          />
        </div>

        <button type="submit" disabled={loading} style={{
          width: '100%', padding: '0.5rem', borderRadius: 'var(--radius-md)',
          background: 'var(--color-primary-600)', color: 'white', border: 'none',
          cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem',
          opacity: loading ? 0.6 : 1,
        }}>
          {loading && <Loader2 size={16} className="spin" />}
          {mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>

        <div style={{ marginTop: '1rem', textAlign: 'center', fontSize: 'var(--font-size-sm)' }}>
          {mode === 'login' ? (
            <span>Don't have an account? <button type="button" onClick={() => { setMode('register'); setError('') }} style={{ background: 'none', border: 'none', color: 'var(--color-primary-600)', cursor: 'pointer', textDecoration: 'underline' }}>Register</button></span>
          ) : (
            <span>Already have an account? <button type="button" onClick={() => { setMode('login'); setError('') }} style={{ background: 'none', border: 'none', color: 'var(--color-primary-600)', cursor: 'pointer', textDecoration: 'underline' }}>Sign In</button></span>
          )}
        </div>

        <div style={{ marginTop: '0.5rem', textAlign: 'center', fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
          Default admin: admin / admin123
        </div>
      </form>
    </div>
  )
}

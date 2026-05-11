import { API_BASE_URL } from '../utils/constants'

function getToken(): string {
  return localStorage.getItem('auth_token') || ''
}

function headers() {
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${getToken()}`,
  }
}

export async function login(username: string, password: string) {
  const res = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) throw new Error((await res.json()).detail || 'Login failed')
  return res.json()
}

export async function register(username: string, password: string, role?: string) {
  const res = await fetch(`${API_BASE_URL}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password, role }),
  })
  if (!res.ok) throw new Error((await res.json()).detail || 'Registration failed')
  return res.json()
}

export async function getMe() {
  const res = await fetch(`${API_BASE_URL}/auth/me`, { headers: headers() })
  if (!res.ok) return null
  return res.json()
}

export async function fetchUsers() {
  const res = await fetch(`${API_BASE_URL}/admin/users`, { headers: headers() })
  if (!res.ok) throw new Error('Failed to fetch users')
  return res.json()
}

export async function updateUser(userId: string, data: any) {
  const res = await fetch(`${API_BASE_URL}/admin/users/${userId}`, {
    method: 'PATCH',
    headers: headers(),
    body: JSON.stringify(data),
  })
  if (!res.ok) throw new Error('Failed to update user')
  return res.json()
}

export async function fetchAuditLogs(limit = 100, offset = 0, userId?: string) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  if (userId) params.set('user_id', userId)
  const res = await fetch(`${API_BASE_URL}/admin/audit?${params}`, { headers: headers() })
  if (!res.ok) throw new Error('Failed to fetch audit logs')
  return res.json()
}

export async function checkMessage(message: string, token?: string) {
  const tok = token || getToken()
  const res = await fetch(`${API_BASE_URL}/chat/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(tok ? { 'Authorization': `Bearer ${tok}` } : {}) },
    body: JSON.stringify({ message }),
  })
  return res.json()
}

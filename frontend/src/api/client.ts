import { API_BASE_URL } from '../utils/constants'

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public details?: Record<string, unknown>,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function handleResponse(response: Response): Promise<unknown> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const err = body?.error || {}
    throw new ApiError(
      err.code || 'HTTP_ERROR',
      err.message || `HTTP ${response.status}`,
      err.details,
    )
  }
  return response.json()
}

export async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Accept': 'application/json' },
  })
  return handleResponse(response) as Promise<T>
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  return handleResponse(response) as Promise<T>
}

export async function patch<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  return handleResponse(response) as Promise<T>
}

export async function del<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'DELETE',
    headers: { 'Accept': 'application/json' },
  })
  return handleResponse(response) as Promise<T>
}

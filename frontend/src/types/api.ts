export interface HealthResponse {
  status: string
  version: string
  uptime_seconds: number
  providers: Record<string, { status: string; latency_ms?: number; error?: string }>
}

export interface ApiError {
  code: string
  message: string
  details?: Record<string, unknown>
}

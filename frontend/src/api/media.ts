import { API_BASE_URL } from '../utils/constants'

export interface TranscribeResult {
  text: string
  language: string
  confidence: number
  duration_seconds: number
  model_used: string
  processing_time_ms: number
}

export async function transcribeAudio(blob: Blob, language?: string): Promise<TranscribeResult> {
  const formData = new FormData()
  formData.append('audio', blob, 'recording.webm')
  if (language) formData.append('language', language)

  const response = await fetch(`${API_BASE_URL}/media/transcribe`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err?.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

export interface AnalyzeImageResult {
  description: string
  extracted_text?: string
  image_id: string
  thumbnail_url: string
  model_used: string
  processing_time_ms: number
}

export interface FileUploadResult {
  file_id: string
  filename: string
  mime_type: string
  size_bytes: number
  pages?: number
  extracted_text_preview: string
  total_characters: number
  chunks: number
  processing_time_ms: number
}

export async function uploadFile(file: File, onProgress?: (pct: number) => void): Promise<FileUploadResult> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${API_BASE_URL}/media/upload`)

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100))
      }
    }

    xhr.onload = () => {
      if (xhr.status === 200) {
        resolve(JSON.parse(xhr.responseText))
      } else {
        try { reject(new Error(JSON.parse(xhr.responseText).detail || `HTTP ${xhr.status}`)) }
        catch { reject(new Error(`HTTP ${xhr.status}`)) }
      }
    }

    xhr.onerror = () => reject(new Error('Network error'))

    const formData = new FormData()
    formData.append('file', file)
    xhr.send(formData)
  })
}

export async function analyzeImage(image: Blob, prompt?: string, extractText?: boolean): Promise<AnalyzeImageResult> {
  const formData = new FormData()
  formData.append('image', image, 'image.png')
  if (prompt) formData.append('prompt', prompt)
  if (extractText) formData.append('extract_text', 'true')

  const response = await fetch(`${API_BASE_URL}/media/analyze-image`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err?.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

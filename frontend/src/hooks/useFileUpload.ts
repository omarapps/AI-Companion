import { useState, useCallback, useRef } from 'react'
import { uploadFile, analyzeImage } from '../api/media'

export interface PendingFile {
  id: string
  file: File
  name: string
  type: 'image' | 'document'
  previewUrl?: string
  uploadProgress: number
  status: 'pending' | 'uploading' | 'processing' | 'ready' | 'error'
  errorMessage?: string
  result?: { text: string }
}

const IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/bmp']
const DOC_TYPES = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'text/plain', 'text/markdown', 'text/csv', 'text/html',
]

export function useFileUpload() {
  const [files, setFiles] = useState<PendingFile[]>([])
  const [isDragging, setIsDragging] = useState(false)
  const dragCounter = useRef(0)

  const addFiles = useCallback((newFiles: FileList | File[]) => {
    const pending: PendingFile[] = Array.from(newFiles)
      .filter(f => [...IMAGE_TYPES, ...DOC_TYPES].includes(f.type) || /\.(txt|md|csv|json|log|yaml|yml)$/i.test(f.name))
      .map(f => ({
        id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        file: f,
        name: f.name,
        type: IMAGE_TYPES.includes(f.type) ? 'image' as const : 'document' as const,
        previewUrl: IMAGE_TYPES.includes(f.type) ? URL.createObjectURL(f) : undefined,
        uploadProgress: 0,
        status: 'pending' as const,
      }))
    setFiles(prev => [...prev, ...pending].slice(0, 5))
  }, [])

  const removeFile = useCallback((id: string) => {
    setFiles(prev => {
      const file = prev.find(f => f.id === id)
      if (file?.previewUrl) URL.revokeObjectURL(file.previewUrl)
      return prev.filter(f => f.id !== id)
    })
  }, [])

  const clearFiles = useCallback(() => {
    setFiles(prev => {
      prev.forEach(f => { if (f.previewUrl) URL.revokeObjectURL(f.previewUrl) })
      return []
    })
  }, [])

  const uploadAll = useCallback(async (): Promise<string[]> => {
    const texts: string[] = []
    for (const f of files) {
      if (f.status === 'ready') {
        texts.push(f.result?.text || '')
        continue
      }
      setFiles(prev => prev.map(p => p.id === f.id ? { ...p, status: 'uploading' as const } : p))
      try {
        if (f.type === 'image') {
          setFiles(prev => prev.map(p => p.id === f.id ? { ...p, status: 'processing' as const } : p))
          const result = await analyzeImage(f.file, 'Describe this image and extract ALL visible text exactly as written.', true)
          const parts = [`[Image: ${f.name}]`]
          if (result.description) parts.push(result.description)
          if (result.extracted_text) parts.push(`[Extracted Text from Image]\n${result.extracted_text}`)
          texts.push(parts.join('\n\n'))
        } else {
          const result = await uploadFile(f.file, (pct) => {
            setFiles(prev => prev.map(p => p.id === f.id ? { ...p, uploadProgress: pct } : p))
          })
          texts.push(`[Document: ${f.name}]\n${result.extracted_text_preview}`)
        }
        setFiles(prev => prev.map(p => p.id === f.id ? { ...p, status: 'ready' as const } : p))
      } catch (e: any) {
        setFiles(prev => prev.map(p => p.id === f.id ? { ...p, status: 'error' as const, errorMessage: e.message } : p))
      }
    }
    return texts
  }, [files])

  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounter.current++
    if (e.dataTransfer.types?.includes('Files')) {
      setIsDragging(true)
    }
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    dragCounter.current--
    if (dragCounter.current <= 0) {
      dragCounter.current = 0
      setIsDragging(false)
    }
  }, [])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)
    dragCounter.current = 0
    if (e.dataTransfer.files) {
      addFiles(e.dataTransfer.files)
    }
  }, [addFiles])

  const hasErrors = useCallback((): number => {
    return files.filter(f => f.status === 'error').length
  }, [files])

  return {
    files, isDragging, addFiles, removeFile, clearFiles, uploadAll, hasErrors,
    handleDragEnter, handleDragLeave, handleDragOver, handleDrop,
  }
}

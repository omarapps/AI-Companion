import React, { useState, useRef, useCallback } from 'react'
import { Send, Image as ImageIcon, X, FileText, Loader2, Upload, AlertCircle } from 'lucide-react'
import { MAX_MESSAGE_LENGTH } from '../../utils/constants'
import { VoiceRecorder } from './VoiceRecorder'
import { useFileUpload } from '../../hooks/useFileUpload'
import '../../styles/voice.css'

interface ChatInputProps {
  onSend: (message: string) => void
  disabled: boolean
}

export function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [input, setInput] = useState('')
  const [analyzing, setAnalyzing] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const {
    files, isDragging, addFiles, removeFile, clearFiles, uploadAll, hasErrors,
    handleDragEnter, handleDragLeave, handleDragOver, handleDrop,
  } = useFileUpload()

  const handleSend = useCallback(async () => {
    if (disabled || analyzing) return
    const text = input.trim()
    if (!text && files.length === 0) return

    if (files.length > 0) {
      setAnalyzing(true)
      setUploadError(null)
      try {
        const texts = await uploadAll()
        const failedCount = hasErrors()
        const fileContext = texts.filter(Boolean).join('\n\n')

        if (failedCount === files.length) {
          setUploadError('All files failed to upload. Check the connection and try again.')
          setAnalyzing(false)
          return
        }

        if (failedCount > 0) {
          setUploadError(`${failedCount} file(s) failed to upload. Sending the rest...`)
        }

        const fullMessage = text ? `${text}\n\n${fileContext}` : fileContext
        if (fullMessage.trim()) {
          onSend(fullMessage)
          clearFiles()
        }
      } catch {
        if (text) onSend(text)
      } finally {
        setAnalyzing(false)
      }
    } else {
      onSend(text)
    }

    setInput('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }, [input, disabled, analyzing, files, onSend, clearFiles, uploadAll, hasErrors])

  const handleTranscription = useCallback((text: string) => {
    setInput(prev => prev ? `${prev}\n${text}` : text)
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 150)}px`
    }
  }, [])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 150)}px`
    }
  }

  const handlePaste = useCallback((e: React.ClipboardEvent) => {
    const items = e.clipboardData.items
    const imageFiles: File[] = []
    for (let i = 0; i < items.length; i++) {
      const item = items[i]
      if (item.type.startsWith('image/')) {
        const file = item.getAsFile()
        if (file) imageFiles.push(file)
      }
    }
    if (imageFiles.length > 0) {
      e.preventDefault()
      addFiles(imageFiles as unknown as FileList)
    }
  }, [addFiles])

  const handleImageSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      addFiles(e.target.files)
      e.target.value = ''
    }
  }

  const nearLimit = input.length > MAX_MESSAGE_LENGTH * 0.9

  const fileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes}B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)}KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)}MB`
  }

  return (
    <div
      className="chat-input"
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
    >
      {isDragging && (
        <div className="chat-input__dropzone">
          <Upload size={48} />
          <p>Drop files here</p>
        </div>
      )}

      {files.length > 0 && (
        <div className="chat-input__attachments">
          {files.map(f => (
            <div key={f.id} className={`chat-input__file-card chat-input__file-card--${f.status}`}>
              {f.type === 'image' && f.previewUrl ? (
                <img src={f.previewUrl} alt={f.name} className="chat-input__file-thumb" />
              ) : (
                <div className="chat-input__file-icon"><FileText size={24} /></div>
              )}
              <div className="chat-input__file-info">
                <span className="chat-input__file-name">{f.name}</span>
                <span className="chat-input__file-size">{fileSize(f.file.size)}</span>
              </div>
              {f.status === 'uploading' && (
                <div className="chat-input__file-progress">
                  <div className="chat-input__file-progress-bar" style={{ width: `${f.uploadProgress}%` }} />
                </div>
              )}
              {f.status === 'processing' && <Loader2 size={14} className="chat-input__file-spinner" />}
              {f.status === 'error' && <span className="chat-input__file-error" title={f.errorMessage}>!</span>}
              {f.status !== 'uploading' && f.status !== 'processing' && (
                <button className="chat-input__file-remove" onClick={() => removeFile(f.id)}><X size={14} /></button>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="chat-input__container">
        <VoiceRecorder onTranscription={handleTranscription} />
        <textarea
          ref={textareaRef}
          className="chat-input__textarea"
          value={input}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          placeholder="Type a message or drop files..."
          rows={1}
          maxLength={MAX_MESSAGE_LENGTH}
          disabled={disabled || analyzing}
          aria-label="Message input"
        />
        <button
          className="chat-input__image"
          onClick={() => fileInputRef.current?.click()}
          disabled={disabled || analyzing}
          aria-label="Upload files"
        >
          <ImageIcon size={20} />
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*,.pdf,.docx,.txt,.md,.csv,.json"
          multiple
          style={{ display: 'none' }}
          onChange={handleImageSelect}
        />
        <button
          className="chat-input__send"
          onClick={handleSend}
          disabled={(!input.trim() && files.length === 0) || disabled || analyzing}
          aria-label="Send message"
        >
          <Send size={20} />
        </button>
      </div>
      {uploadError && (
        <div className="chat-input__upload-error" role="alert">
          <AlertCircle size={14} />
          <span>{uploadError}</span>
          <button className="chat-input__upload-error-dismiss" onClick={() => setUploadError(null)}><X size={14} /></button>
        </div>
      )}
      {analyzing && <div className="chat-input__analyzing">Processing files...</div>}
      {nearLimit && (
        <div className="chat-input__counter">
          {input.length}/{MAX_MESSAGE_LENGTH}
        </div>
      )}
    </div>
  )
}

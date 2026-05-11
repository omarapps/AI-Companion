import React, { useEffect, useRef } from 'react'
import { Mic, Square, Loader2 } from 'lucide-react'
import { useAudioRecorder } from '../../hooks/useAudioRecorder'

interface VoiceRecorderProps {
  onTranscription: (text: string) => void
}

export function VoiceRecorder({ onTranscription }: VoiceRecorderProps) {
  const { state, blob, durationMs, analyserNode, startRecording, stopRecording, reset } = useAudioRecorder()
  const canvasRef = useRef<HTMLCanvasElement>(null)

  // Waveform visualization
  useEffect(() => {
    if (!analyserNode || !canvasRef.current || state !== 'recording') return
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')!
    const node = analyserNode
    const dataArray = new Uint8Array(node.frequencyBinCount)
    let animId: number

    function draw() {
      node.getByteFrequencyData(dataArray)
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      const barWidth = (canvas.width / dataArray.length) * 2.5
      let x = 0
      for (let i = 0; i < dataArray.length; i++) {
        const h = (dataArray[i] / 255) * canvas.height
        ctx.fillStyle = 'var(--color-primary-500, #6366f1)'
        ctx.fillRect(x, canvas.height - h, barWidth - 1, h)
        x += barWidth
      }
      animId = requestAnimationFrame(draw)
    }
    draw()
    return () => cancelAnimationFrame(animId)
  }, [analyserNode, state])

  // Upload blob when recording completes
  useEffect(() => {
    if (state !== 'processing' || !blob) return
    uploadAudio(blob).then(text => {
      if (text) onTranscription(text)
      reset()
    }).catch(() => reset())
  }, [state, blob, onTranscription, reset])

  const formatTime = (ms: number) => {
    const sec = Math.floor(ms / 1000)
    return `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`
  }

  if (state === 'idle') {
    return (
      <button className="voice-btn voice-btn--idle" onClick={startRecording} aria-label="Start recording">
        <Mic size={20} />
      </button>
    )
  }

  if (state === 'recording') {
    return (
      <div className="voice-recording">
        <button className="voice-btn voice-btn--recording" onClick={stopRecording} aria-label="Stop recording">
          <Square size={16} />
        </button>
        <span className="voice-timer">{formatTime(durationMs)}</span>
        <canvas ref={canvasRef} className="voice-waveform" width={120} height={32} />
      </div>
    )
  }

  if (state === 'processing') {
    return (
      <div className="voice-processing">
        <Loader2 size={16} className="voice-spinner" />
        <span className="voice-timer">Transcribing...</span>
      </div>
    )
  }

  return null
}

async function uploadAudio(blob: Blob): Promise<string> {
  const { transcribeAudio } = await import('../../api/media')
  const result = await transcribeAudio(blob)
  return result.text
}

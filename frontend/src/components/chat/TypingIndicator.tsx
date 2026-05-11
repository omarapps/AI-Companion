import React from 'react'

interface TypingIndicatorProps {
  isVisible: boolean
  modelName?: string
}

export function TypingIndicator({ isVisible, modelName }: TypingIndicatorProps) {
  if (!isVisible) return null

  return (
    <div className="typing-indicator" role="status" aria-live="polite">
      <div className="typing-indicator__dots">
        <span className="typing-indicator__dot" />
        <span className="typing-indicator__dot" />
        <span className="typing-indicator__dot" />
      </div>
      <span className="typing-indicator__text">
        AI is thinking{modelName ? ` (${modelName})` : ''}...
      </span>
    </div>
  )
}

import React, { useRef, useEffect } from 'react'
import { MessageBubble } from './MessageBubble'
import { TypingIndicator } from './TypingIndicator'
import type { ChatMessage } from '../../types/chat'

interface MessageListProps {
  messages: ChatMessage[]
  isStreaming: boolean
  selectedModel: string
}

export function MessageList({ messages, isStreaming, selectedModel }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isStreaming])

  if (messages.length === 0) {
    return (
      <div className="message-list message-list--empty">
        <div className="welcome-screen">
          <div className="welcome-screen__icon">🤖</div>
          <h2 className="welcome-screen__title">AI Companion</h2>
          <p className="welcome-screen__subtitle">Your personal digital companion. Start a conversation!</p>
        </div>
      </div>
    )
  }

  return (
    <div className="message-list" role="log" aria-live="polite" aria-label="Chat messages">
      {messages.map(msg => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
      <TypingIndicator isVisible={isStreaming} modelName={selectedModel} />
      <div ref={bottomRef} />
    </div>
  )
}

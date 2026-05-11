import React from 'react'
import { MessageList } from './MessageList'
import { ChatInput } from './ChatInput'
import { useChat } from '../../hooks/useChat'
import type { ChatState } from '../../types/chat'

interface ChatContainerProps {
  state: ChatState
  onSend: (message: string, analyzeImages?: boolean) => void
}

export function ChatContainer({ state, onSend }: ChatContainerProps) {
  return (
    <div className="chat-container">
      <MessageList
        messages={state.messages}
        isStreaming={state.isStreaming}
        selectedModel={state.selectedModel}
      />
      {state.error && (
        <div className="chat-container__error" role="alert">
          {state.error}
        </div>
      )}
      <ChatInput onSend={onSend} disabled={state.isStreaming} />
    </div>
  )
}

import React, { memo } from 'react'
import { User, Bot, Image as ImageIcon, FileText } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ChatMessage } from '../../types/chat'
import { formatTimestamp } from '../../utils/formatters'

interface MessageBubbleProps {
  message: ChatMessage
}

function MessageContent({ content }: { content: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        code({ className, children, ...props }) {
          const isInline = !className
          if (isInline) {
            return <code className="message-bubble__inline-code">{children}</code>
          }
          return (
            <pre className="message-bubble__code-block">
              <code className={className} {...props}>{children}</code>
            </pre>
          )
        },
      }}
    >
      {content}
    </ReactMarkdown>
  )
}

export const MessageBubble = memo(function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user'

  return (
    <div className={`message-bubble message-bubble--${isUser ? 'user' : 'assistant'}`}>
      <div className="message-bubble__avatar">
        {isUser ? <User size={18} /> : <Bot size={18} />}
      </div>
      <div className="message-bubble__content" dir="auto">
        {message.attachments && message.attachments.length > 0 && (
          <div className="message-bubble__attachments">
            {message.attachments.map((att, i) =>
              att.type === 'image' ? (
                att.localUrl || att.thumbnailUrl ? (
                  <img key={i} src={att.localUrl || att.thumbnailUrl!} alt={att.name} className="message-bubble__image" />
                ) : (
                  <div key={i} className="message-bubble__file-card">
                    <ImageIcon size={20} />
                    <span>{att.name}</span>
                  </div>
                )
              ) : (
                <div key={i} className="message-bubble__file-card">
                  <FileText size={20} />
                  <span>{att.name}</span>
                </div>
              )
            )}
          </div>
        )}
        <MessageContent content={message.content} />
        <div className="message-bubble__meta">
          <span className="message-bubble__time">
            {formatTimestamp(message.timestamp)}
          </span>
        </div>
      </div>
    </div>
  )
})

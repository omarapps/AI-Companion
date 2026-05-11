import React, { useState } from 'react'
import { Header } from './Header'
import { Sidebar } from './Sidebar'

interface MainLayoutProps {
  children: React.ReactNode
  selectedModel: string
  onModelChange: (model: string) => void
  theme: 'dark' | 'light'
  onToggleTheme: () => void
  onClearChat: () => void
}

export function MainLayout({ children, selectedModel, onModelChange, theme, onToggleTheme, onClearChat }: MainLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <div className="app-layout">
      <Header
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        selectedModel={selectedModel}
        onModelChange={onModelChange}
        theme={theme}
        onToggleTheme={onToggleTheme}
      />
      <div className="app-layout__body">
        <Sidebar
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          onClearChat={onClearChat}
          selectedModel={selectedModel}
        />
        <main className="app-layout__content">
          {children}
        </main>
      </div>
    </div>
  )
}

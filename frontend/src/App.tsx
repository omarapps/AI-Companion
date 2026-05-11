import React, { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { MainLayout } from './components/layout/MainLayout'
import { ChatContainer } from './components/chat/ChatContainer'
import { MemoryPage } from './pages/MemoryPage'
import { EmailPage } from './pages/EmailPage'
import { CalendarPage } from './pages/CalendarPage'
import { RulesPage } from './pages/RulesPage'
import { SkillsPage } from './pages/SkillsPage'
import { RagPage } from './pages/RagPage'
import { LoginPage } from './pages/LoginPage'
import { AdminPage } from './pages/AdminPage'
import { ErrorBoundary } from './components/common/ErrorBoundary'
import { ChatProvider, useChatContext } from './context/ChatContext'
import { useTheme } from './hooks/useTheme'
import * as adminApi from './api/admin'
import './styles/chat.css'
import './styles/layout.css'
import './styles/memory.css'
import './styles/notifications.css'
import './styles/email.css'

function ChatPage({ onLogout }: { onLogout?: () => void }) {
  const { state, sendMessage, setModel, clearMessages } = useChatContext()
  const { theme, toggleTheme } = useTheme()
  return (
    <MainLayout
      selectedModel={state.selectedModel}
      onModelChange={setModel}
      theme={theme}
      onToggleTheme={toggleTheme}
      onClearChat={clearMessages}
    >
      <ChatContainer state={state} onSend={sendMessage} />
    </MainLayout>
  )
}

function PageWrapper({ children }: { children: React.ReactNode }) {
  const { state, setModel, clearMessages } = useChatContext()
  const { theme, toggleTheme } = useTheme()
  return (
    <MainLayout
      selectedModel={state.selectedModel}
      onModelChange={setModel}
      theme={theme}
      onToggleTheme={toggleTheme}
      onClearChat={clearMessages}
    >
      {children}
    </MainLayout>
  )
}

export default function App() {
  const [authState, setAuthState] = useState<{ token: string; user: any } | null>(null)
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('auth_token')
    const userStr = localStorage.getItem('auth_user')
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr)
        setAuthState({ token, user })
      } catch {
        localStorage.removeItem('auth_token')
        localStorage.removeItem('auth_user')
      }
    }
    setChecking(false)
  }, [])

  const handleLogin = (token: string, user: any) => {
    setAuthState({ token, user })
  }

  const handleLogout = () => {
    localStorage.removeItem('auth_token')
    localStorage.removeItem('auth_user')
    setAuthState(null)
  }

  if (checking) return null

  if (!authState) {
    return <LoginPage onLogin={handleLogin} />
  }

  return (
    <ErrorBoundary>
      <ChatProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<ChatPage />} />
            <Route path="/memory" element={<PageWrapper><MemoryPage /></PageWrapper>} />
            <Route path="/email" element={<PageWrapper><EmailPage /></PageWrapper>} />
            <Route path="/calendar" element={<PageWrapper><CalendarPage /></PageWrapper>} />
            <Route path="/rules" element={<PageWrapper><RulesPage /></PageWrapper>} />
            <Route path="/skills" element={<PageWrapper><SkillsPage /></PageWrapper>} />
            <Route path="/rag" element={<PageWrapper><RagPage /></PageWrapper>} />
            <Route path="/admin" element={<PageWrapper><AdminPage /></PageWrapper>} />
            <Route path="/settings" element={<PageWrapper><div style={{ padding: '2rem', textAlign: 'center', opacity: 0.6 }}><h2>Settings</h2><p>Coming soon</p></div></PageWrapper>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ChatProvider>
    </ErrorBoundary>
  )
}

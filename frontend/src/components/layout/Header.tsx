import React from 'react'
import { Bot, Menu, Moon, Sun } from 'lucide-react'
import { useModels } from '../../hooks/useModels'
import { Dropdown } from '../common/Dropdown'
import { NotificationPanel } from '../notifications/NotificationPanel'
import type { ModelInfo } from '../../types/chat'

interface HeaderProps {
  onToggleSidebar: () => void
  selectedModel: string
  onModelChange: (model: string) => void
  theme: 'dark' | 'light'
  onToggleTheme: () => void
}

export function Header({ onToggleSidebar, selectedModel, onModelChange, theme, onToggleTheme }: HeaderProps) {
  const { models } = useModels()

  const modelOptions = models.map((m: ModelInfo) => ({
    value: m.id,
    label: m.name,
    provider: m.provider,
    badges: m.capabilities,
  }))

  return (
    <header className="header">
      <div className="header__left">
        <button className="header__sidebar-toggle" onClick={onToggleSidebar} aria-label="Toggle sidebar">
          <Menu size={20} />
        </button>
        <div className="header__brand">
          <Bot size={24} className="header__icon" />
          <h1 className="header__title">AI Companion</h1>
        </div>
      </div>
      <div className="header__right">
        <Dropdown
          options={modelOptions}
          value={selectedModel}
          onChange={onModelChange}
          placeholder="Select model"
        />
        <NotificationPanel />
        <button className="header__theme-toggle" onClick={onToggleTheme} aria-label="Toggle theme">
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  )
}

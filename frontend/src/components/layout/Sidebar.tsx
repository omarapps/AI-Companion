import React, { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { Home, Brain, Settings, Trash2, X, Mail, Calendar, GitBranch, Shield, LogOut, Puzzle, Library } from 'lucide-react'
import { useModels } from '../../hooks/useModels'

interface SidebarProps {
  isOpen: boolean
  onClose: () => void
  onClearChat: () => void
  selectedModel: string
}

export function Sidebar({ isOpen, onClose, onClearChat, selectedModel }: SidebarProps) {
  const navigate = useNavigate()
  const location = useLocation()
  const { models, defaultModel } = useModels()
  const currentModel = models.find(m => m.id === selectedModel)

  const navItems = [
    { path: '/', label: 'Home', icon: Home },
    { path: '/memory', label: 'Memory', icon: Brain },
    { path: '/email', label: 'Email', icon: Mail },
    { path: '/calendar', label: 'Calendar', icon: Calendar },
    { path: '/rules', label: 'Rules', icon: GitBranch },
    { path: '/skills', label: 'Skills', icon: Puzzle },
    { path: '/rag', label: 'RAG', icon: Library },
    { path: '/admin', label: 'Admin', icon: Shield },
    { path: '/settings', label: 'Settings', icon: Settings },
  ]

  const handleLogout = () => {
    localStorage.removeItem('auth_token')
    localStorage.removeItem('auth_user')
    window.location.reload()
  }

  return (
    <>
      {isOpen && <div className="sidebar-overlay" onClick={onClose} />}
      <aside className={`sidebar ${isOpen ? 'sidebar--open' : ''}`}>
        <div className="sidebar__header">
          <span className="sidebar__title">AI Companion</span>
          <button className="sidebar__close" onClick={onClose} aria-label="Close sidebar">
            <X size={18} />
          </button>
        </div>
        <nav className="sidebar__nav">
          {navItems.map(item => {
            const Icon = item.icon
            const isActive = location.pathname === item.path
            return (
              <button
                key={item.path}
                className={`sidebar__nav-item ${isActive ? 'sidebar__nav-item--active' : ''}`}
                onClick={() => { navigate(item.path); onClose() }}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </button>
            )
          })}
        </nav>
        <div className="sidebar__section">
          <span className="sidebar__section-title">Actions</span>
          <button className="sidebar__nav-item" onClick={onClearChat}>
            <Trash2 size={18} />
            <span>Clear chat</span>
          </button>
        </div>
        <div className="sidebar__section">
          <span className="sidebar__section-title">Account</span>
          <button className="sidebar__nav-item" onClick={handleLogout}>
            <LogOut size={18} />
            <span>Logout</span>
          </button>
        </div>
        <div className="sidebar__footer">
          <div className="sidebar__status">
            <span className="sidebar__status-dot sidebar__status-dot--online" />
            <span>Connected</span>
          </div>
          <div className="sidebar__model-info">
            <span className="sidebar__model-label">Model:</span>
            <span className="sidebar__model-name">{currentModel?.name || defaultModel}</span>
          </div>
        </div>
      </aside>
    </>
  )
}

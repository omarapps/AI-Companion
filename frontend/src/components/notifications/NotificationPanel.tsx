import React, { useState } from 'react'
import { Bell, BellDot, X, CheckCheck, Info, AlertTriangle, AlertCircle } from 'lucide-react'
import { useNotifications } from '../../hooks/useNotifications'

export function NotificationPanel() {
  const [open, setOpen] = useState(false)
  const { notifications, unread, connected, dismiss, dismissAll } = useNotifications()

  const icon = (category: string) => {
    switch (category) {
      case 'urgent': return <AlertCircle size={16} style={{ color: 'var(--color-error)' }} />
      case 'warning': return <AlertTriangle size={16} style={{ color: 'var(--color-warning)' }} />
      default: return <Info size={16} style={{ color: 'var(--color-primary-400)' }} />
    }
  }

  const priorityClass = (p: number) => {
    if (p >= 3) return 'notif--urgent'
    if (p >= 1) return 'notif--warning'
    return ''
  }

  return (
    <div className="notif-panel">
      <button className="header__notif-btn" onClick={() => setOpen(!open)} aria-label="Notifications">
        {unread > 0 ? <BellDot size={20} /> : <Bell size={20} />}
        {unread > 0 && <span className="notif-badge">{unread > 9 ? '9+' : unread}</span>}
      </button>

      {open && (
        <>
          <div className="notif-overlay" onClick={() => setOpen(false)} />
          <div className="notif-dropdown">
            <div className="notif-dropdown__header">
              <span>Notifications</span>
              {!connected && <span className="notif-offline">Offline</span>}
              {notifications.some(n => !n.dismissed) && (
                <button className="notif-dismiss-all" onClick={dismissAll}>
                  <CheckCheck size={14} /> Dismiss all
                </button>
              )}
            </div>
            <div className="notif-dropdown__body">
              {notifications.length === 0 ? (
                <div className="notif-empty">No notifications</div>
              ) : (
                notifications.map(n => (
                  <div key={n.id} className={`notif-item ${n.dismissed ? 'notif-item--dismissed' : ''} ${priorityClass(n.priority)}`}>
                    <div className="notif-item__icon">{icon(n.category)}</div>
                    <div className="notif-item__content">
                      <div className="notif-item__title">{n.title}</div>
                      <div className="notif-item__body">{n.body}</div>
                    </div>
                    {!n.dismissed && (
                      <button className="notif-item__dismiss" onClick={() => dismiss(n.id)}><X size={14} /></button>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

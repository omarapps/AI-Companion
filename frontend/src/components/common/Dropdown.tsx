import React, { useState, useRef, useEffect } from 'react'

interface DropdownOption {
  value: string
  label: string
  provider?: string
  badges?: string[]
}

interface DropdownProps {
  options: DropdownOption[]
  value: string
  onChange: (value: string) => void
  placeholder?: string
}

export function Dropdown({ options, value, onChange, placeholder = 'Select...' }: DropdownProps) {
  const [isOpen, setIsOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const selected = options.find(o => o.value === value)

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  return (
    <div className="dropdown" ref={ref}>
      <button className="dropdown__trigger" onClick={() => setIsOpen(!isOpen)}>
        <span className="dropdown__label">{selected?.label || placeholder}</span>
        <span className={`dropdown__arrow ${isOpen ? 'dropdown__arrow--open' : ''}`}>▾</span>
      </button>
      {isOpen && (
        <div className="dropdown__menu">
          {options.map(opt => (
            <button
              key={opt.value}
              className={`dropdown__item ${opt.value === value ? 'dropdown__item--selected' : ''}`}
              onClick={() => { onChange(opt.value); setIsOpen(false) }}
            >
              <span className="dropdown__item-label">{opt.label}</span>
              {opt.provider && <span className="dropdown__item-provider">{opt.provider}</span>}
              {opt.badges?.map(b => <span key={b} className="dropdown__badge">{b}</span>)}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

import { useEffect, useRef, useState } from 'react'
import { Monitor, Moon, Sun } from 'lucide-react'

const THEME_OPTIONS = [
  { value: 'dark', label: 'Dark', Icon: Moon },
  { value: 'light', label: 'Light', Icon: Sun },
  { value: 'system', label: 'System', Icon: Monitor },
]

export default function ThemeSwitcher({ preference, onChange }) {
  const [isOpen, setIsOpen] = useState(false)
  const switcherRef = useRef(null)
  const selected = THEME_OPTIONS.find((option) => option.value === preference) || THEME_OPTIONS[0]
  const SelectedIcon = selected.Icon

  useEffect(() => {
    if (!isOpen) return undefined

    function handlePointerDown(event) {
      if (!switcherRef.current?.contains(event.target)) setIsOpen(false)
    }

    function handleKeyDown(event) {
      if (event.key === 'Escape') setIsOpen(false)
    }

    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen])

  return (
    <div ref={switcherRef} className="relative">
      <button
        type="button"
        onClick={() => setIsOpen((open) => !open)}
        className="rm-control flex h-11 w-11 items-center justify-center rounded-xl border border-transparent"
        aria-label={`Appearance: ${selected.label}`}
        aria-expanded={isOpen}
        title={`Appearance: ${selected.label}`}
      >
        <SelectedIcon className="h-[18px] w-[18px]" />
      </button>
      {isOpen && (
        <div
          className="rm-theme-popover absolute right-0 top-full z-50 mt-2 w-40 rounded-xl p-1.5"
          role="group"
          aria-label="Color theme"
        >
          <p className="px-2.5 pb-1.5 pt-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-rm-subtle">
            Appearance
          </p>
          {THEME_OPTIONS.map(({ value, label, Icon }) => (
            <button
              key={value}
              type="button"
              onClick={() => {
                onChange(value)
                setIsOpen(false)
              }}
              className={`flex min-h-11 w-full items-center gap-2.5 rounded-lg px-2.5 text-left text-sm transition-colors ${
                preference === value
                  ? 'bg-rm-selection text-rm-cyan'
                  : 'text-rm-ink-soft hover:bg-rm-hover'
              }`}
              aria-pressed={preference === value}
            >
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

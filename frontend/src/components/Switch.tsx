import type { ReactNode } from 'react'
import './Switch.css'

type SwitchProps = {
  label: string // Read aloud by screen readers
  left: ReactNode
  right: ReactNode
  on: boolean // On means that the right side is chosen
  onChange: (on: boolean) => void
}

/** A sliding switch between two choices, such as SV and EN. */
export default function Switch({ label, left, right, on, onChange }: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-label={label}
      aria-checked={on}
      className="switch"
      onClick={() => onChange(!on)}
    >
      <span className="switch-side">{left}</span>
      <span className="switch-track" />
      <span className="switch-side">{right}</span>
    </button>
  )
}

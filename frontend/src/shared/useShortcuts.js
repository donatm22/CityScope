import { useEffect, useEffectEvent } from 'react'

const TYPING = 'input:not([type="range"]), select, textarea'

/** Run an action when its key is pressed, for example `{ b: block, Escape: close }`. */
export function useShortcuts(actions) {
  const press = useEffectEvent((event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return
    if (event.target.closest?.(TYPING)) return
    // Space and Enter already press the focused button.
    if ([' ', 'Enter'].includes(event.key) && event.target.closest?.('button, a')) return
    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key
    const action = actions[key]
    if (!action) return
    event.preventDefault()
    action()
  })

  useEffect(() => {
    const listener = (event) => press(event)
    window.addEventListener('keydown', listener)
    return () => window.removeEventListener('keydown', listener)
  }, [])
}

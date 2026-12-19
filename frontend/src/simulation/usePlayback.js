import { useEffect, useEffectEvent, useMemo, useRef, useState } from 'react'
import { apiGet } from '../shared/api.js'
import { createPlayback } from './playback.js'

// The vehicles move with every frame, but the clock on the page needs fewer updates.
const CLOCK_MS = 100

/**
 * Plays the vehicles of one or two runs on one clock.
 *
 * `runs` is `{ before, after }` with run ids, or null to stop. `draw` gets the
 * vehicles on every frame.
 */
export function usePlayback({ runs, duration, start, draw }) {
  const [time, setTime] = useState(start)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(8)
  const [side, setSide] = useState('after')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const clock = useRef(start)
  const dirty = useRef(true)

  const beforeId = runs?.before
  const afterId = runs?.after
  const sources = useMemo(() => ({
    before: beforeId ? open(beforeId, duration) : null,
    after: afterId ? open(afterId, duration) : null,
  }), [beforeId, afterId, duration])
  const source = sources[side] ?? sources.after

  const step = useEffectEvent((elapsed) => {
    if (!playing && !dirty.current) return
    let vehicles
    try {
      vehicles = source.vehiclesAt(clock.current)
    } catch (failure) {
      setError(failure.message)
      setPlaying(false)
      dirty.current = false
      return
    }
    setLoading(!vehicles)
    if (!vehicles) return
    draw(vehicles)
    dirty.current = false
    if (!playing) return
    clock.current = Math.min(duration - 1, clock.current + elapsed * speed)
    if (clock.current >= duration - 1) setPlaying(false)
  })
  const showTime = useEffectEvent(() => setTime(clock.current))
  const clear = useEffectEvent(() => draw([]))

  useEffect(() => {
    if (!source) return undefined
    dirty.current = true
    let request
    let last = performance.now()
    let shown = 0
    function tick(now) {
      // A tab in the background gets no frames, and the clock must not jump.
      step(Math.min(0.1, (now - last) / 1000))
      last = now
      if (now - shown > CLOCK_MS) {
        shown = now
        showTime()
      }
      request = requestAnimationFrame(tick)
    }
    request = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(request)
      clear()
    }
  }, [source])

  function seek(next) {
    clock.current = Math.max(0, Math.min(duration - 1, next))
    dirty.current = true
    setError(null)
    setTime(clock.current)
  }

  function toggle() {
    if (!playing && clock.current >= duration - 1) seek(0)
    setError(null)
    setPlaying(!playing)
  }

  return {
    time, playing, speed, side, loading, error,
    ended: time >= duration - 1,
    seek, toggle, setSpeed, setSide, setPlaying,
  }
}

function open(runId, duration) {
  return createPlayback(duration, async (from, to) => {
    const path = `/simulation/runs/${runId}/playback?from_s=${from}&to_s=${to}`
    return (await apiGet(path)).frames
  })
}

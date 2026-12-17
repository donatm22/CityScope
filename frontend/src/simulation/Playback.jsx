import { useCallback, useEffect, useRef, useState } from 'react'
import CityMap from '../map/CityMap.jsx'
import { apiGet } from '../shared/api.js'

const sourceId = 'simulation-vehicles'
const frameMs = 1000 / 30

function draw(source, current, next, fraction) {
  const targets = new Map(next?.vehicles.map((vehicle) => [vehicle.vehicle_id, vehicle]))
  source.setData({
    type: 'FeatureCollection',
    features: current.vehicles.map((vehicle) => {
      const target = targets.get(vehicle.vehicle_id) ?? vehicle
      return {
        type: 'Feature',
        properties: {},
        geometry: {
          type: 'Point',
          coordinates: [
            vehicle.longitude + (target.longitude - vehicle.longitude) * fraction,
            vehicle.latitude + (target.latitude - vehicle.latitude) * fraction,
          ],
        },
      }
    }),
  })
}

export default function Playback({ run }) {
  const [frames, setFrames] = useState(null)
  const [map, setMap] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [playing, setPlaying] = useState(false)
  const [ended, setEnded] = useState(false)
  const elapsed = useRef(0)
  const onLoad = useCallback((loaded) => {
    loaded.addSource(sourceId, {
      type: 'geojson',
      data: { type: 'FeatureCollection', features: [] },
    })
    loaded.addLayer({
      id: sourceId,
      source: sourceId,
      type: 'circle',
      paint: { 'circle-radius': 5, 'circle-color': '#0b66df', 'circle-stroke-width': 1,
        'circle-stroke-color': '#fff' },
    })
    setMap(loaded)
  }, [])

  useEffect(() => {
    if (!map || !frames || !playing) return
    if (elapsed.current === 0) {
      const first = frames.find((frame) => frame.vehicles.length).vehicles[0]
      map.jumpTo({ center: [first.longitude, first.latitude] })
    }
    const source = map.getSource(sourceId)
    let index = 0
    let request
    const start = performance.now() - elapsed.current
    let lastTick = -1

    function animate(now) {
      elapsed.current = now - start
      const tick = Math.floor(elapsed.current / frameMs)
      if (tick > lastTick) {
        lastTick = tick
        const seconds = frames[0].time_s + tick / 30
        while (index + 1 < frames.length && frames[index + 1].time_s <= seconds) index++
        const current = frames[index]
        const next = frames[index + 1]
        const fraction = next ? (seconds - current.time_s) / (next.time_s - current.time_s) : 0
        draw(source, current, next, fraction)
        if (!next) {
          setEnded(true)
          setPlaying(false)
          return
        }
      }
      request = requestAnimationFrame(animate)
    }

    request = requestAnimationFrame(animate)
    const stop = () => cancelAnimationFrame(request)
    map.once('remove', stop)
    return () => {
      stop()
      map.off('remove', stop)
    }
  }, [frames, map, playing])

  async function play() {
    if (frames) {
      if (ended) elapsed.current = 0
      setEnded(false)
      setPlaying(true)
      return
    }
    setBusy(true)
    setError('')
    try {
      const chunk = await apiGet(
        `/simulation/runs/${run.run_id}/playback?from_s=0&to_s=${run.duration_s}`,
      )
      if (!chunk.frames.some((frame) => frame.vehicles.length)) {
        throw new Error('Ky simulim nuk ka vetura per riprodhim.')
      }
      if (chunk.frames.some((frame) => frame.vehicles.some((vehicle) =>
        !Number.isFinite(vehicle.longitude) || !Number.isFinite(vehicle.latitude),
      ))) {
        throw new Error('Rrjetit SUMO i mungojne koordinatat gjeografike.')
      }
      setFrames(chunk.frames)
      setPlaying(true)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section aria-label="Riprodhimi ne harte">
      <button type="button" disabled={busy} onClick={playing ? () => setPlaying(false) : play}>
        {playing ? 'Pauzo' : ended ? 'Luaj perseri' : frames ? 'Vazhdo' : 'Luaj simulimin'}
      </button>
      {error && <p role="alert">{error}</p>}
      {frames && <CityMap onLoad={onLoad} />}
    </section>
  )
}

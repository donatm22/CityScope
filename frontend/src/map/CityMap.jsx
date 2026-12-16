import { useEffect, useRef, useState } from 'react'
import { Map } from 'maplibre-gl'
import { addOsmOverlay } from './osmOverlay.js'
import 'maplibre-gl/dist/maplibre-gl.css'
import './CityMap.css'

const initialView = {
  center: [21.164, 42.663],
  zoom: 15.6,
  pitch: 55,
  bearing: -20,
}

export default function CityMap() {
  const container = useRef(null)
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let map
    try {
      map = new Map({
        container: container.current,
        style: 'https://tiles.openfreemap.org/styles/positron',
        ...initialView,
      })
      map.on('error', () => setError('Disa të dhëna të hartës nuk u ngarkuan.'))
      map.once('load', () => {
        const reportOverlayError = () => setError('Detajet e hartës nuk u ngarkuan plotësisht.')
        try {
          addOsmOverlay(map, reportOverlayError)
        } catch {
          reportOverlayError()
        }
        setReady(true)
      })
    } catch {
      setError('Harta nuk mund të hapet. Kontrolloni mbështetjen për WebGL.')
    }
    return () => map?.remove()
  }, [attempt])

  function retry() {
    setError('')
    setReady(false)
    setAttempt((previous) => previous + 1)
  }

  return (
    <section aria-label="Hartë interaktive">
      <div ref={container} className="city-map" />
      {!ready && !error && <p role="status">Duke ngarkuar hartën…</p>}
      {error && (
        <div className="city-map-feedback">
          <p role="status">{error}</p>
          <button type="button" onClick={retry}>Ringarko hartën</button>
        </div>
      )}
    </section>
  )
}

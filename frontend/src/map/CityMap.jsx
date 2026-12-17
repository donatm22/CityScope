import { useEffect, useRef, useState } from 'react'
import { Map, NavigationControl } from 'maplibre-gl'
import { addOsmOverlay } from './osmOverlay.js'
import 'maplibre-gl/dist/maplibre-gl.css'
import './CityMap.css'

const initialView = {
  center: [21.164, 42.663],
  zoom: 15.6,
  pitch: 55,
  bearing: -20,
}

export default function CityMap({ onLoad }) {
  const container = useRef(null)
  const mapRef = useRef(null)
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let map
    let active = true
    try {
      map = new Map({
        container: container.current,
        style: 'https://tiles.openfreemap.org/styles/positron',
        ...initialView,
        maxPitch: 70,
        locale: {
          'Map.Title': 'Hartë interaktive',
          'NavigationControl.ZoomIn': 'Zmadho',
          'NavigationControl.ZoomOut': 'Zvogëlo',
          'NavigationControl.ResetBearing': 'Rivendos drejtimin',
        },
      })
      mapRef.current = map
      map.addControl(new NavigationControl({ visualizePitch: true }), 'top-right')
      map.on('error', () => setError('Disa të dhëna të hartës nuk u ngarkuan.'))
      map.once('load', () => {
        const reportOverlayError = () => setError('Detajet e hartës nuk u ngarkuan plotësisht.')
        try {
          addOsmOverlay(map, reportOverlayError)
        } catch {
          reportOverlayError()
        }
        setReady(true)
        onLoad?.(map)
      })
    } catch {
      queueMicrotask(() => {
        if (active) setError('Harta nuk mund të hapet. Kontrolloni mbështetjen për WebGL.')
      })
    }
    return () => {
      active = false
      mapRef.current = null
      map?.remove()
    }
  }, [attempt, onLoad])

  function togglePitch() {
    const map = mapRef.current
    if (map) map.easeTo({ pitch: map.getPitch() > 1 ? 0 : initialView.pitch })
  }

  function retry() {
    setError('')
    setReady(false)
    setAttempt((previous) => previous + 1)
  }

  return (
    <section aria-label="Hartë interaktive">
      <div className="city-map-frame">
        <div ref={container} className="city-map" />
        {ready && (
          <button className="city-map-pitch" type="button" onClick={togglePitch}>
            Ndrysho pjerrësinë
          </button>
        )}
      </div>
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

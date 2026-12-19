import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { Map, NavigationControl } from 'maplibre-gl'
import Button from '../shared/Button.jsx'
import { cityStyle, STYLE_URL } from './cityStyle.js'
import { addOsmOverlay } from './osmOverlay.js'
import { addRoadLayers, ROAD_HIT_LAYER } from './roadLayers.js'
import 'maplibre-gl/dist/maplibre-gl.css'
import './CityMap.css'

const initialView = {
  // Between Rrethi i Madh and the center, so that both are visible.
  center: [21.1532, 42.6574],
  zoom: 14.3,
  pitch: 45,
  bearing: -14,
}

/**
 * The city with the roads that can be simulated.
 *
 * `onReady` gets `{ map, layers }`, or null when the map is closed. `onHover`
 * and `onClick` get the id of a road, or null beside the roads.
 */
export default function CityMap({ geojson, padding, onReady, onHover, onClick }) {
  const container = useRef(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const ready = useEffectEvent((value) => onReady(value))
  const hover = useEffectEvent((id) => onHover(id))
  const click = useEffectEvent((id, position) => onClick(id, position))
  const firstPadding = useEffectEvent(() => padding)

  useEffect(() => {
    let map
    let active = true
    try {
      map = new Map({
        container: container.current,
        ...initialView,
        maxPitch: 70,
        minZoom: 12,
        attributionControl: { compact: true },
        locale: {
          'Map.Title': 'Harta e qytetit',
          'NavigationControl.ZoomIn': 'Zmadho',
          'NavigationControl.ZoomOut': 'Zvogelo',
          'NavigationControl.ResetBearing': 'Kthe veriun lart',
          'AttributionControl.ToggleAttribution': 'Burimet e hartes',
        },
      })
      map.setPadding(firstPadding())
      map.setStyle(STYLE_URL, { transformStyle: (_, style) => cityStyle(style) })
      map.addControl(new NavigationControl({ visualizePitch: true }), 'bottom-right')
      const reportError = () => active && setError('Nje pjese e hartes nuk u ngarkua.')
      map.on('error', reportError)
      map.once('load', () => {
        try {
          addOsmOverlay(map, reportError)
        } catch {
          reportError()
        }
        const layers = addRoadLayers(map, geojson)
        map.on('mousemove', (event) => {
          const id = roadAt(map, event.point)
          map.getCanvas().style.cursor = id ? 'pointer' : ''
          hover(id)
        })
        map.on('mouseout', () => hover(null))
        map.on('click', (event) => click(roadAt(map, event.point), event.lngLat))
        ready({ map, layers })
      })
    } catch {
      queueMicrotask(() => {
        if (active) setError('Harta nuk mund te hapet. Kontrollo nese shfletuesi e ka WebGL.')
      })
    }
    return () => {
      active = false
      ready(null)
      map?.remove()
    }
  }, [attempt, geojson])

  return (
    <div className="city-map-frame">
      <div ref={container} className="city-map" />
      {error && (
        <div className="city-map-error" role="status">
          <p>{error}</p>
          <Button onClick={() => {
            setError('')
            setAttempt((previous) => previous + 1)
          }}>Ringarko harten</Button>
        </div>
      )}
    </div>
  )
}

function roadAt(map, point) {
  // Near a junction the point can touch many roads, so the nearest one is meant.
  const roads = map.queryRenderedFeatures(point, { layers: [ROAD_HIT_LAYER] })
    .map(({ properties, geometry }) => {
      const lines = geometry.type === 'LineString' ? [geometry.coordinates] : geometry.coordinates
      const distances = lines.map((line) => (
        distanceToLine(point, line.map((position) => map.project(position)))
      ))
      return { id: properties.id, distance: Math.min(...distances) }
    })
  return roads.sort((a, b) => a.distance - b.distance)[0]?.id ?? null
}

function distanceToLine(point, line) {
  return Math.min(...line.slice(1).map((end, index) => {
    const start = line[index]
    const [dx, dy] = [end.x - start.x, end.y - start.y]
    const along = (point.x - start.x) * dx + (point.y - start.y) * dy
    const part = Math.max(0, Math.min(1, along / (dx * dx + dy * dy || 1)))
    return Math.hypot(point.x - start.x - dx * part, point.y - start.y - dy * part)
  }))
}

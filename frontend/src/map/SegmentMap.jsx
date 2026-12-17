import { useCallback, useState } from 'react'
import CityMap from './CityMap.jsx'

const layer = 'sumo-segments'
const highlight = 'sumo-segment-selected'

export default function SegmentMap({ onSelect }) {
  const [segment, setSegment] = useState(null)
  const onLoad = useCallback((map) => {
    map.addSource(layer, { type: 'geojson', data: '/api/road-network/segments' })
    map.addLayer({
      id: layer, source: layer, type: 'line',
      paint: { 'line-color': '#2b6093', 'line-width': 5, 'line-opacity': 0.65 },
    })
    map.addLayer({
      id: highlight, source: layer, type: 'line',
      filter: ['==', ['get', 'id'], ''],
      paint: { 'line-color': '#ed6025', 'line-width': 7 },
    })
    map.on('click', layer, ({ features }) => {
      const selected = features?.[0]?.properties
      if (!selected) return
      map.setFilter(highlight, ['==', ['get', 'id'], selected.id])
      setSegment(selected)
    })
    map.on('mouseenter', layer, () => { map.getCanvas().style.cursor = 'pointer' })
    map.on('mouseleave', layer, () => { map.getCanvas().style.cursor = '' })
  }, [])

  return (
    <>
      <CityMap onLoad={onLoad} />
      <p role="status">{segment ? `${segment.name || 'Segmenti'} · ${segment.id}` : 'Kliko nje segment ne harte.'}</p>
      {segment && onSelect && (
        <>
          <button type="button" onClick={() => onSelect('origin_edge_id', segment.id)}>Perdor si nisje</button>{' '}
          <button type="button" onClick={() => onSelect('destination_edge_id', segment.id)}>Perdor si destinacion</button>{' '}
          <button type="button" onClick={() => onSelect('segment_id', segment.id)}>Perdor per kufizim</button>
        </>
      )}
    </>
  )
}

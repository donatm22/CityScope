import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Popup } from 'maplibre-gl'

/** React content at a place on the map. It stays clear of the side panels. */
export default function MapPopup({ map, position, padding, children }) {
  const [content] = useState(() => document.createElement('div'))

  useEffect(() => {
    const popup = new Popup({
      className: 'road-popup',
      closeButton: false,
      closeOnClick: false,
      maxWidth: 'none',
      offset: 14,
      padding,
    })
    popup.setLngLat(position).setDOMContent(content).addTo(map)
    return () => popup.remove()
  }, [map, position, padding, content])

  return createPortal(children, content)
}

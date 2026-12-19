import { useEffect, useRef } from 'react'
import { lengthOf, roadsInScope } from '../map/roads.js'
import Icon from '../shared/Icon.jsx'
import Segmented from '../shared/Segmented.jsx'
import { CLOSURE, SPEED } from './design.js'
import { formatLength } from './formatLength.js'

const SCOPES = [['segment', 'Pjesa'], ['block', 'Blloku'], ['street', 'Rruga']]

/** What the user can do with the clicked road. It is shown beside the road. */
export default function RoadCard({
  road, roads, scope, bothDirections, vehiclesPerHour, measured,
  onScope, onBothDirections, onMeasure, onOpen, onFlow, onClose,
}) {
  const card = useRef(null)
  useEffect(() => card.current.focus({ preventScroll: true }), [road.id])

  return (
    <div className="road-card" role="dialog" aria-label={road.name} tabIndex={-1} ref={card}>
      <header>
        <h2>{road.name}</h2>
        <button type="button" className="icon-button" aria-label="Mbyll dritaren" onClick={onClose}>
          <Icon name="close" />
        </button>
      </header>
      <p className="road-card-traffic">
        {vehiclesPerHour
          ? `Rreth ${vehiclesPerHour.toLocaleString('de-DE')} vetura ne ore`
          : 'Ketu nuk kalon trafiku kryesor'}
      </p>
      <Segmented
        label="Sa prej rruges"
        value={scope}
        onChange={onScope}
        options={SCOPES.map(([value, label]) => ({
          value,
          label: (
            <>
              {label}{' '}
              <small>{formatLength(lengthOf(roads, roadsInScope(roads, road.id, value, bothDirections)))}</small>
            </>
          ),
          disabled: value === 'street' && !road.named,
        }))}
      />
      <label className="check">
        <input
          type="checkbox"
          checked={bothDirections || scope === 'street'}
          disabled={scope === 'street'}
          onChange={(event) => onBothDirections(event.target.checked)}
        />
        Te dy drejtimet
      </label>
      <div className="road-card-actions">
        {measured !== CLOSURE && (
          <button type="button" className="action action-close" onClick={() => onMeasure(CLOSURE)}>
            <Icon name="block" /> Mbylle <kbd className="key" aria-hidden="true">B</kbd>
          </button>
        )}
        {measured !== SPEED && (
          <button type="button" className="action action-slow" onClick={() => onMeasure(SPEED)}>
            <Icon name="slow" /> Ule shpejtesine <kbd className="key" aria-hidden="true">S</kbd>
          </button>
        )}
        {measured && (
          <button type="button" className="action" onClick={onOpen}>
            <Icon name="check" /> Hape prape
          </button>
        )}
        <button type="button" className="action" onClick={onFlow}>
          <Icon name="route" /> Nis trafik prej ketu <kbd className="key" aria-hidden="true">T</kbd>
        </button>
      </div>
    </div>
  )
}

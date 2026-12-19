import { lengthOf } from '../map/roads.js'
import Icon from '../shared/Icon.jsx'
import { RangeSlider, Slider } from '../shared/Slider.jsx'
import { clock } from '../shared/time.js'
import {
  CLOSURE,
  measures,
  SPEED,
  STEP_S,
  withMeasureChange,
  withoutMeasures,
} from './design.js'
import { formatLength } from './formatLength.js'

/** The closures and speed reductions of the scenario. */
export default function MeasureList({ design, roads, change, onFocus, onHover }) {
  const items = measures(design, roads)

  if (!items.length) {
    return (
      <div className="empty">
        <svg viewBox="0 0 120 72" aria-hidden="true">
          <path className="empty-road" d="M-6 52 126 24M30-6l12 84M86-6l10 84" />
          <path className="empty-closed" d="m38 42.7 52-11" />
          <path className="empty-pointer" d="m64 40 9 19 3-7 7.5-2.2z" />
        </svg>
        <h3>Kliko nje rruge ne harte</h3>
        <p>Aty e mbyll ose ia ul shpejtesine. Pastaj shtyp Simulo.</p>
      </div>
    )
  }
  return (
    <ul className="card-list">
      {items.map((item) => (
        <li key={item.id}>
          <MeasureCard
            item={item}
            length={lengthOf(roads, item.segmentIds)}
            duration={design.duration_s}
            onFocus={() => onFocus(item.segmentIds)}
            onHover={onHover}
            onChange={(values) => change((old) => withMeasureChange(old, item.segmentIds, values))}
            onRemove={() => {
              onHover(null)
              change((old) => withoutMeasures(old, item.segmentIds))
            }}
          />
        </li>
      ))}
    </ul>
  )
}

function MeasureCard({ item, length, duration, onFocus, onHover, onChange, onRemove }) {
  const closed = item.type === CLOSURE
  const color = closed ? 'var(--closed)' : 'var(--slow)'
  return (
    <article
      className="card-item"
      onMouseEnter={() => onHover(item.segmentIds)}
      onMouseLeave={() => onHover(null)}
    >
      <header style={{ color }}>
        <Icon name={closed ? 'block' : 'slow'} />
        <h3>
          <button type="button" className="text-button" onClick={onFocus}>{item.name}</button>
          <small>{closed ? 'E mbyllur' : 'Shpejtesi e ulur'} · {formatLength(length)}</small>
        </h3>
        <button type="button" className="icon-button" aria-label={`Hiqe masen te ${item.name}`} onClick={onRemove}>
          <Icon name="close" />
        </button>
      </header>
      <RangeSlider
        label="Prej – deri"
        min={0}
        max={duration}
        step={STEP_S}
        value={[item.start_s, item.end_s]}
        format={clock}
        fill={color}
        onChange={([start_s, end_s]) => onChange({ start_s, end_s })}
      />
      {item.type === SPEED && (
        <Slider
          label="Kufiri i shpejtesise"
          min={5}
          max={50}
          step={5}
          value={item.new_speed_limit_kmh}
          format={(value) => `${value} km/h`}
          fill={color}
          onChange={(new_speed_limit_kmh) => onChange({ new_speed_limit_kmh })}
        />
      )}
      {closed && (
        <label className="check">
          <input
            type="checkbox"
            checked={item.exempt_classes.includes('BUS')}
            onChange={(event) => onChange({ exempt_classes: event.target.checked ? ['BUS'] : [] })}
          />
          Autobuset kalojne
        </label>
      )}
    </article>
  )
}

import { useId } from 'react'

const percent = (value, min, max) => `${((value - min) / (max - min)) * 100}%`

export function Slider({ label, value, min, max, step, format = String, fill, onChange }) {
  const id = useId()
  return (
    <div className="slider">
      <div className="slider-head">
        <label htmlFor={id}>{label}</label>
        <output htmlFor={id}>{format(value)}</output>
      </div>
      <div
        className="slider-track"
        style={{ '--from': '0%', '--to': percent(value, min, max), '--fill': fill }}
      >
        <input
          id={id}
          type="range"
          min={min}
          max={max}
          step={step}
          value={value}
          aria-valuetext={format(value)}
          onChange={(event) => onChange(Number(event.target.value))}
        />
      </div>
    </div>
  )
}

/** Two thumbs on one track. The value is `[start, end]` and they never cross. */
export function RangeSlider({ label, value, min, max, step, format = String, fill, onChange }) {
  const [start, end] = value
  return (
    <div className="slider" role="group" aria-label={label}>
      <div className="slider-head">
        <span>{label}</span>
        <output>{format(start)} – {format(end)}</output>
      </div>
      <div
        className="slider-track slider-range"
        style={{
          '--from': percent(start, min, max), '--to': percent(end, min, max), '--fill': fill,
        }}
      >
        <input
          type="range"
          aria-label="Fillimi"
          aria-valuetext={format(start)}
          min={min}
          max={max}
          step={step}
          value={start}
          // At the far right the start thumb would be stuck under the end thumb.
          style={{ zIndex: start > (min + max) / 2 ? 2 : 1 }}
          onChange={(event) => onChange([Math.min(Number(event.target.value), end - step), end])}
        />
        <input
          type="range"
          aria-label="Fundi"
          aria-valuetext={format(end)}
          min={min}
          max={max}
          step={step}
          value={end}
          style={{ zIndex: 1 }}
          onChange={(event) => onChange([start, Math.max(Number(event.target.value), start + step)])}
        />
      </div>
    </div>
  )
}

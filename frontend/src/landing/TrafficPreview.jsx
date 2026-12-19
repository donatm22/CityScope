import { useEffect, useRef, useState } from 'react'

const number = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 1 })

/** Two recorded simulations, side by side on one clock. */
export default function TrafficPreview() {
  const [preview, setPreview] = useState(null)
  const before = useRef(null)
  const after = useRef(null)

  useEffect(() => {
    let active = true
    import('./preview.json').then((module) => active && setPreview(module.default))
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!preview) return undefined
    const views = [
      prepare(before.current, preview, preview.before, false),
      prepare(after.current, preview, preview.after, true),
    ]
    const length = (preview.frames - 1) * preview.step_s
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      views.forEach((draw) => draw(length / 2))
      return undefined
    }

    let request = 0
    function tick(now) {
      // Four simulated seconds for each real one.
      const time = ((now / 1000) * 4) % length
      views.forEach((draw) => draw(time))
      request = requestAnimationFrame(tick)
    }
    const observer = new IntersectionObserver(([entry]) => {
      cancelAnimationFrame(request)
      if (entry.isIntersecting) request = requestAnimationFrame(tick)
    })
    observer.observe(before.current)
    return () => {
      observer.disconnect()
      cancelAnimationFrame(request)
    }
  }, [preview])

  return (
    <div className="preview">
      <PreviewWindow
        title="Pa mbyllje"
        canvas={before}
        values={preview?.values.before}
        description="Trafiku i pasdites ne Agim Ramadani"
      />
      <PreviewWindow
        title="Agim Ramadani e mbyllur"
        canvas={after}
        values={preview?.values.after}
        description="I njejti trafik kur nje pjese e Agim Ramadanit eshte e mbyllur"
        closed
      />
    </div>
  )
}

function PreviewWindow({ title, canvas, values, description, closed }) {
  return (
    <figure className="preview-window">
      <figcaption>
        <span className="preview-dots" aria-hidden="true"><i /><i /><i /></span>
        <span className={closed ? 'preview-closed' : undefined}>{title}</span>
      </figcaption>
      <canvas ref={canvas} role="img" aria-label={description} />
      <dl>
        <div>
          <dt>Koha e udhetimit</dt>
          <dd>{values ? number.format(values.average_travel_time_s) : '–'} s</dd>
        </div>
        <div>
          <dt>Shpejtesia</dt>
          <dd>{values ? number.format(values.average_speed_kmh) : '–'} km/h</dd>
        </div>
      </dl>
    </figure>
  )
}

/** Draw the roads once and return a function that draws the vehicles at a time. */
function prepare(canvas, preview, tracks, showClosed) {
  const scale = 2
  canvas.width = preview.width * scale
  canvas.height = preview.height * scale
  const context = canvas.getContext('2d')

  const roads = document.createElement('canvas')
  roads.width = canvas.width
  roads.height = canvas.height
  const paint = roads.getContext('2d')
  paint.scale(scale, scale)
  paint.lineCap = 'round'
  paint.lineJoin = 'round'
  for (const [priority, points] of preview.roads) {
    paint.strokeStyle = priority >= 10 ? '#3d4a52' : '#2a3136'
    paint.lineWidth = priority >= 10 ? 7 : 4
    strokeLine(paint, points)
  }
  if (showClosed) {
    paint.strokeStyle = '#ff5a4d'
    paint.lineWidth = 7
    for (const points of preview.closed) strokeLine(paint, points)
  }

  return (time) => {
    context.setTransform(1, 0, 0, 1, 0, 0)
    context.clearRect(0, 0, canvas.width, canvas.height)
    context.drawImage(roads, 0, 0)
    context.scale(scale, scale)
    const frame = time / preview.step_s
    for (const [start, points] of tracks) {
      const position = frame - start
      const index = Math.floor(position)
      if (position < 0 || index * 2 + 3 >= points.length) continue
      const [x1, y1, x2, y2] = points.slice(index * 2, index * 2 + 4)
      const part = position - index
      // A vehicle that moves less than 6 m in 2 s is slower than 11 km/h.
      context.fillStyle = Math.hypot(x2 - x1, y2 - y1) < 6 ? '#ffb224' : '#4db8ff'
      context.beginPath()
      context.arc(x1 + (x2 - x1) * part, y1 + (y2 - y1) * part, 5, 0, Math.PI * 2)
      context.fill()
    }
  }
}

function strokeLine(context, points) {
  context.beginPath()
  for (let index = 0; index < points.length; index += 2) {
    context.lineTo(points[index], points[index + 1])
  }
  context.stroke()
}

import { memo } from 'react'
import { skyline, VIEW } from './skyline.js'

const towers = skyline()

function Skyline() {
  return (
    <svg
      className="skyline"
      viewBox={`0 0 ${VIEW.width} ${VIEW.height}`}
      preserveAspectRatio="xMaxYMax slice"
      aria-hidden="true"
    >
      {towers.flatMap((tower) => tower.walls).map((wall) => (
        <g key={wall.outline}>
          <path className="skyline-wall" d={wall.outline} />
          <path className="skyline-grid" d={wall.grid} />
        </g>
      ))}
    </svg>
  )
}

export default memo(Skyline)

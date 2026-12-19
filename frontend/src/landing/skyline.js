/**
 * A wireframe of towers as a person sees them from the street, looking up.
 * The result is plain SVG path data, sorted so that near towers cover far ones.
 */

export const VIEW = { width: 1440, height: 460 }

const PITCH = (50 * Math.PI) / 180
const FOCAL = 620
const CENTER = { x: 1010, y: 190 }
const EYE = 1.6

/** Project a point (x to the right, y forward, z up, in meters) to the view. */
export function project([x, y, z]) {
  const height = z - EYE
  const depth = y * Math.cos(PITCH) + height * Math.sin(PITCH)
  const rise = height * Math.cos(PITCH) - y * Math.sin(PITCH)
  return [CENTER.x + (FOCAL * x) / depth, CENTER.y - (FOCAL * rise) / depth]
}

// x and y of the near left corner; `turn` rotates the tower around it.
const TOWERS = [
  { x: -74, y: 78, width: 24, depth: 24, height: 96, floors: 24, columns: 6, turn: 0.2 },
  { x: -44, y: 60, width: 19, depth: 20, height: 104, floors: 26, columns: 5, turn: 0.12 },
  { x: -34, y: 104, width: 24, depth: 24, height: 172, floors: 42, columns: 6, turn: 0.1 },
  { x: -17, y: 44, width: 15, depth: 18, height: 96, floors: 26, columns: 5, turn: 0.05 },
  { x: -6, y: 92, width: 22, depth: 22, height: 190, floors: 46, columns: 6, turn: -0.02 },
  { x: 6, y: 54, width: 16, depth: 18, height: 128, floors: 34, columns: 5, turn: -0.06 },
  { x: 22, y: 36, width: 14, depth: 18, height: 78, floors: 22, columns: 5, turn: -0.1 },
  { x: 30, y: 84, width: 22, depth: 24, height: 168, floors: 42, columns: 6, turn: -0.18 },
  { x: 45, y: 52, width: 18, depth: 22, height: 104, floors: 27, columns: 5, turn: -0.2 },
  { x: 74, y: 70, width: 24, depth: 26, height: 120, floors: 30, columns: 6, turn: -0.26 },
  { x: 104, y: 88, width: 28, depth: 26, height: 110, floors: 27, columns: 6, turn: -0.3 },
]

/** Return one entry for each tower, from the farthest to the nearest. */
export function skyline(towers = TOWERS) {
  return towers
    .map((tower) => {
      const base = corners(tower)
      const walls = base
        .map((corner, index) => wall(corner, base[(index + 1) % base.length], tower))
        .filter(Boolean)
      const distance = Math.min(...base.map(([x, y]) => Math.hypot(x, y)))
      return { walls, distance }
    })
    .sort((a, b) => b.distance - a.distance)
}

function corners({ x, y, width, depth, turn }) {
  const cos = Math.cos(turn)
  const sin = Math.sin(turn)
  return [[0, 0], [width, 0], [width, depth], [0, depth]].map(([right, forward]) => [
    x + right * cos - forward * sin,
    y + right * sin + forward * cos,
  ])
}

function wall([x1, y1], [x2, y2], { height, floors, columns }) {
  // The street is at 0, so a wall is seen only if its outside faces the origin.
  if (x1 * (y2 - y1) - y1 * (x2 - x1) >= 0) return null

  let grid = ''
  for (let floor = 1; floor < floors; floor++) {
    const z = (height * floor) / floors
    grid += line([x1, y1, z], [x2, y2, z])
  }
  for (let column = 1; column < columns; column++) {
    const part = column / columns
    const x = x1 + (x2 - x1) * part
    const y = y1 + (y2 - y1) * part
    grid += line([x, y, 0], [x, y, height])
  }
  const outline = [[x1, y1, 0], [x2, y2, 0], [x2, y2, height], [x1, y1, height]]
  return { outline: `M${outline.map(pair).join('L')}Z`, grid }
}

function line(from, to) {
  return `M${pair(from)}L${pair(to)}`
}

function pair(point) {
  return project(point).map((value) => value.toFixed(1)).join(' ')
}

const UNNAMED = 'Rruge pa emer'
const METERS_PER_DEGREE = 111_320
// The two sides of a divided road are separate roads that are close together.
const DIVIDED_ROAD_M = 35

/** Prepare the segments from `/road-network/segments` for lookups by id. */
export function indexRoads({ features }) {
  return new Map(features.map(({ properties, geometry }) => [properties.id, {
    ...properties,
    name: properties.name || UNNAMED,
    named: Boolean(properties.name),
    coordinates: geometry.coordinates,
  }]))
}

/**
 * Return the ids that one click means.
 *
 * `scope` is "segment" (between two junctions), "block" (one piece of the street
 * in OpenStreetMap) or "street". A street always includes both directions.
 */
export function roadsInScope(roads, id, scope, bothDirections) {
  const road = roads.get(id)
  if (!road) return []
  const all = [...roads.values()]
  if (scope === 'street' && road.named) {
    return all.filter((other) => other.name === road.name).map((other) => other.id)
  }

  const block = id.split('#')[0]
  const chosen = scope === 'segment'
    ? [road]
    : all.filter((other) => other.id.split('#')[0] === block)
  const ids = new Set(chosen.map((other) => other.id))
  if (bothDirections) {
    for (const other of chosen) {
      if (roads.has(other.opposite_id)) ids.add(other.opposite_id)
      else if (other.named) {
        all.filter((candidate) => isOtherSide(other, candidate))
          .forEach((candidate) => ids.add(candidate.id))
      }
    }
  }
  return [...ids]
}

/** The length of the street that the ids cover. Two directions count once. */
export function lengthOf(roads, ids) {
  const total = ids.reduce((sum, id) => sum + (roads.get(id)?.length_m ?? 0), 0)
  const chosen = new Set(ids)
  const paired = ids.some((id) => {
    const road = roads.get(id)
    return chosen.has(road?.opposite_id)
      || ids.some((other) => road && isOtherSide(road, roads.get(other)))
  })
  return paired ? total / 2 : total
}

/** Return `[west, south, east, north]` around the ids. */
export function boundsOf(roads, ids) {
  const points = ids.flatMap((id) => roads.get(id)?.coordinates ?? [])
  const longitudes = points.map(([longitude]) => longitude)
  const latitudes = points.map(([, latitude]) => latitude)
  return [
    Math.min(...longitudes), Math.min(...latitudes),
    Math.max(...longitudes), Math.max(...latitudes),
  ]
}

function isOtherSide(road, candidate) {
  if (candidate.name !== road.name || candidate.opposite_id) return false
  const middle = middleOf(candidate)
  const [x, y] = directionOf(candidate)
  const points = road.coordinates
  for (let index = 1; index < points.length; index++) {
    const start = toMeters(points[index - 1], middle)
    const end = toMeters(points[index], middle)
    const direction = [end[0] - start[0], end[1] - start[1]]
    if (direction[0] * x + direction[1] * y >= 0) continue
    if (distanceToOrigin(start, direction) <= DIVIDED_ROAD_M) return true
  }
  return false
}

function middleOf({ coordinates }) {
  const [first, last] = [coordinates[0], coordinates.at(-1)]
  return [(first[0] + last[0]) / 2, (first[1] + last[1]) / 2]
}

function directionOf({ coordinates }) {
  return toMeters(coordinates.at(-1), coordinates[0])
}

function toMeters([longitude, latitude], [originLongitude, originLatitude]) {
  const scale = Math.cos((originLatitude * Math.PI) / 180)
  return [
    (longitude - originLongitude) * METERS_PER_DEGREE * scale,
    (latitude - originLatitude) * METERS_PER_DEGREE,
  ]
}

/** Distance from [0, 0], or Infinity if the point is not beside the line. */
function distanceToOrigin([x, y], [dx, dy]) {
  const squared = dx * dx + dy * dy
  if (squared === 0) return Infinity
  const part = -(x * dx + y * dy) / squared
  if (part < 0 || part > 1) return Infinity
  return Math.hypot(x + dx * part, y + dy * part)
}

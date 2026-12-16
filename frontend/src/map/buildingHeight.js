const defaultHeight = 9
const floorHeight = 3

function positiveNumber(value) {
  const number = Number(value)
  return Number.isFinite(number) && number > 0 ? number : undefined
}

function taggedHeight(value) {
  const match = /^\s*(\d+(?:\.\d+)?)\s*(m|ft)?\s*$/i.exec(String(value))
  if (!match) return undefined
  const metersPerUnit = match[2]?.toLowerCase() === 'ft' ? 0.3048 : 1
  return positiveNumber(Number(match[1]) * metersPerUnit)
}

export function buildingHeight(properties) {
  const levels = positiveNumber(properties['building:levels'])
  // OpenMapTiles converts the OSM height and building:levels tags to meters.
  return positiveNumber(properties.render_height)
    ?? taggedHeight(properties.height)
    ?? (levels ? levels * floorHeight : defaultHeight)
}

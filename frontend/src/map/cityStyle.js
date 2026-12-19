export const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'

const GROUND = '#e3f1f9'
const ROAD = '#f4fafd'
const ROAD_EDGE = '#c9e0ec'
const TEXT = '#3f5560'

// deck.gl draws the buildings, and borders and road numbers are not useful here.
const HIDDEN = /^(building|boundary|highway-shield|road_shield|railway|airport|aeroway)/

/** Give the Positron style the colors of CityScope. */
export function cityStyle(style) {
  return {
    ...style,
    layers: style.layers
      .filter((layer) => !HIDDEN.test(layer.id))
      .map((layer) => {
        const paint = colors(layer)
        return paint ? { ...layer, paint: { ...layer.paint, ...paint } } : layer
      }),
  }
}

function colors({ id, type }) {
  if (type === 'background') return { 'background-color': GROUND }
  if (type === 'symbol') {
    return { 'text-color': TEXT, 'text-halo-color': '#fff', 'text-halo-width': 1.4 }
  }
  if (id === 'water') return { 'fill-color': '#a9d8f2' }
  if (id === 'waterway') return { 'line-color': '#a9d8f2' }
  if (/^(park|landcover)/.test(id)) return { 'fill-color': '#d3ebe6' }
  if (id === 'landuse_residential') return { 'fill-color': GROUND }
  if (id === 'road_area_pier') return { 'fill-color': GROUND }
  if (id === 'road_pier') return { 'line-color': GROUND }
  if (/casing|subtle/.test(id)) return { 'line-color': ROAD_EDGE }
  if (/^(highway|tunnel)/.test(id)) return { 'line-color': ROAD }
  return null
}

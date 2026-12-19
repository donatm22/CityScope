const SOURCE = 'roads'
const VEHICLES = 'vehicles'
const ROUTES = 'routes'
export const ROAD_HIT_LAYER = 'roads-hit'

const state = (name) => ['feature-state', name]
const is = (name) => ['boolean', state(name), false]

const baseWidth = ['match', ['get', 'priority'], 13, 7, 12, 7, 11, 6, 10, 5, 3.5]

/** The width in pixels grows with the zoom. `extra` makes a road thicker. */
function width(extra) {
  const size = ['+', baseWidth, extra]
  return ['interpolate', ['exponential', 1.6], ['zoom'],
    13, ['*', size, 0.35], 16, size, 19, ['*', size, 3.2]]
}

const marked = ['any', ['!=', state('mode'), null], is('highlight'), ['!=', state('delta'), null]]

// A measure is faded while it is not active.
const roadColor = ['case',
  ['all', ['==', state('mode'), 'closed'], is('faded')], '#f5bdb7',
  ['all', ['==', state('mode'), 'slow'], is('faded')], '#fbd9a6',
  ['==', state('mode'), 'closed'], '#e5372a',
  ['==', state('mode'), 'slow'], '#f08a00',
  is('highlight'), '#1499fa',
  ['!=', state('delta'), null],
  ['interpolate', ['linear'], ['number', state('delta'), 0],
    -20, '#0b8457', -1, '#9ad4bb', 1, '#ffd27a', 10, '#f08a00', 40, '#c22114'],
  '#ffffff',
]

const emptyData = { type: 'FeatureCollection', features: [] }

/**
 * Add the roads that can be simulated, the routes and the vehicles.
 *
 * The returned functions change them without loading the roads again.
 */
export function addRoadLayers(map, geojson) {
  const beforeId = map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
  map.addSource(SOURCE, { type: 'geojson', data: geojson, promoteId: 'id' })
  map.addSource(ROUTES, { type: 'geojson', data: emptyData })
  map.addSource(VEHICLES, { type: 'geojson', data: emptyData })

  const line = { type: 'line', source: SOURCE, layout: { 'line-cap': 'round', 'line-join': 'round' } }
  map.addLayer({
    ...line,
    id: 'roads-edge',
    paint: {
      'line-color': ['case', is('highlight'), '#0e0e0e',
        ['>=', ['get', 'priority'], 10], '#3f9ad2', '#8fc4e2'],
      'line-width': width(['case', marked, 5, 2.5]),
    },
  }, beforeId)
  map.addLayer({
    ...line,
    id: 'roads',
    paint: {
      'line-color': roadColor,
      'line-width': width(['case', marked, 2.5, 0]),
    },
  }, beforeId)
  map.addLayer({
    ...line,
    id: 'routes-line',
    source: ROUTES,
    filter: ['==', ['geometry-type'], 'LineString'],
    paint: { 'line-color': '#0b6fc2', 'line-width': 4, 'line-dasharray': [1.5, 1.5] },
  }, beforeId)
  map.addLayer({
    id: 'routes-end',
    source: ROUTES,
    type: 'circle',
    filter: ['==', ['geometry-type'], 'Point'],
    paint: {
      'circle-radius': 7,
      'circle-color': ['case', ['get', 'start'], '#ffffff', '#0b6fc2'],
      'circle-stroke-color': '#0b6fc2',
      'circle-stroke-width': 3,
    },
  }, beforeId)
  map.addLayer({
    id: VEHICLES,
    source: VEHICLES,
    type: 'circle',
    paint: {
      'circle-radius': ['interpolate', ['exponential', 1.6], ['zoom'], 13, 2.8, 16, 4.8, 19, 13],
      'circle-pitch-alignment': 'map',
      // Slower than 10 km/h counts as a queue.
      'circle-color': ['step', ['get', 'speed'], '#f08a00', 2.8, '#0b6fc2'],
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 1.2,
    },
  }, beforeId)
  // A thin road is hard to hit, so this layer is invisible and much wider.
  map.addLayer({
    ...line,
    id: ROAD_HIT_LAYER,
    paint: { 'line-color': '#000', 'line-opacity': 0, 'line-width': width(12) },
  })

  let marks = new Map()
  let highlighted = new Set()

  return {
    /** `next` is a Map from the road id to `{ mode, faded, delta }`. */
    setMarks(next) {
      for (const id of marks.keys()) {
        if (!next.has(id)) {
          map.setFeatureState({ source: SOURCE, id }, { mode: null, faded: false, delta: null })
        }
      }
      for (const [id, { mode = null, faded = false, delta = null }] of next) {
        const old = marks.get(id)
        if (old && old.mode === mode && old.faded === faded && old.delta === delta) continue
        map.setFeatureState({ source: SOURCE, id }, { mode, faded, delta })
      }
      marks = new Map([...next].map(([id, { mode = null, faded = false, delta = null }]) => (
        [id, { mode, faded, delta }]
      )))
    },
    setHighlight(ids) {
      const next = new Set(ids)
      for (const id of highlighted) {
        if (!next.has(id)) map.setFeatureState({ source: SOURCE, id }, { highlight: false })
      }
      for (const id of next) {
        if (!highlighted.has(id)) map.setFeatureState({ source: SOURCE, id }, { highlight: true })
      }
      highlighted = next
    },
    /** `lines` are lists of coordinates. Each one gets a start and an end point. */
    setRoutes(lines) {
      map.getSource(ROUTES).setData({
        type: 'FeatureCollection',
        features: lines.flatMap((coordinates) => [
          feature('LineString', coordinates),
          feature('Point', coordinates[0], { start: true }),
          feature('Point', coordinates.at(-1), { start: false }),
        ]),
      })
    },
    /** `vehicles` are `[longitude, latitude, speed]`. */
    setVehicles(vehicles) {
      map.getSource(VEHICLES).setData({
        type: 'FeatureCollection',
        features: vehicles.map(([longitude, latitude, speed]) => (
          feature('Point', [longitude, latitude], { speed })
        )),
      })
    },
  }
}

function feature(type, coordinates, properties = {}) {
  return { type: 'Feature', properties, geometry: { type, coordinates } }
}

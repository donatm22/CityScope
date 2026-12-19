import { MVTLayer } from '@deck.gl/geo-layers'
import { MapboxOverlay } from '@deck.gl/mapbox'
import mvtWorkerUrl from '@loaders.gl/mvt/mvt-worker.js?url'
import { buildingHeight } from './buildingHeight.js'

function isBuilding({ properties }) {
  return ![true, 1, 'true', '1'].includes(properties.hide_3d)
}

// From far away the edges of many small buildings cover the roads.
const EDGES_ZOOM = 15

/** Draw the buildings in 3D as pale blocks, with blue edges when the map is near. */
export function addOsmOverlay(map, onError) {
  const source = map.getStyle().sources.openmaptiles
  const beforeId = map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
  const buildings = (edges) => new MVTLayer({
    id: 'osm-buildings',
    beforeId,
    data: source.url,
    minZoom: 13,
    maxRequests: 4,
    maxCacheSize: 64,
    loadOptions: { mvt: { layers: ['building'], workerUrl: mvtWorkerUrl } },
    onTileError: onError,
    filled: true,
    extruded: true,
    wireframe: edges,
    getElevation: (feature) => isBuilding(feature) ? buildingHeight(feature.properties) : 0,
    // Mostly flat light, because the default one turns pale blue into grey.
    material: { ambient: 0.92, diffuse: 0.22, shininess: 1, specularColor: [0, 0, 0] },
    getFillColor: [226, 241, 250],
    getLineColor: [132, 196, 236],
  })

  let edges = map.getZoom() >= EDGES_ZOOM
  const overlay = new MapboxOverlay({ interleaved: true, onError, layers: [buildings(edges)] })
  map.addControl(overlay)
  map.on('zoomend', () => {
    const near = map.getZoom() >= EDGES_ZOOM
    if (near === edges) return
    edges = near
    overlay.setProps({ layers: [buildings(edges)] })
  })
}

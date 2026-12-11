import { MVTLayer } from '@deck.gl/geo-layers'
import { MapboxOverlay } from '@deck.gl/mapbox'
import mvtWorkerUrl from '@loaders.gl/mvt/mvt-worker.js?url'
import { buildingHeight } from './buildingHeight.js'

const roadWidths = {
  motorway: 8,
  trunk: 7,
  primary: 6,
  secondary: 5,
  tertiary: 4,
  minor: 3,
  service: 2,
}

function roadWidth({ properties }) {
  if (properties.brunnel === 'tunnel') return 0
  return roadWidths[properties.class] ?? 0
}

function isBuilding({ properties }) {
  return properties.layerName === 'building'
    && ![true, 1, 'true', '1'].includes(properties.hide_3d)
}

export function addOsmOverlay(map, onError) {
  const source = map.getStyle().sources.openmaptiles
  const beforeId = map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
  const overlay = new MapboxOverlay({
    interleaved: true,
    onError,
    layers: [
      new MVTLayer({
        id: 'osm-details',
        beforeId,
        data: source.url,
        minZoom: 13,
        maxRequests: 4,
        maxCacheSize: 64,
        loadOptions: {
          mvt: { layers: ['transportation', 'building'], workerUrl: mvtWorkerUrl },
        },
        onTileError: onError,
        filled: true,
        extruded: true,
        stroked: true,
        getLineWidth: roadWidth,
        getLineColor: [126, 147, 171],
        lineWidthMaxPixels: 5,
        getElevation: (feature) => isBuilding(feature) ? buildingHeight(feature.properties) : 0,
        getFillColor: (feature) => isBuilding(feature) ? [153, 172, 195] : [0, 0, 0, 0],
      }),
    ],
  })
  map.addControl(overlay)
}

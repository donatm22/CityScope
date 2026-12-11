import assert from 'node:assert/strict'
import test from 'node:test'
import { buildingHeight } from './buildingHeight.js'

test('prefers the normalized height supplied by the vector tiles', () => {
  assert.equal(buildingHeight({ render_height: 17.5, height: '20 m', 'building:levels': 4 }), 17.5)
})

test('uses OSM height tags in meters or feet when available', () => {
  assert.equal(buildingHeight({ height: '12.5 m', 'building:levels': 4 }), 12.5)
  assert.equal(buildingHeight({ height: '40 ft' }), 12.192)
})

test('falls back to the level count and then to a default height', () => {
  assert.equal(buildingHeight({ render_height: 0, height: 'unknown', 'building:levels': '5' }), 15)
  assert.equal(buildingHeight({ render_height: -10, 'building:levels': 'invalid' }), 9)
  assert.equal(buildingHeight({}), 9)
})

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { boundsOf, indexRoads, lengthOf, roadsInScope } from './roads.js'

const road = (id, name, coordinates, opposite_id = null) => ({
  properties: { id, name, length_m: 100, lanes: 1, priority: 3, opposite_id },
  geometry: { type: 'LineString', coordinates },
})

const roads = indexRoads({
  features: [
    road('1#0', 'A', [[21, 42], [21, 42.001]], '-1#0'),
    road('1#1', 'A', [[21, 42.001], [21, 42.002]]),
    road('-1#0', 'A', [[21, 42.001], [21, 42]], '1#0'),
    road('9#0', 'A', [[21, 42.1], [21, 42.101]]),
    // A divided road: the second side is about 16 m to the west.
    road('5#0', 'B', [[21.1, 42], [21.1, 42.001]]),
    road('6#0', 'B', [[21.0998, 42.001], [21.0998, 42]]),
    road('7', '', [[21.2, 42], [21.2, 42.001]]),
  ],
})

test('a segment is only the clicked road', () => {
  assert.deepEqual(roadsInScope(roads, '1#0', 'segment', false), ['1#0'])
  assert.deepEqual(roadsInScope(roads, 'missing', 'segment', true), [])
})

test('both directions add the opposite road', () => {
  assert.deepEqual(roadsInScope(roads, '1#0', 'segment', true), ['1#0', '-1#0'])
})

test('both directions add the other side of a divided road', () => {
  assert.deepEqual(roadsInScope(roads, '5#0', 'segment', true), ['5#0', '6#0'])
})

test('a block is one piece of the street', () => {
  assert.deepEqual(roadsInScope(roads, '1#1', 'block', false), ['1#0', '1#1'])
})

test('a street is every road with the same name', () => {
  assert.deepEqual(roadsInScope(roads, '1#0', 'street', false), ['1#0', '1#1', '-1#0', '9#0'])
  assert.deepEqual(roadsInScope(roads, '7', 'street', false), ['7'])
})

test('two directions count once in the length', () => {
  assert.equal(lengthOf(roads, ['1#0', '1#1']), 200)
  assert.equal(lengthOf(roads, ['1#0', '-1#0']), 100)
  assert.equal(lengthOf(roads, ['5#0', '6#0']), 100)
})

test('bounds contain every point', () => {
  assert.deepEqual(boundsOf(roads, ['1#0', '7']), [21, 42, 21.2, 42.001])
})

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { project, skyline } from './skyline.js'

test('a tower gets narrower towards the top', () => {
  const width = (z) => project([10, 50, z])[0] - project([-10, 50, z])[0]

  assert.ok(width(100) < width(0))
})

test('near towers are drawn after far ones', () => {
  const distances = skyline().map((tower) => tower.distance)

  assert.deepEqual(distances, distances.toSorted((a, b) => b - a))
})

test('only the walls that face the street are drawn', () => {
  const tower = { x: -5, y: 50, width: 10, depth: 10, height: 30, floors: 3, columns: 2, turn: 0 }

  assert.equal(skyline([tower])[0].walls.length, 1)
  assert.equal(skyline([{ ...tower, x: 20 }])[0].walls.length, 2)
})

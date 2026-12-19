import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createPlayback } from './playback.js'

const vehicle = (longitude) => (
  { vehicle_id: 'a', longitude, latitude: 42, speed_mps: 10 }
)
const settled = () => new Promise((resolve) => setImmediate(resolve))

test('vehicles move between two frames', async () => {
  const playback = createPlayback(60, async () => [
    { time_s: 0, vehicles: [vehicle(21)] },
    { time_s: 1, vehicles: [vehicle(21.0002)] },
  ])

  assert.equal(playback.vehiclesAt(0), null)
  await settled()

  const [[longitude, latitude, speed]] = playback.vehiclesAt(0.5)
  assert.ok(Math.abs(longitude - 21.0001) < 1e-9)
  assert.deepEqual([latitude, speed], [42, 10])
})

test('a vehicle that was moved by SUMO does not slide over the houses', async () => {
  const playback = createPlayback(60, async () => [
    { time_s: 0, vehicles: [vehicle(21)] },
    { time_s: 1, vehicles: [vehicle(21.01)] },
  ])
  playback.vehiclesAt(0)
  await settled()

  assert.equal(playback.vehiclesAt(0.9)[0][0], 21)
})

test('only the needed part and the next one are loaded', async () => {
  const requests = []
  const playback = createPlayback(150, async (from, to) => {
    requests.push([from, to])
    return []
  })

  playback.vehiclesAt(10)
  playback.vehiclesAt(20)
  assert.deepEqual(requests, [[0, 61], [60, 121]])

  playback.vehiclesAt(70)
  assert.deepEqual(requests.at(-1), [120, 150])
})

test('a failed part is loaded again', async () => {
  let online = false
  const playback = createPlayback(30, async () => {
    if (!online) throw new Error('offline')
    return [{ time_s: 0, vehicles: [] }]
  })
  playback.vehiclesAt(0)
  await settled()
  assert.throws(() => playback.vehiclesAt(0), /offline/)

  online = true
  assert.equal(playback.vehiclesAt(0), null)
  await settled()
  assert.deepEqual(playback.vehiclesAt(0), [])
})

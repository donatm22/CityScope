import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  CLOSURE,
  designKey,
  measures,
  normalTraffic,
  ownFlows,
  isOutdated,
  PERIODS,
  readIssues,
  segmentTraffic,
  SPEED,
  trafficKey,
  withCurrentRoads,
  withDuration,
  withFlow,
  withFlowChange,
  withMeasure,
  withMeasureChange,
  withoutFlows,
  withoutMeasures,
  withTraffic,
} from './design.js'

const traffic = [
  {
    origin_edge_id: 'a',
    destination_edge_id: 'c',
    vehicles_per_hour: { morning: 400, midday: 200, evening: 100 },
    segment_ids: ['a', 'b', 'c'],
  },
  {
    origin_edge_id: 'd',
    destination_edge_id: 'c',
    vehicles_per_hour: { morning: 80, midday: 65, evening: 300 },
    segment_ids: ['d', 'b', 'c'],
  },
]
const empty = { name: 'Test', duration_s: 900, seed: 42, traffic_flows: [], restrictions: [] }
const roads = new Map([['a', { name: 'A' }], ['b', { name: 'B' }], ['b2', { name: 'B' }]])

test('the period and the level of the traffic can be set and read again', () => {
  for (const period of PERIODS) {
    for (const percent of [10, 50, 100, 150]) {
      const design = withTraffic(empty, traffic, period, percent)
      assert.deepEqual(normalTraffic(design, traffic), { period, percent })
    }
  }
  const none = withTraffic(empty, traffic, 'morning', 0)
  assert.deepEqual(normalTraffic(none, traffic), { period: null, percent: 0 })
})

test('a new traffic level keeps the routes of the user', () => {
  const design = withTraffic(withFlow(empty, 'a', 'b'), traffic, 'midday', 50)

  const own = ownFlows(withTraffic(design, traffic, 'evening', 100), traffic)

  assert.deepEqual(own.map(({ flow, index }) => [flow.destination_edge_id, index]), [['b', 2]])
})

test('normal traffic follows the duration', () => {
  const design = withDuration(withTraffic(empty, traffic, 'morning', 100), 1200)

  assert.deepEqual(normalTraffic(design, traffic), { period: 'morning', percent: 100 })
  assert.deepEqual(ownFlows(design, traffic), [])
})

test('a shorter duration keeps the measures inside it', () => {
  const closed = withMeasure(empty, ['a'], CLOSURE)
  const late = withMeasureChange(closed, ['a'], { start_s: 600, end_s: 900 })

  const [restriction] = withDuration(late, 300).restrictions

  assert.deepEqual([restriction.start_s, restriction.end_s], [270, 300])
})

test('a measure replaces the old one on the same segment', () => {
  const design = withMeasure(withMeasure(empty, ['a', 'b'], CLOSURE), ['b'], SPEED)

  assert.deepEqual(
    design.restrictions.map((item) => [item.segment_id, item.type]),
    [['a', CLOSURE], ['b', SPEED]],
  )
  assert.deepEqual(withoutMeasures(design, ['a', 'b']).restrictions, [])
})

test('equal measures on one street are shown as one', () => {
  const design = withMeasure(empty, ['b', 'a', 'b2'], CLOSURE)

  assert.deepEqual(
    measures(design, roads).map((item) => [item.id, item.name, item.segmentIds]),
    [[0, 'B', ['b', 'b2']], [1, 'A', ['a']]],
  )
  const changed = withMeasureChange(design, ['b2'], { end_s: 300 })
  assert.equal(measures(changed, roads).length, 3)
})

test('flows can be changed and removed', () => {
  const design = withFlowChange(withFlow(empty, 'a', 'b'), 0, { vehicles_per_hour: 5 })

  assert.equal(design.traffic_flows[0].vehicles_per_hour, 5)
  assert.deepEqual(withoutFlows(design, [0]).traffic_flows, [])
})

test('only traffic changes need a new simulation without measures', () => {
  const closed = withMeasure(empty, ['a'], CLOSURE)

  assert.equal(trafficKey(closed), trafficKey(empty))
  assert.notEqual(designKey(closed), designKey(empty))
  assert.notEqual(trafficKey(withFlow(empty, 'a', 'b')), trafficKey(empty))
  assert.equal(designKey({ ...empty, name: 'Other' }), designKey(empty))
})

test('the traffic of a segment is the sum of its routes', () => {
  assert.equal(segmentTraffic(traffic, 'midday').get('b'), 265)
  assert.equal(segmentTraffic(traffic, 'midday').get('x'), undefined)
})

test('flows without a route are separated from other errors', () => {
  const issues = readIssues([
    'Traffic flow 3: No route from a to b',
    'Traffic flow 5: The number of vehicles per hour must be positive',
  ])

  assert.deepEqual(issues.blockedFlows, [2])
  assert.equal(issues.messages.length, 1)
})

test('a scenario from an older network can be updated', () => {
  const known = new Map(['a', 'b', 'c', 'd'].map((id) => [id, { name: id }]))
  const old = withFlow(withMeasure(empty, ['a', 'gone'], CLOSURE), 'gone', 'c')

  assert.equal(isOutdated(old, known, traffic), true)
  const updated = withCurrentRoads(old, known, traffic)

  assert.equal(isOutdated(updated, known, traffic), false)
  assert.deepEqual(updated.restrictions.map((item) => item.segment_id), ['a'])
  assert.deepEqual(normalTraffic(updated, traffic), { period: 'midday', percent: 100 })
})

test('a scenario with normal traffic from an older estimate is outdated', () => {
  const known = new Map(['a', 'b', 'c', 'd'].map((id) => [id, { name: id }]))
  const [flow] = withFlow(empty, 'a', 'b').traffic_flows

  assert.equal(isOutdated({ ...empty, traffic_flows: [flow] }, known, traffic), false)
  assert.equal(isOutdated({ ...empty, traffic_flows: Array(100).fill(flow) }, known, traffic), true)
})

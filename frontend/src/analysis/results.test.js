import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  comparisonError,
  formatKpi,
  formatPercent,
  formatSecondsChange,
  kpiLabel,
  kpiNames,
  kpiTrend,
  roadDeltas,
  runLabel,
  slowedStreets,
  summary,
} from './results.js'

test('KPI values have a unit and at most one decimal', () => {
  assert.equal(formatKpi('average_speed_kmh', 31.749), '31,7 km/h')
  assert.equal(formatKpi('average_travel_time_s', 100), '100 s')
})

test('changes always show their direction', () => {
  assert.equal(formatSecondsChange(25), '+25 s')
  assert.equal(formatPercent(-7.25), '-7,3%')
  assert.equal(formatPercent(0), '0%')
})

test('a percent change from 0 is not a number', () => {
  assert.equal(formatPercent(null), '–')
})

test('an unknown KPI is shown last and with its own name', () => {
  const names = kpiNames({ finished_trips: 12, average_speed_kmh: 30 })

  assert.deepEqual(names, ['average_speed_kmh', 'finished_trips'])
  assert.equal(kpiLabel('finished_trips'), 'finished_trips')
  assert.equal(formatKpi('finished_trips', 12), '12')
  assert.equal(kpiTrend('finished_trips', 5), null)
})

test('more time is bad and more speed is good', () => {
  assert.equal(kpiTrend('average_travel_time_s', 5), 'bad')
  assert.equal(kpiTrend('average_travel_time_s', -5), 'good')
  assert.equal(kpiTrend('average_speed_kmh', 5), 'good')
  assert.equal(kpiTrend('average_speed_kmh', 0), null)
})

test('the summary says how the travel time changed', () => {
  const sentence = (change) => summary({ deltas: { average_travel_time_s: change } })

  assert.equal(sentence(34.3), 'Udhetimi zgjat 34 s me shume.')
  assert.equal(sentence(-5), 'Udhetimi zgjat 5 s me pak.')
  assert.equal(sentence(0.2), 'Udhetimi zgjat pothuajse njesoj.')
})

test('a run is shown with its scenario, time and analysis problem', () => {
  const run = { scenario_name: 'Mbyllja', finished_at: null, status: 'AVAILABLE' }

  assert.equal(runLabel(run), 'Mbyllja')
  assert.equal(
    runLabel({ ...run, status: 'FAILED' }),
    'Mbyllja (analiza deshtoi)',
  )
  assert.match(
    runLabel({ ...run, finished_at: '2026-12-17T12:00:00+00:00' }),
    /^Mbyllja · 17\.12\.26, \d\d:00$/,
  )
})

test('streets are sorted by their longest delay', () => {
  const comparison = { segment_deltas: { a1: 5, a2: 30, b: 12, c: -8, d: 0.3 } }
  const roads = new Map([
    ['a1', { name: 'A' }], ['a2', { name: 'A' }], ['b', { name: 'B' }], ['c', { name: 'C' }],
  ])

  assert.deepEqual([...roadDeltas(comparison).keys()], ['a1', 'a2', 'b', 'c'])
  assert.deepEqual(slowedStreets(comparison, roads), [
    { name: 'A', delta: 30, segmentIds: ['a1', 'a2'] },
    { name: 'B', delta: 12, segmentIds: ['b'] },
  ])
})

test('runs that cannot be compared get an explanation', () => {
  assert.match(comparisonError({ status: 400, message: 'x' }), /rrjet ose kohezgjatje/)
  assert.match(comparisonError({ status: 401, message: 'x' }), /Duhet te hysh/)
  assert.equal(comparisonError({ status: 0, message: 'Serveri nuk u gjet' }), 'Serveri nuk u gjet')
})

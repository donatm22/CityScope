import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  affectedSegments,
  comparisonError,
  formatKpi,
  formatKpiChange,
  formatPercent,
  kpiLabel,
  runLabel,
} from './results.js'

test('KPI values have a unit and at most one decimal', () => {
  assert.equal(formatKpi('average_speed_kmh', 31.749), '31,7 km/h')
  assert.equal(formatKpi('average_travel_time_s', 100), '100 s')
})

test('changes always show their direction', () => {
  assert.equal(formatKpiChange('average_travel_time_s', 25), '+25 s')
  assert.equal(formatKpiChange('average_speed_kmh', -7.25), '-7,3 km/h')
  assert.equal(formatPercent(0), '0%')
})

test('a percent change from 0 is not a number', () => {
  assert.equal(formatPercent(null), '–')
})

test('an unknown KPI is shown with its own name', () => {
  assert.equal(kpiLabel('finished_trips'), 'finished_trips')
  assert.equal(formatKpi('finished_trips', 12), '12')
})

test('a run is shown with its scenario, time and analysis problem', () => {
  const run = { scenario_name: 'Mbyllja', finished_at: null, status: 'AVAILABLE' }

  assert.equal(runLabel(run), 'Mbyllja')
  assert.equal(
    runLabel({ ...run, status: 'FAILED' }),
    'Mbyllja (analiza dështoi)',
  )
  assert.match(
    runLabel({ ...run, finished_at: '2026-12-17T12:00:00+00:00' }),
    /^Mbyllja · 17\.12\.26, \d\d:00:00$/,
  )
})

test('affected segments keep the order from the backend', () => {
  const comparison = {
    baseline: { segment_times: { a: 5, b: 10 } },
    variant: { segment_times: { a: 8, b: 40 } },
    segment_deltas: { a: 3, b: 30 },
    most_affected_segments: ['b', 'a'],
  }

  assert.deepEqual(affectedSegments(comparison), [
    { id: 'b', baseline: 10, variant: 40, delta: 30 },
    { id: 'a', baseline: 5, variant: 8, delta: 3 },
  ])
})

test('runs that cannot be compared get an explanation', () => {
  assert.match(comparisonError({ status: 400, message: 'x' }), /rrjet ose kohëzgjatje/)
  assert.equal(comparisonError({ status: 0, message: 'Serveri nuk u gjet' }), 'Serveri nuk u gjet')
})

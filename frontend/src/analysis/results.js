const KPIS = {
  average_travel_time_s: { label: 'Koha e udhetimit', unit: 's', lowerIsBetter: true },
  average_speed_kmh: { label: 'Shpejtesia', unit: 'km/h', lowerIsBetter: false },
}

const RUN_NOTES = {
  FAILED: ' (analiza deshtoi)',
  PENDING: ' (duke u analizuar)',
  COMPUTING: ' (duke u analizuar)',
}

// Browsers do not include Albanian formats. German writes numbers and dates the
// same way: 31,7 and 17.12.26.
const LOCALE = 'de-DE'
// A smaller change is normal noise between two simulations.
const NOTICEABLE_S = 1

const number = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 })
const signed = new Intl.NumberFormat(LOCALE, {
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})
const dateTime = new Intl.DateTimeFormat(LOCALE, {
  dateStyle: 'short',
  timeStyle: 'short',
})

/** The KPIs in the order of the page. One that the backend added later is last. */
export function kpiNames(values) {
  const known = Object.keys(KPIS).filter((kpi) => kpi in values)
  return [...known, ...Object.keys(values).filter((kpi) => !(kpi in KPIS))]
}

/** A KPI that the backend added later is shown with its own name. */
export function kpiLabel(kpi) {
  return KPIS[kpi]?.label ?? kpi
}

export function formatKpi(kpi, value) {
  return withUnit(number.format(value), KPIS[kpi]?.unit)
}

export function formatSecondsChange(value) {
  return withUnit(signed.format(value), 's')
}

/** The backend sends null when the baseline value is 0. */
export function formatPercent(value) {
  return value === null ? '–' : `${signed.format(value)}%`
}

/** Tell if a change is "good", "bad" or null when nobody can say. */
export function kpiTrend(kpi, delta) {
  if (!(kpi in KPIS) || delta === 0) return null
  return delta < 0 === KPIS[kpi].lowerIsBetter ? 'good' : 'bad'
}

/** One sentence about the travel time. */
export function summary(comparison) {
  const change = comparison.deltas.average_travel_time_s
  const seconds = Math.round(Math.abs(change))
  if (seconds < NOTICEABLE_S) return 'Udhetimi zgjat pothuajse njesoj.'
  return `Udhetimi zgjat ${seconds} s ${change > 0 ? 'me shume' : 'me pak'}.`
}

export function runLabel(run) {
  const finished = run.finished_at
    ? ` · ${dateTime.format(new Date(run.finished_at))}`
    : ''
  return `${run.scenario_name}${finished}${RUN_NOTES[run.status] ?? ''}`
}

/** The change of every road in seconds, without the roads that stayed the same. */
export function roadDeltas(comparison) {
  return new Map(Object.entries(comparison.segment_deltas)
    .filter(([, delta]) => Math.abs(delta) >= NOTICEABLE_S))
}

/** The streets with the longest delay on one of their segments. */
export function slowedStreets(comparison, roads, limit = 6) {
  const streets = new Map()
  for (const [id, delta] of roadDeltas(comparison)) {
    if (delta <= 0) continue
    const name = roads.get(id)?.name ?? id
    const street = streets.get(name) ?? { name, delta: 0, segmentIds: [] }
    street.delta = Math.max(street.delta, delta)
    street.segmentIds.push(id)
    streets.set(name, street)
  }
  return [...streets.values()].sort((a, b) => b.delta - a.delta).slice(0, limit)
}

export function comparisonError(error) {
  if (error.status === 401) return 'Duhet te hysh para se te simulosh ne kete server.'
  // The page offers only analyzed runs, so this is the only reason for a 400.
  return error.status === 400
    ? 'Keto simulime nuk mund te krahasohen, sepse kane rrjet ose kohezgjatje te ndryshme.'
    : error.message
}

function withUnit(text, unit) {
  return unit ? `${text} ${unit}` : text
}

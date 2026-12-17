const KPIS = {
  average_speed_kmh: { label: 'Shpejtësia mesatare', unit: 'km/h' },
  average_travel_time_s: { label: 'Koha mesatare e udhëtimit', unit: 's' },
}

const RUN_NOTES = {
  FAILED: ' (analiza dështoi)',
  PENDING: ' (duke u analizuar)',
  COMPUTING: ' (duke u analizuar)',
}

// Browsers do not include Albanian formats. German writes numbers and dates the
// same way: 31,7 and 17.12.26.
const LOCALE = 'de-DE'

const number = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 })
const signed = new Intl.NumberFormat(LOCALE, {
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})
const dateTime = new Intl.DateTimeFormat(LOCALE, {
  dateStyle: 'short',
  timeStyle: 'medium',
})

/** A KPI that the backend added later is shown with its own name. */
export function kpiLabel(kpi) {
  return KPIS[kpi]?.label ?? kpi
}

export function formatKpi(kpi, value) {
  return withUnit(number.format(value), KPIS[kpi]?.unit)
}

export function formatKpiChange(kpi, value) {
  return withUnit(signed.format(value), KPIS[kpi]?.unit)
}

export function formatSeconds(value) {
  return withUnit(number.format(value), 's')
}

export function formatSecondsChange(value) {
  return withUnit(signed.format(value), 's')
}

/** The backend sends null when the baseline value is 0. */
export function formatPercent(value) {
  return value === null ? '–' : `${signed.format(value)}%`
}

export function runLabel(run) {
  const finished = run.finished_at
    ? ` · ${dateTime.format(new Date(run.finished_at))}`
    : ''
  return `${run.scenario_name}${finished}${RUN_NOTES[run.status] ?? ''}`
}

export function affectedSegments(comparison) {
  return comparison.most_affected_segments.map((id) => ({
    id,
    baseline: comparison.baseline.segment_times[id],
    variant: comparison.variant.segment_times[id],
    delta: comparison.segment_deltas[id],
  }))
}

export function comparisonError(error) {
  // The page offers only analyzed runs, so this is the only reason for a 400.
  return error.status === 400
    ? 'Këto simulime nuk mund të krahasohen, sepse kanë rrjet ose kohëzgjatje të ndryshme.'
    : error.message
}

function withUnit(text, unit) {
  return unit ? `${text} ${unit}` : text
}

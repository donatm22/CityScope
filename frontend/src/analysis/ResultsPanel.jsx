import { useState } from 'react'
import { apiDownload } from '../shared/api.js'
import Button from '../shared/Button.jsx'
import Icon from '../shared/Icon.jsx'
import Segmented from '../shared/Segmented.jsx'
import { useApiGet } from '../shared/useApiGet.js'
import {
  comparisonError,
  formatKpi,
  formatPercent,
  formatSecondsChange,
  kpiLabel,
  kpiNames,
  kpiTrend,
  runLabel,
  slowedStreets,
  summary,
} from './results.js'

/** What changed in the traffic, and the way to older simulations. */
export default function ResultsPanel({
  job, result, stale, roads, view, onView, onFocus, onHover, onCompare, onCancel,
}) {
  if (job.phase === 'running') return <Progress job={job} onCancel={onCancel} />
  return (
    <>
      {job.phase === 'loading' && <p className="panel-section" role="status">Duke krahasuar…</p>}
      {job.phase === 'failed' && (
        <div className="notice notice-bad" role="alert">
          <p>{comparisonError(job.error)}</p>
          {job.error.status === 401 && <Button to="/login">Hyr</Button>}
        </div>
      )}
      {result && stale && (
        <p className="notice" role="status">
          Skenari ka ndryshuar pas ketij simulimi. Simulo prape per rezultate te reja.
        </p>
      )}
      {result?.comparison && (
        <Comparison
          comparison={result.comparison}
          roads={roads}
          view={view}
          onView={onView}
          onFocus={onFocus}
          onHover={onHover}
        />
      )}
      {result && !result.comparison && <SingleRun report={result.report} />}
      {!result && job.phase === 'idle' && (
        <div className="empty">
          <h3>Ende nuk ka rezultate</h3>
          <p>Shtyp Simulo. Programi i krahason vete rruget me masa dhe pa masa.</p>
        </div>
      )}
      <History key={result?.after.run_id ?? 'none'} result={result} onCompare={onCompare} />
    </>
  )
}

function Progress({ job, onCancel }) {
  return (
    <section className="panel-section" aria-label="Progresi i simulimit">
      <h2>Duke simuluar</h2>
      {job.before && <RunProgress label="Pa masa" run={job.before} />}
      <RunProgress label="Skenari yt" run={job.after} />
      <Button wide onClick={onCancel}>Ndale</Button>
    </section>
  )
}

function RunProgress({ label, run }) {
  const done = run?.status === 'COMPLETED'
  const part = done ? 1 : (run?.simulated_time_s ?? 0) / (run?.duration_s ?? 1)
  return (
    <div className="run-progress">
      <div className="slider-head">
        <span>{label}</span>
        <output>{Math.round(part * 100)}%</output>
      </div>
      <progress aria-label={label} max="1" value={part} />
    </div>
  )
}

function Comparison({ comparison, roads, view, onView, onFocus, onHover }) {
  const [error, setError] = useState('')
  const streets = slowedStreets(comparison, roads)
  const { baseline, variant, deltas, percent_changes: percents } = comparison

  async function download() {
    setError('')
    try {
      saveFile(
        await apiDownload(`/analysis/comparisons/${comparison.id}/export`),
        `comparison-${comparison.id}.csv`,
      )
    } catch (failure) {
      setError(failure.message)
    }
  }

  return (
    <>
      <section className="panel-section">
        <p className="headline">{summary(comparison)}</p>
        {comparison.comparability === 'WITH_WARNINGS' && (
          <p className="notice" role="note">
            Kujdes: simulimet kane trafik ose fare te ndryshme, prandaj ndryshimet
            nuk vijne vetem nga masat.
          </p>
        )}
        <dl className="kpis">
          {kpiNames(deltas).map((kpi) => (
            <div key={kpi}>
              <dt>{kpiLabel(kpi)}</dt>
              <dd>
                <strong>{formatKpi(kpi, variant.values[kpi])}</strong>
                <span>ishte {formatKpi(kpi, baseline.values[kpi])}</span>
                <em data-trend={kpiTrend(kpi, deltas[kpi])}>{formatPercent(percents[kpi])}</em>
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="panel-section">
        <h2>Ne harte</h2>
        <Segmented
          label="Cka shihet ne harte"
          options={[
            { value: 'vehicles', label: 'Veturat' },
            { value: 'difference', label: 'Ndryshimi' },
          ]}
          value={view}
          onChange={onView}
        />
        {view === 'difference' ? (
          <ul className="legend">
            <li><i style={{ background: 'var(--good)' }} /> Me shpejt</li>
            <li><i style={{ background: 'var(--slow)' }} /> +10 s</li>
            <li><i style={{ background: '#c22114' }} /> +40 s</li>
          </ul>
        ) : (
          <ul className="legend">
            <li><i style={{ background: 'var(--blue-dark)' }} /> Levizin</li>
            <li><i style={{ background: 'var(--slow)' }} /> Ne kolone</li>
          </ul>
        )}
      </section>

      <section className="panel-section">
        <h2>Ku u krijua vonesa</h2>
        {streets.length === 0 ? (
          <p className="panel-note">Asnje rruge nuk u ngadalesua.</p>
        ) : (
          <ol className="streets">
            {streets.map((street) => (
              <li key={street.name}>
                <button
                  type="button"
                  onClick={() => onFocus(street.segmentIds)}
                  onMouseEnter={() => onHover(street.segmentIds)}
                  onMouseLeave={() => onHover(null)}
                >
                  <span>{street.name}</span>
                  <b>{formatSecondsChange(street.delta)}</b>
                  <i style={{ width: `${(street.delta / streets[0].delta) * 100}%` }} />
                </button>
              </li>
            ))}
          </ol>
        )}
        <Button wide onClick={download}><Icon name="download" /> Shkarko CSV</Button>
        {error && <p className="form-error" role="alert">{error}</p>}
      </section>
    </>
  )
}

function SingleRun({ report }) {
  return (
    <section className="panel-section">
      <p className="headline">Keshtu leviz trafiku pa asnje mase.</p>
      <dl className="kpis">
        {kpiNames(report.values).map((kpi) => (
          <div key={kpi}>
            <dt>{kpiLabel(kpi)}</dt>
            <dd><strong>{formatKpi(kpi, report.values[kpi])}</strong></dd>
          </div>
        ))}
      </dl>
      <p className="panel-note">Mbylle nje rruge ne harte dhe simulo prape per ta krahasuar.</p>
    </section>
  )
}

/** Any two finished simulations can be compared, also from other scenarios. */
function History({ result, onCompare }) {
  const runs = useApiGet('/analysis/runs')
  const [before, setBefore] = useState(result?.before?.run_id ?? '')
  const [after, setAfter] = useState(result?.after.run_id ?? '')
  if (!runs.data?.length) return null

  return (
    <details className="panel-section panel-details">
      <summary>Simulimet e meparshme <Icon name="chevron" /></summary>
      <RunSelect label="Para" runs={runs.data} value={before} onChange={setBefore} />
      <RunSelect label="Pas" runs={runs.data} value={after} onChange={setAfter} />
      <Button
        wide
        disabled={!before || !after || before === after}
        onClick={() => onCompare(before, after)}
      >
        Krahaso
      </Button>
    </details>
  )
}

function RunSelect({ label, runs, value, onChange }) {
  return (
    <label className="run-select">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Zgjidh simulimin</option>
        {runs.map((run) => (
          <option key={run.run_id} value={run.run_id} disabled={run.status !== 'AVAILABLE'}>
            {runLabel(run)}
          </option>
        ))}
      </select>
    </label>
  )
}

function saveFile(file, name) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = name
  link.click()
  URL.revokeObjectURL(link.href)
}

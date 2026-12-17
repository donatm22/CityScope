import { useApiGet } from '../shared/useApiGet.js'
import { formatKpi, kpiLabel } from './results.js'

const ERRORS = {
  404: 'Ky simulim nuk u gjet.',
  409: 'Ky simulim ende nuk ka rezultate. Provoni përsëri pas pak.',
}

function RunReport({ runId }) {
  const report = useApiGet(`/analysis/runs/${encodeURIComponent(runId)}`)

  if (report.loading) return <p role="status">Duke ngarkuar rezultatet…</p>
  if (report.error) {
    return <p role="alert">{ERRORS[report.error.status] ?? report.error.message}</p>
  }
  return (
    <dl className="results-kpis">
      {Object.entries(report.data.values).map(([kpi, value]) => (
        <div key={kpi}>
          <dt>{kpiLabel(kpi)}</dt>
          <dd>{formatKpi(kpi, value)}</dd>
        </div>
      ))}
    </dl>
  )
}

export default RunReport

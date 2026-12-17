import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { apiGet, apiPost } from '../shared/api.js'

const kpiLabels = {
  average_speed_kmh: 'Shpejtesia mesatare (km/h)',
  average_travel_time_s: 'Koha mesatare e udhetimit (s)',
}

function formatValue(value) {
  return value == null ? '—' : value.toLocaleString(undefined, { maximumFractionDigits: 2 })
}

function AnalysisPage() {
  const [params] = useSearchParams()
  const [baseline, setBaseline] = useState(params.get('run') ?? '')
  const [variant, setVariant] = useState('')
  const [report, setReport] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  async function load(event) {
    event.preventDefault()
    const compare = event.nativeEvent.submitter?.value === 'compare'
    const baseId = baseline.trim()
    const variantId = variant.trim()
    setReport(null)
    setComparison(null)
    setError('')
    if (!baseId || (compare && (!variantId || baseId === variantId))) {
      setError(baseId ? 'Per krahasim jep dy ID te ndryshme.' : 'Jep ID e simulimit baze.')
      return
    }
    setPending(true)
    try {
      if (compare) {
        const result = await apiPost('/analysis/comparisons', {
          baseline_id: baseId,
          variant_id: variantId,
        })
        setComparison(result)
        setReport(result.baseline)
      } else {
        setReport(await apiGet(`/analysis/runs/${encodeURIComponent(baseId)}`))
      }
    } catch (failure) {
      setError(failure.status === 409 ? 'Raporti KPI ende nuk eshte gati.' : failure.message)
    } finally {
      setPending(false)
    }
  }

  return (
    <>
      <h1>Rezultatet e simulimit</h1>
      <form onSubmit={load}>
        <p>
          <label htmlFor="baseline-run">ID e simulimit baze</label>{' '}
          <input id="baseline-run" value={baseline} required disabled={pending}
            onChange={(event) => setBaseline(event.target.value)} />
        </p>
        <p>
          <label htmlFor="variant-run">ID e variantit per krahasim</label>{' '}
          <input id="variant-run" value={variant} disabled={pending}
            onChange={(event) => setVariant(event.target.value)} />
        </p>
        <button type="submit" disabled={pending}>Shfaq KPI</button>{' '}
        <button type="submit" value="compare" disabled={pending || !variant.trim()}>Krahaso</button>
      </form>
      {pending && <p role="status">Duke ngarkuar rezultatet...</p>}
      {error && <p role="alert">{error}</p>}
      {report && (
        <table>
          <caption>KPI per simulimin {report.run_id}</caption>
          <thead>
            <tr>
              <th scope="col">KPI</th>
              <th scope="col">Baza</th>
              {comparison && <><th scope="col">Varianti</th><th scope="col">Ndryshimi (%)</th></>}
            </tr>
          </thead>
          <tbody>
            {Object.entries(report.values).map(([key, value]) => (
              <tr key={key}>
                <th scope="row">{kpiLabels[key] ?? key}</th>
                <td>{formatValue(value)}</td>
                {comparison && (
                  <>
                    <td>{formatValue(comparison.variant.values[key])}</td>
                    <td>{formatValue(comparison.percent_changes[key])}</td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {comparison && (
        <section>
          <h2>{comparison.title}</h2>
          <a href={`/api/analysis/comparisons/${comparison.id}/export?format=csv`} download>
            Shkarko CSV
          </a>
          {comparison.most_affected_segments.length > 0 && (
            <>
              <h3>Segmentet me ndryshimin me te madh</h3>
              <ul>
                {comparison.most_affected_segments.map((id) => (
                  <li key={id}>{id} ({formatValue(comparison.segment_deltas[id])} s)</li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </>
  )
}

export default AnalysisPage

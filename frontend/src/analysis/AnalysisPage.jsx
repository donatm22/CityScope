import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { apiPost } from '../shared/api.js'
import { useApiGet } from '../shared/useApiGet.js'
import Comparison from './Comparison.jsx'
import RunReport from './RunReport.jsx'
import { comparisonError, runLabel } from './results.js'
import './AnalysisPage.css'

/** The chosen runs are in the address: the simulation page links to `?run=<id>`. */
function AnalysisPage() {
  const [params, setParams] = useSearchParams()
  const baselineId = params.get('run') ?? ''
  const variantId = params.get('variant') ?? ''
  const runs = useApiGet('/analysis/runs')
  const [comparing, setComparing] = useState(false)
  const [result, setResult] = useState(null)

  function choose(baseline, variant) {
    const chosen = {}
    if (baseline) chosen.run = baseline
    if (variant && variant !== baseline) chosen.variant = variant
    setParams(chosen, { replace: true })
    setResult(null)
  }

  async function compare(event) {
    event.preventDefault()
    setComparing(true)
    setResult(null)
    try {
      const comparison = await apiPost('/analysis/comparisons', {
        baseline_id: baselineId,
        variant_id: variantId,
      })
      setResult({ comparison })
    } catch (error) {
      setResult({ error: comparisonError(error) })
    } finally {
      setComparing(false)
    }
  }

  return (
    <>
      <h1>Rezultatet</h1>
      {runs.loading && <p role="status">Duke ngarkuar simulimet…</p>}
      {runs.error && <p role="alert">{runs.error.message}</p>}
      {runs.data?.length === 0 && (
        <p>Ende nuk ka rezultate. Ato shfaqen këtu kur mbaron një simulim.</p>
      )}
      {runs.data?.length > 0 && (
        <form className="results-form" onSubmit={compare}>
          <RunSelect
            label="Simulimi bazë"
            runs={runs.data}
            value={baselineId}
            disabled={comparing}
            onChange={(id) => choose(id, variantId)}
          />
          <RunSelect
            label="Krahaso me"
            runs={runs.data.filter((run) => run.run_id !== baselineId)}
            value={variantId}
            disabled={comparing || !baselineId}
            onChange={(id) => choose(baselineId, id)}
          />
          <button type="submit" disabled={comparing || !baselineId || !variantId}>
            {comparing ? 'Duke krahasuar…' : 'Krahaso'}
          </button>
        </form>
      )}
      {result?.error && <p role="alert">{result.error}</p>}
      {result?.comparison ? (
        <Comparison comparison={result.comparison} />
      ) : (
        baselineId && <RunReport runId={baselineId} />
      )}
    </>
  )
}

function RunSelect({ label, runs, value, disabled, onChange }) {
  return (
    <label>
      {label}
      <select
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      >
        <option value="">Zgjidh simulimin</option>
        {runs.map((run) => (
          <option
            key={run.run_id}
            value={run.run_id}
            disabled={run.status !== 'AVAILABLE'}
          >
            {runLabel(run)}
          </option>
        ))}
      </select>
    </label>
  )
}

export default AnalysisPage

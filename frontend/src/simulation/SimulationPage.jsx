import { lazy, Suspense, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { apiGet, apiPost } from '../shared/api'

const Playback = lazy(() => import('./Playback.jsx'))
const runsPath = '/simulation/runs'
const activeStatuses = ['QUEUED', 'PREPARING', 'RUNNING']
const statusLabels = {
  QUEUED: 'Ne radhe',
  PREPARING: 'Duke u pergatitur',
  RUNNING: 'Ne ekzekutim',
  COMPLETED: 'Perfunduar',
  CANCELLED: 'Anuluar',
  FAILED: 'Deshtoi',
}

function SimulationPage() {
  const [scenarioId, setScenarioId] = useState('')
  const [run, setRun] = useState(null)
  const [busy, setBusy] = useState(false)
  const [cancelRequested, setCancelRequested] = useState(false)
  const [error, setError] = useState('')
  const [pollError, setPollError] = useState('')
  const active = activeStatuses.includes(run?.status)
  const runId = run?.run_id

  useEffect(() => {
    if (!runId || !active) return
    let stopped = false
    let timer

    async function poll() {
      try {
        const latest = await apiGet(`${runsPath}/${runId}`)
        if (stopped) return
        setRun(latest)
        setPollError('')
        if (!activeStatuses.includes(latest.status)) return
      } catch (failure) {
        if (stopped) return
        setPollError(failure.message)
      }
      timer = setTimeout(poll, 1000)
    }

    timer = setTimeout(poll, 1000)
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [runId, active])

  async function start(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      setRun(await apiPost(runsPath, { scenario_id: Number(scenarioId) }))
      setCancelRequested(false)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    setBusy(true)
    setError('')
    try {
      await apiPost(`${runsPath}/${runId}/cancel`)
      setCancelRequested(true)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <h1>Simulimi</h1>
      <form onSubmit={start}>
        <label htmlFor="scenario-id">ID e skenarit READY</label>{' '}
        <input id="scenario-id" type="number" min="1" step="1" required
          value={scenarioId} onChange={(event) => setScenarioId(event.target.value)}
          disabled={busy || active} />{' '}
        <button type="submit" disabled={busy || active}>Nis simulimin</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {pollError && <p role="alert">{pollError}</p>}
      {run && (
        <section aria-label="Progresi i simulimit">
          <p role="status">{active && cancelRequested ? 'Duke anuluar' : statusLabels[run.status]}</p>
          <progress aria-label="Progresi" max={run.duration_s} value={run.simulated_time_s} />
          <p>{run.simulated_time_s} / {run.duration_s} s</p>
          <p>ID e simulimit {runId}</p>
          <button type="button" onClick={cancel}
            disabled={busy || cancelRequested || !['QUEUED', 'RUNNING'].includes(run.status)}>
            Anulo simulimin
          </button>
          {run.status === 'COMPLETED' && (
            <>
              <p><Link to={`/analysis?run=${encodeURIComponent(runId)}`}>Shiko rezultatet</Link></p>
              <Suspense fallback={<p role="status">Duke ngarkuar riprodhimin...</p>}>
                <Playback key={runId} run={run} />
              </Suspense>
            </>
          )}
        </section>
      )}
    </>
  )
}

export default SimulationPage

import { useEffect, useRef, useState } from 'react'
import { apiGet, apiPost } from '../shared/api.js'
import { designKey, trafficKey } from '../scenarios/design.js'

const RUNS = '/simulation/runs'
const ACTIVE = ['QUEUED', 'PREPARING', 'RUNNING']
const POLL_MS = 400
const REPORT_TIMEOUT_MS = 60_000
const STORAGE = 'cityscope.results'

const IDLE = { phase: 'idle', before: null, after: null, error: null }

/**
 * Simulates a scenario with its measures and the same traffic without them.
 *
 * `result` is `{ scenarioId, key, before, after, report, comparison }`. There is
 * no `before` and no `comparison` if the scenario has no measures.
 */
export function useSimulation() {
  const [job, setJob] = useState(IDLE)
  const [result, setResult] = useState(null)
  const controller = useRef(null)

  useEffect(() => () => controller.current?.abort(), [])

  function begin() {
    controller.current?.abort()
    controller.current = new AbortController()
    return controller.current.signal
  }

  async function simulate({ id, design }) {
    const signal = begin()
    setResult(null)
    setJob({ ...IDLE, phase: 'running' })
    const show = (side) => (run) => {
      if (!signal.aborted) setJob((old) => ({ ...old, [side]: run }))
    }
    try {
      const [before, after] = await Promise.all([
        design.restrictions.length ? runBaseline(id, design, show('before'), signal) : null,
        runScenario(id, show('after'), signal),
      ])
      const loaded = await loadResult(before?.run_id, after.run_id, signal)
      const found = { ...loaded, scenarioId: id, key: designKey(design) }
      remember(id, {
        key: found.key, trafficKey: trafficKey(design),
        before: before?.run_id ?? null, after: after.run_id,
      })
      signal.throwIfAborted()
      setResult(found)
      setJob(IDLE)
      return found
    } catch (error) {
      if (!signal.aborted) setJob({ ...IDLE, phase: 'failed', error })
      return null
    }
  }

  async function cancel() {
    controller.current?.abort()
    setJob(IDLE)
    await Promise.allSettled([job.before, job.after]
      .filter((run) => ACTIVE.includes(run?.status))
      .map((run) => apiPost(`${RUNS}/${run.run_id}/cancel`)))
  }

  /** Show the last result of a scenario again, for example after a reload. */
  async function restore({ id }) {
    const signal = begin()
    setResult(null)
    setJob(IDLE)
    const saved = remembered()[id]
    if (!saved) return
    try {
      const loaded = await loadResult(saved.before, saved.after, signal)
      // The database can be a new one where the same id is another scenario.
      if (loaded.after.scenario_id !== id) return
      setResult({ ...loaded, scenarioId: id, key: saved.key })
    } catch {
      // The old runs are gone. The user can simulate again.
    }
  }

  /** Compare any two finished runs. */
  async function compare(beforeId, afterId) {
    const signal = begin()
    setJob({ ...IDLE, phase: 'loading' })
    try {
      const loaded = await loadResult(beforeId, afterId, signal)
      setResult({ ...loaded, scenarioId: null, key: null })
      setJob(IDLE)
    } catch (error) {
      if (!signal.aborted) setJob({ ...IDLE, phase: 'failed', error })
    }
  }

  return { job, result, simulate, cancel, restore, compare }
}

async function runScenario(scenarioId, onProgress, signal) {
  let run = await apiPost(RUNS, { scenario_id: scenarioId })
  onProgress(run)
  while (ACTIVE.includes(run.status)) {
    await wait(POLL_MS, signal)
    run = await apiGet(`${RUNS}/${run.run_id}`)
    onProgress(run)
  }
  if (run.status !== 'COMPLETED') {
    throw new Error('Simulimi deshtoi. Shiko nese SUMO eshte i instaluar ne server.')
  }
  return run
}

async function runBaseline(scenarioId, design, onProgress, signal) {
  const saved = remembered()[scenarioId]
  if (saved?.before && saved.trafficKey === trafficKey(design)) {
    const old = await apiGet(`${RUNS}/${saved.before}`).catch(() => null)
    if (old?.status === 'COMPLETED') {
      onProgress(old)
      return old
    }
  }
  const baseline = await apiPost(`/scenarios/${scenarioId}/variants`, {
    name: `${design.name.trim() || 'Pa emer'} (pa masa)`,
  })
  const url = `/scenarios/${baseline.id}`
  try {
    await apiPost(`${url}/validate`)
    return await runScenario(baseline.id, onProgress, signal)
  } finally {
    // The run has its own copy, and the list should show only the user's scenarios.
    await apiPost(`${url}/archive`).catch(() => {})
  }
}

async function loadResult(beforeId, afterId, signal) {
  const [before, after, report] = await Promise.all([
    beforeId ? apiGet(`${RUNS}/${beforeId}`) : null,
    apiGet(`${RUNS}/${afterId}`),
    waitForReport(afterId, signal),
    beforeId ? waitForReport(beforeId, signal) : null,
  ])
  const comparison = beforeId
    ? await apiPost('/analysis/comparisons', { baseline_id: beforeId, variant_id: afterId })
    : null
  signal.throwIfAborted()
  return { before, after, report, comparison }
}

/** The analysis starts by itself after the run, so it can need a moment. */
async function waitForReport(runId, signal) {
  const deadline = Date.now() + REPORT_TIMEOUT_MS
  for (;;) {
    try {
      return await apiGet(`/analysis/runs/${runId}`)
    } catch (error) {
      if (error.status !== 409 || Date.now() > deadline) throw error
    }
    await wait(POLL_MS, signal)
  }
}

async function wait(milliseconds, signal) {
  await new Promise((resolve) => setTimeout(resolve, milliseconds))
  signal.throwIfAborted()
}

function remembered() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE)) ?? {}
  } catch {
    return {}
  }
}

function remember(scenarioId, runs) {
  localStorage.setItem(STORAGE, JSON.stringify({ ...remembered(), [scenarioId]: runs }))
}

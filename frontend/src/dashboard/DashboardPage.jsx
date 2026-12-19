import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router'
import { indexRoads } from '../map/roads.js'
import { CLOSURE, designKey, withMeasure } from '../scenarios/design.js'
import {
  createScenario,
  lastOpened,
  loadScenarios,
  newDesign,
} from '../scenarios/useScenarios.js'
import { apiGet } from '../shared/api.js'
import Button from '../shared/Button.jsx'
import Logo from '../shared/Logo.jsx'
import Dashboard from './Dashboard.jsx'
import './Dashboard.css'

const DEMO = {
  name: 'Mbyllja e Agim Ramadanit',
  period: 'evening',
  // Both directions between two junctions, so that the traffic has a detour.
  blocks: ['671575263', '135210330'],
}

/** Load what the dashboard needs. `/app?demo=agim-ramadani` also starts the demo. */
export default function DashboardPage() {
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [demo] = useState(params.has('demo'))
  // React runs effects twice in development, but a scenario must be created once.
  const loading = useRef(null)

  useEffect(() => {
    let active = true
    loading.current ??= load(demo)
    loading.current.then(
      (loaded) => active && setData(loaded),
      (failure) => active && setError(failure),
    )
    return () => { active = false }
  }, [demo, error])

  useEffect(() => {
    // A reload must not start the demo again.
    if (data && params.has('demo')) setParams({}, { replace: true })
  }, [data, params, setParams])

  if (error) {
    return (
      <main className="card-page">
        <Logo />
        <div className="card">
          <h1>Serveri nuk pergjigjet</h1>
          <p>Nise backend-in ne portin 8000 dhe provo prape.</p>
          <p className="form-error" role="alert">{error.message}</p>
          <Button variant="dark" size="large" onClick={() => {
            loading.current = null
            setError(null)
          }}>Provo prape</Button>
        </div>
      </main>
    )
  }
  if (!data) return <p role="status" className="page-loading">Duke hapur harten…</p>
  return <Dashboard {...data} />
}

async function load(demo) {
  const [geojson, traffic, scenarios] = await Promise.all([
    apiGet('/road-network/segments'),
    apiGet('/road-network/traffic'),
    loadScenarios(),
  ])
  const roads = indexRoads(geojson)
  const shared = { geojson, roads, traffic }

  if (demo) {
    const design = demoDesign(roads, traffic)
    // An edited demo belongs to the user, so it is not used again.
    const old = scenarios.find((item) => designKey(item.design) === designKey(design))
    const first = old ?? await createScenario(design)
    return {
      ...shared,
      scenarios: old ? scenarios : [...scenarios, first],
      firstId: first.id,
      runAtStart: true,
    }
  }
  if (!scenarios.length) scenarios.push(await createScenario(newDesign('Skenari 1', traffic)))
  return { ...shared, scenarios, firstId: lastOpened(scenarios).id, runAtStart: false }
}

function demoDesign(roads, traffic) {
  const ids = [...roads.keys()].filter((id) => DEMO.blocks.includes(id.split('#')[0]))
  return withMeasure(newDesign(DEMO.name, traffic, DEMO.period), ids, CLOSURE)
}

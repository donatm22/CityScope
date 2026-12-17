import { lazy, Suspense, useEffect, useState } from 'react'
import { apiDelete, apiGet, apiPost, apiPut } from '../shared/api.js'

const path = '/scenarios'
const SegmentMap = lazy(() => import('../map/SegmentMap.jsx'))

function Field({ name, label, value, numeric = false }) {
  return (
    <label>{label}{' '}
      <input name={name} type={numeric ? 'number' : 'text'} defaultValue={value} required />
    </label>
  )
}

function data(event, numberFields) {
  event.preventDefault()
  const values = Object.fromEntries(new FormData(event.currentTarget))
  for (const field of numberFields) values[field] = Number(values[field])
  return values
}

function DetailsForm({ scenario, save }) {
  return (
    <form onSubmit={(event) => save(data(event, ['duration_s', 'seed']))}>
      <Field name="name" label="Emri" value={scenario?.name} />{' '}
      <Field name="duration_s" label="Kohezgjatja (s)" value={scenario?.duration_s ?? 900} numeric />{' '}
      <Field name="seed" label="Seed" value={scenario?.seed ?? 42} numeric />{' '}
      <button>{scenario ? 'Ruaj ndryshimet' : 'Krijo skenar'}</button>
    </form>
  )
}

export default function ScenariosPage() {
  const [scenarios, setScenarios] = useState([])
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [validation, setValidation] = useState(null)
  const [mapOpen, setMapOpen] = useState(false)
  const [segments, setSegments] = useState({})
  const scenario = scenarios.find(({ id }) => id === selected)
  const url = `${path}/${selected}`

  useEffect(() => {
    let active = true
    apiGet(path).then((items) => {
      if (active) setScenarios(items)
    }).catch((failure) => {
      if (active) setError(failure.message)
    })
    return () => { active = false }
  }, [])

  async function change(action) {
    setBusy(true)
    setError('')
    setValidation(null)
    try {
      await action()
      setScenarios(await apiGet(path))
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <h1>Skenaret</h1>
      {error && <p role="alert">{error}</p>}
      <fieldset disabled={busy}>
        <label>Skenari{' '}
          <select value={selected ?? ''} onChange={(event) => {
            setSelected(Number(event.target.value) || null)
            setValidation(null)
          }}>
            <option value="">Skenar i ri</option>
            {scenarios.map((item) => (
              <option key={item.id} value={item.id}>{item.id} — {item.name} ({item.status})</option>
            ))}
          </select>
        </label>
        {scenario?.status !== 'ARCHIVED' && (
          <DetailsForm key={selected ?? 'new'} scenario={scenario} save={(values) => change(async () => {
            if (scenario) await apiPut(url, values)
            else setSelected((await apiPost(path, values)).id)
          })} />
        )}
        {scenario && (
          <>
            {scenario.status !== 'ARCHIVED' && (
              <>
                <button type="button" aria-expanded={mapOpen} onClick={() => setMapOpen(!mapOpen)}>
                  {mapOpen ? 'Mbyll harten' : 'Zgjidh segment ne harte'}
                </button>
                {mapOpen && (
                  <Suspense fallback={<p role="status">Duke ngarkuar harten...</p>}>
                    <SegmentMap onSelect={(field, id) => setSegments((values) => ({ ...values, [field]: id }))} />
                  </Suspense>
                )}
              </>
            )}
            <h2>Rrjedhat e trafikut</h2>
            <ul>{scenario.traffic_flows.map((flow, index) => (
              <li key={index}>{flow.origin_edge_id} → {flow.destination_edge_id}, {flow.vehicles_per_hour}/h
                {' '}{scenario.status !== 'ARCHIVED' && <button onClick={() =>
                  change(() => apiDelete(`${url}/flows/${index}`))}>Hiq</button>}
              </li>
            ))}</ul>
            {scenario.status !== 'ARCHIVED' && (
              <form key={selected} onSubmit={(event) => {
                const values = data(event, ['vehicles_per_hour', 'begin_s', 'end_s'])
                change(() => apiPost(`${url}/flows`, values))
              }}>
                <Field key={segments.origin_edge_id} name="origin_edge_id" label="Segmenti i nisjes"
                  value={segments.origin_edge_id} />{' '}
                <Field key={segments.destination_edge_id} name="destination_edge_id" label="Segmenti i arritjes"
                  value={segments.destination_edge_id} />{' '}
                <Field name="vehicles_per_hour" label="Automjete ne ore" value={360} numeric />{' '}
                <Field name="begin_s" label="Fillimi (s)" value={0} numeric />{' '}
                <Field name="end_s" label="Fundi (s)" value={scenario.duration_s} numeric />{' '}
                <label>Klasa{' '}<select name="vehicle_class"><option>CAR</option><option>BUS</option><option>TRUCK</option></select></label>{' '}
                <button>Shto rrjedhe</button>
              </form>
            )}
            <h2>Kufizimet</h2>
            <ul>{scenario.restrictions.map((item, index) => (
              <li key={index}>{item.type} · {item.segment_id} · {item.start_s}–{item.end_s} s
                {' '}{scenario.status !== 'ARCHIVED' && <button onClick={() =>
                  change(() => apiDelete(`${url}/restrictions/${index}`))}>Hiq</button>}
              </li>
            ))}</ul>
            {scenario.status !== 'ARCHIVED' && (
              <>
                <form key={selected} onSubmit={(event) => {
                  const values = data(event, ['start_s', 'end_s', 'new_speed_limit_kmh'])
                  change(() => apiPost(`${url}/restrictions`, values))
                }}>
                  <label>Lloji{' '}<select name="type">
                    <option value="DIRECTION_CLOSURE">Mbyllje</option>
                    <option value="SPEED_REDUCTION">Ulje shpejtesie</option>
                  </select></label>{' '}
                  <Field key={segments.segment_id} name="segment_id" label="Segmenti" value={segments.segment_id} />{' '}
                  <Field name="start_s" label="Fillimi (s)" value={60} numeric />{' '}
                  <Field name="end_s" label="Fundi (s)" value={Math.min(540, scenario.duration_s)} numeric />{' '}
                  <Field name="new_speed_limit_kmh" label="Limiti per ulje (km/h)" value={30} numeric />{' '}
                  <button>Shto kufizim</button>
                </form>
                <button onClick={() => change(async () => {
                  setValidation(await apiPost(`${url}/validate`))
                })}>Valido</button>{' '}
                <button onClick={() => change(() => apiPost(`${url}/archive`))}>Arkivo</button>
              </>
            )}
            <form onSubmit={(event) => {
              const values = data(event, [])
              change(async () => setSelected((await apiPost(`${url}/variants`, values)).id))
            }}>
              <Field name="name" label="Emri i variantit" value={`${scenario.name} - Variant`} />{' '}
              <button>Krijo variant</button>
            </form>
            {validation && <p role="status">{validation.is_valid ? 'Skenari eshte READY.' : validation.errors.join(' · ')}</p>}
          </>
        )}
      </fieldset>
    </>
  )
}

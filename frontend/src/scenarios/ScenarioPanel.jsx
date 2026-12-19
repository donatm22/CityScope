import { useState } from 'react'
import Icon from '../shared/Icon.jsx'
import Segmented from '../shared/Segmented.jsx'
import { RangeSlider, Slider } from '../shared/Slider.jsx'
import { clock } from '../shared/time.js'
import {
  DEFAULT_PERIOD,
  normalTraffic,
  STEP_S,
  withDuration,
  withFlowChange,
  withoutFlows,
  withTraffic,
} from './design.js'
import { newDesign } from './useScenarios.js'

const MAX_DURATION_S = 1800
const PERIODS = [
  { value: 'morning', label: 'Mengjesi' },
  { value: 'midday', label: 'Mesdita' },
  { value: 'evening', label: 'Pasditja' },
]
const PERIOD_NOTES = {
  morning: 'Rreth ores 8–9, kur shumica hyne ne qytet.',
  midday: 'Mes dy piqeve, kur trafiku ecen me lehte.',
  evening: 'Rreth ores 16–17, kur shumica dalin prej qytetit.',
}
const CLASSES = [
  { value: 'CAR', label: 'Vetura' },
  { value: 'BUS', label: 'Autobuse' },
  { value: 'TRUCK', label: 'Kamione' },
]

/** The left panel: which scenario, how long, and how much traffic. `ownTraffic` is from `ownFlows`. */
export default function ScenarioPanel({
  store, traffic, roads, ownTraffic, outdated, addingFlow, onAddFlow, onFocusFlow, onBlurFlow, onError,
}) {
  const { current, change } = store
  const { design } = current
  const normal = normalTraffic(design, traffic)
  // At 0% the design has no flows that tell the period.
  const [lastPeriod, setLastPeriod] = useState(normal.period ?? DEFAULT_PERIOD)
  const period = normal.period ?? lastPeriod
  const perHour = design.traffic_flows.reduce((sum, flow) => sum + flow.vehicles_per_hour, 0)

  return (
    <>
      <ScenarioPicker key={current.id} store={store} traffic={traffic} outdated={outdated} onError={onError} />

      <section className="panel-section">
        <h2>Kohezgjatja</h2>
        <Slider
          label="Koha qe simulohet"
          min={120}
          max={Math.max(MAX_DURATION_S, design.duration_s)}
          step={60}
          value={design.duration_s}
          format={(value) => `${Math.round(value / 60)} min`}
          onChange={(value) => change((old) => withDuration(old, value))}
        />
      </section>

      <section className="panel-section">
        <h2>Trafiku</h2>
        <Segmented
          label="Koha e dites"
          options={PERIODS}
          value={period}
          onChange={(value) => {
            setLastPeriod(value)
            change((old) => withTraffic(old, traffic, value, normal.percent || 100))
          }}
        />
        <p className="panel-note">{PERIOD_NOTES[period]}</p>
        <Slider
          label="Trafiku i qytetit"
          min={0}
          max={Math.max(200, normal.percent)}
          step={10}
          value={normal.percent}
          format={(value) => `${value}%`}
          onChange={(value) => {
            setLastPeriod(period)
            change((old) => withTraffic(old, traffic, period, value))
          }}
        />
        <p className="panel-note">
          {perHour.toLocaleString('de-DE')} automjete ne ore. 100% eshte vleresimi per
          sot: numerimet e vitit 2017, te rritura sa numri i veturave ne Kosove.
        </p>
      </section>

      <section className="panel-section">
        <h2>Trafik shtese</h2>
        {ownTraffic.map(({ flow, index }) => (
          <FlowCard
            key={index}
            flow={flow}
            duration={design.duration_s}
            from={roads.get(flow.origin_edge_id)?.name ?? flow.origin_edge_id}
            to={roads.get(flow.destination_edge_id)?.name ?? flow.destination_edge_id}
            onFocus={() => onFocusFlow(flow)}
            onBlur={onBlurFlow}
            onChange={(values) => change((old) => withFlowChange(old, index, values))}
            onRemove={() => {
              onBlurFlow()
              change((old) => withoutFlows(old, [index]))
            }}
          />
        ))}
        <button
          type="button"
          className="add-row"
          aria-pressed={addingFlow}
          onClick={onAddFlow}
        >
          <Icon name="plus" />
          {addingFlow ? 'Kliko ne harte…' : 'Shto trafik mes dy pikave'}
          <kbd className="key" aria-hidden="true">T</kbd>
        </button>
      </section>

      <details className="panel-section panel-details">
        <summary>Te avancuara <Icon name="chevron" /></summary>
        <label className="seed">
          <span>Fara e rastesise</span>
          <input
            type="number"
            min="0"
            step="1"
            value={design.seed}
            onChange={(event) => {
              const seed = event.target.valueAsNumber
              if (Number.isSafeInteger(seed) && seed >= 0) change((old) => ({ ...old, seed }))
            }}
          />
        </label>
        <p className="panel-note">
          E njejta fare jep gjithmone te njejtin simulim. Ndryshoje per ta provuar
          me vetura te tjera.
        </p>
      </details>
    </>
  )
}

function ScenarioPicker({ store, traffic, outdated, onError }) {
  const { scenarios, current, change } = store
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [archiving, setArchiving] = useState(false)
  const { design } = current

  async function run(action) {
    setBusy(true)
    try {
      await action()
    } catch (error) {
      onError(error.message)
    } finally {
      setBusy(false)
      setOpen(false)
    }
  }

  return (
    <section className="panel-section picker">
      <h2>Skenari</h2>
      <div className="picker-name">
        <input
          aria-label="Emri i skenarit"
          value={design.name}
          maxLength={80}
          onChange={(event) => change((old) => ({ ...old, name: event.target.value }))}
        />
        <button
          type="button"
          className="icon-button"
          aria-label="Skenaret e tjere"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <Icon name="chevron" />
        </button>
      </div>
      {open && (
        <ul className="picker-list">
          {scenarios.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                aria-current={item.id === current.id}
                onClick={() => run(() => store.open(item.id))}
              >
                {item.design.name || 'Pa emer'}
                {item.id === current.id && <Icon name="check" />}
              </button>
            </li>
          ))}
        </ul>
      )}
      {archiving ? (
        <div className="picker-actions">
          <span>Ta heqim nga lista?</span>
          <button type="button" disabled={busy} onClick={() => run(store.archive)}>Po, arkivo</button>
          <button type="button" onClick={() => setArchiving(false)}>Jo</button>
        </div>
      ) : (
        <div className="picker-actions">
          <button
            type="button"
            disabled={busy}
            onClick={() => run(() => store.add(newDesign(`Skenari ${scenarios.length + 1}`, traffic)))}
          >
            <Icon name="plus" /> Skenar i ri
          </button>
          <button
            type="button"
            disabled={busy || outdated}
            onClick={() => run(() => store.add({ ...design, name: `${design.name} (kopje)` }))}
          >
            <Icon name="copy" /> Kopjo
          </button>
          <button
            type="button"
            disabled={busy || scenarios.length < 2}
            onClick={() => setArchiving(true)}
          >
            <Icon name="archive" /> Arkivo
          </button>
        </div>
      )}
    </section>
  )
}

function FlowCard({ flow, duration, from, to, onFocus, onBlur, onChange, onRemove }) {
  return (
    <article className="card-item" onMouseEnter={onFocus} onMouseLeave={onBlur}>
      <header>
        <Icon name="route" />
        <h3>{from} <span aria-label="deri te">→</span> {to}</h3>
        <button type="button" className="icon-button" aria-label="Hiqe kete trafik" onClick={onRemove}>
          <Icon name="close" />
        </button>
      </header>
      <Slider
        label="Automjete ne ore"
        min={20}
        max={Math.max(1200, flow.vehicles_per_hour)}
        step={20}
        value={flow.vehicles_per_hour}
        onChange={(vehicles_per_hour) => onChange({ vehicles_per_hour })}
      />
      <RangeSlider
        label="Koha"
        min={0}
        max={duration}
        step={STEP_S}
        value={[flow.begin_s, flow.end_s]}
        format={clock}
        onChange={([begin_s, end_s]) => onChange({ begin_s, end_s })}
      />
      <Segmented
        label="Lloji i automjetit"
        options={CLASSES}
        value={flow.vehicle_class}
        onChange={(vehicle_class) => onChange({ vehicle_class })}
      />
    </article>
  )
}

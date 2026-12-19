import { useEffect, useEffectEvent, useMemo, useState } from 'react'
import ResultsPanel from '../analysis/ResultsPanel.jsx'
import { roadDeltas } from '../analysis/results.js'
import CityMap from '../map/CityMap.jsx'
import MapPopup from '../map/MapPopup.jsx'
import { boundsOf, roadsInScope } from '../map/roads.js'
import {
  CLOSURE,
  DEFAULT_PERIOD,
  designKey,
  isOutdated,
  measures,
  normalTraffic,
  ownFlows,
  readIssues,
  segmentTraffic,
  SPEED,
  withCurrentRoads,
  withFlow,
  withMeasure,
  withoutFlows,
  withoutMeasures,
} from '../scenarios/design.js'
import MeasureList from '../scenarios/MeasureList.jsx'
import RoadCard from '../scenarios/RoadCard.jsx'
import ScenarioPanel from '../scenarios/ScenarioPanel.jsx'
import { useScenarios } from '../scenarios/useScenarios.js'
import { apiGet } from '../shared/api.js'
import Button from '../shared/Button.jsx'
import Icon from '../shared/Icon.jsx'
import Logo from '../shared/Logo.jsx'
import { useShortcuts } from '../shared/useShortcuts.js'
import Timeline from '../simulation/Timeline.jsx'
import { usePlayback } from '../simulation/usePlayback.js'
import { useSimulation } from '../simulation/useSimulation.js'
import HelpDialog from './HelpDialog.jsx'
import ToolDock from './ToolDock.jsx'
import { useFlowRoutes } from './useFlowRoutes.js'

const PANEL_SPACE = 344
const NARROW = '(max-width: 900px)'
const NO_MARKS = new Map()
const SAVING = { saving: 'Duke ruajtur…', saved: 'E ruajtur', error: 'Nuk u ruajt' }

/** The map fills the page. The scenario is on the left, measures and results on the right. */
export default function Dashboard({
  geojson, roads, traffic, scenarios, firstId, runAtStart,
}) {
  const store = useScenarios(scenarios, firstId)
  const { current, change, saving } = store
  const { design } = current
  const simulation = useSimulation()
  const { job, result } = simulation

  const [view, setView] = useState(null)
  const [narrow] = useState(() => matchMedia(NARROW).matches)
  const [leftOpen, setLeftOpen] = useState(!narrow)
  const [rightOpen, setRightOpen] = useState(!narrow)
  const [tab, setTab] = useState(runAtStart ? 'results' : 'measures')
  const [mapView, setMapView] = useState('vehicles')
  const [tool, setTool] = useState('select')
  const [scope, setScope] = useState('block')
  const [bothDirections, setBothDirections] = useState(true)
  const [picked, setPicked] = useState(null)
  const [hovered, setHovered] = useState(null)
  const [pointed, setPointed] = useState(null)
  const [flowStart, setFlowStart] = useState(null)
  const [message, setMessage] = useState('')
  const [helpOpen, setHelpOpen] = useState(false)

  // The card of a road closes when another scenario is opened.
  const selected = picked?.scenarioId === current.id ? picked : null
  const closeCard = () => setPicked(null)

  const { period, percent: level } = normalTraffic(design, traffic)
  const load = useMemo(
    () => segmentTraffic(traffic, period ?? DEFAULT_PERIOD),
    [traffic, period],
  )
  const outdated = isOutdated(design, roads, traffic)
  const flows = outdated ? [] : ownFlows(design, traffic)
  const routes = useFlowRoutes(flows.map(({ flow }) => flow), roads)
  const issues = readIssues(saving.result?.errors ?? [])
  const ready = saving.state === 'saved' && saving.result.is_valid
  const running = job.phase === 'running'

  const showResult = tab === 'results' && result !== null && !running
  const isCurrent = result?.scenarioId === current.id
  const stale = isCurrent && result.key !== designKey(design)
  // The bars and the closed roads belong to the shown simulation.
  const shownMeasures = measures(design, roads)
  const firstStart = Math.min(...design.restrictions.map((item) => item.start_s))
  const playback = usePlayback({
    runs: showResult ? {
      before: result.before?.run_id, after: result.after.run_id,
    } : null,
    duration: result?.after.duration_s ?? design.duration_s,
    start: 0,
    draw: (vehicles) => view?.layers.setVehicles(mapView === 'vehicles' ? vehicles : []),
  })
  const playSecond = showResult ? Math.floor(playback.time) : null

  const deltas = useMemo(
    () => (result?.comparison ? roadDeltas(result.comparison) : NO_MARKS),
    [result],
  )
  const marks = useMemo(() => {
    if (showResult && mapView === 'difference') {
      return new Map([...deltas].map(([id, delta]) => [id, { delta }]))
    }
    // An older simulation can have had other measures than the opened scenario.
    if (showResult && !isCurrent) return NO_MARKS
    return new Map(design.restrictions.map((item) => [item.segment_id, {
      mode: item.type === CLOSURE ? 'closed' : 'slow',
      faded: playSecond !== null && (playback.side === 'before'
        || playSecond < item.start_s || playSecond >= item.end_s),
    }]))
  }, [showResult, isCurrent, mapView, deltas, design.restrictions, playSecond, playback.side])

  const targetScope = tool === 'route' ? 'segment' : scope
  const target = selected?.id ?? hovered
  const highlight = useMemo(() => {
    if (pointed) return pointed
    const ids = target
      ? roadsInScope(roads, target, targetScope, bothDirections && tool !== 'route') : []
    return flowStart ? [...ids, flowStart] : ids
  }, [roads, target, targetScope, bothDirections, tool, pointed, flowStart])

  useEffect(() => view?.layers.setMarks(marks), [view, marks])
  useEffect(() => view?.layers.setHighlight(highlight), [view, highlight])
  useEffect(() => view?.layers.setRoutes(showResult ? [] : routes), [view, routes, showResult])

  const padding = useMemo(() => ({
    top: 0,
    bottom: 60,
    left: leftOpen && !narrow ? PANEL_SPACE : 0,
    right: rightOpen && !narrow ? PANEL_SPACE : 0,
  }), [leftOpen, rightOpen, narrow])
  useEffect(() => {
    view?.map.easeTo({ padding, duration: 200 })
  }, [view, padding])

  // Show the last results of the opened scenario.
  const openScenario = useEffectEvent(() => {
    if (runAtStart && current.id === firstId && !result) run()
    else simulation.restore(current)
  })
  useEffect(() => openScenario(), [current.id])

  async function run() {
    if (outdated) return
    closeCard()
    chooseTool('select')
    setMessage('')
    let report
    try {
      report = await store.save()
    } catch (error) {
      setMessage(error.message)
      return
    }
    if (report && !report.is_valid) {
      setTab('measures')
      setRightOpen(true)
      return
    }
    setTab('results')
    setRightOpen(true)
    setMapView('vehicles')
    const finished = await simulation.simulate(current)
    if (!finished) return
    playback.setSide('after')
    playback.seek(Number.isFinite(firstStart) ? firstStart - 15 : 0)
    playback.setPlaying(true)
  }

  function chooseTool(next) {
    setTool(next)
    closeCard()
    setFlowStart(null)
    if (next !== 'select') setTab('measures')
  }

  function edit(update) {
    setTab('measures')
    change(update)
  }

  function measureAt(id, type) {
    const ids = roadsInScope(roads, id, scope, bothDirections)
    const now = design.restrictions.find((item) => item.segment_id === id)
    edit((old) => (now?.type === type ? withoutMeasures(old, ids) : withMeasure(old, ids, type)))
    closeCard()
    if (!narrow) setRightOpen(true)
  }

  async function addFlow(id) {
    if (!flowStart) {
      setFlowStart(id)
      return
    }
    const from = flowStart
    setFlowStart(null)
    try {
      const destination = await reachable(from, id, roads)
      edit((old) => withFlow(old, from, destination))
      setTool('select')
      if (!narrow) setLeftOpen(true)
    } catch (error) {
      setMessage(error.status === 404 ? 'Nuk ka rruge mes ketyre dy pikave.' : error.message)
    }
  }

  function clickMap(id, position) {
    setMessage('')
    if (!id || running) {
      closeCard()
      return
    }
    if (tool === 'select') setPicked({ id, position, scenarioId: current.id })
    else if (tool === 'route') addFlow(id)
    else measureAt(id, tool === 'block' ? CLOSURE : SPEED)
  }

  function startFlow(id) {
    chooseTool('route')
    setFlowStart(id)
  }

  function focus(ids, map = view?.map, options = {}) {
    const known = ids.filter((id) => roads.has(id))
    if (known.length) {
      map?.fitBounds(boundsOf(roads, known), {
        padding: 120, maxZoom: 17, pitch: map.getPitch(), bearing: map.getBearing(), ...options,
      })
    }
  }

  function openView(next) {
    setView(next)
    // The demo starts by itself, so show where it happens and the roads around it.
    // It jumps, because moving the padding would stop an animation.
    if (next && runAtStart) {
      const closed = design.restrictions.map((item) => item.segment_id)
      focus(closed, next.map, { maxZoom: 15.2, duration: 0 })
    }
  }

  async function openDemo() {
    await store.save().catch(() => {})
    window.location.assign('/app?demo=agim-ramadani')
  }

  function togglePitch() {
    view?.map.easeTo({ pitch: view.map.getPitch() > 1 ? 0 : 50 })
  }

  // The dialog has its own keys while it is open.
  useShortcuts(helpOpen ? {} : {
    v: () => chooseTool('select'),
    b: () => (selected ? measureAt(selected.id, CLOSURE) : chooseTool('block')),
    s: () => (selected ? measureAt(selected.id, SPEED) : chooseTool('slow')),
    t: () => (selected ? startFlow(selected.id) : chooseTool('route')),
    z: store.undo,
    r: () => { if (!running) run() },
    ' ': () => { if (showResult) playback.toggle() },
    Escape: () => chooseTool('select'),
    '?': () => setHelpOpen(true),
  })

  const road = selected && roads.get(selected.id)
  const measured = selected
    && design.restrictions.find((item) => item.segment_id === selected.id)?.type
  const hoveredRoad = tool !== 'select' && hovered ? roads.get(hovered) : null

  return (
    <main
      className="dashboard"
      style={{ '--left-space': `${padding.left}px`, '--right-space': `${padding.right}px` }}
    >
      <h1 className="visually-hidden">Harta e simulimit</h1>
      <CityMap
        geojson={geojson}
        padding={padding}
        onReady={openView}
        onHover={setHovered}
        onClick={clickMap}
      />
      {view && road && (
        <MapPopup map={view.map} position={selected.position} padding={padding}>
          <RoadCard
            road={road}
            roads={roads}
            scope={road.named || scope !== 'street' ? scope : 'block'}
            bothDirections={bothDirections}
            vehiclesPerHour={Math.round(((load.get(road.id) ?? 0) * level) / 100)}
            measured={measured}
            onScope={setScope}
            onBothDirections={setBothDirections}
            onMeasure={(type) => measureAt(road.id, type)}
            onOpen={() => measureAt(road.id, measured)}
            onFlow={() => startFlow(road.id)}
            onClose={closeCard}
          />
        </MapPopup>
      )}

      <aside className="panel panel-left" aria-label="Skenari" data-open={leftOpen}>
        <header className="panel-head">
          <Logo />
          <button type="button" className="icon-button" aria-label="Mbylle panelin e skenarit" onClick={() => setLeftOpen(false)}>
            <Icon name="close" />
          </button>
        </header>
        <div className="panel-body">
          <ScenarioPanel
            store={{ ...store, change: edit }}
            traffic={traffic}
            roads={roads}
            ownTraffic={flows}
            outdated={outdated}
            addingFlow={tool === 'route'}
            onAddFlow={() => chooseTool(tool === 'route' ? 'select' : 'route')}
            onFocusFlow={(flow) => setPointed([flow.origin_edge_id, flow.destination_edge_id])}
            onBlurFlow={() => setPointed(null)}
            onError={setMessage}
          />
        </div>
        <footer className="panel-foot panel-foot-split">
          {/* An outdated scenario cannot be saved until the user updates it. */}
          <span role="status" data-state={saving.state}>{!outdated && SAVING[saving.state]}</span>
          <button type="button" className="text-button" disabled={!store.canUndo} onClick={store.undo}>
            <Icon name="replay" /> Ktheje <kbd className="key" aria-hidden="true">Z</kbd>
          </button>
        </footer>
      </aside>

      <aside className="panel panel-right" aria-label="Masat dhe rezultatet" data-open={rightOpen}>
        <header className="panel-head">
          <div className="tabs" role="tablist">
            <Tab id="measures" tab={tab} onTab={setTab}>
              Masat {shownMeasures.length > 0 && <small>{shownMeasures.length}</small>}
            </Tab>
            <Tab id="results" tab={tab} onTab={setTab}>Rezultatet</Tab>
          </div>
          <button type="button" className="icon-button" aria-label="Mbylle panelin e masave" onClick={() => setRightOpen(false)}>
            <Icon name="close" />
          </button>
        </header>
        <div className="panel-body" role="tabpanel">
          {tab === 'measures' ? (
            <>
              {outdated ? (
                <div className="notice notice-bad" role="alert">
                  <p>
                    Ky skenar eshte bere me harten ose trafikun e vjeter.
                    Perditesimi i mban masat qe ende vlejne dhe e kthen trafikun ne normal.
                  </p>
                  <Button onClick={() => edit((old) => withCurrentRoads(old, roads, traffic))}>
                    Perditeso skenarin
                  </Button>
                </div>
              ) : (
                <Issues
                  issues={issues}
                  error={saving.state === 'error' ? saving.error.message : ''}
                  onRemoveFlows={() => edit((old) => withoutFlows(old, issues.blockedFlows))}
                />
              )}
              {!outdated && (
                <MeasureList
                  design={design}
                  roads={roads}
                  change={edit}
                  onFocus={(ids) => focus(ids)}
                  onHover={setPointed}
                />
              )}
            </>
          ) : (
            <ResultsPanel
              job={job}
              result={result}
              stale={stale}
              roads={roads}
              view={mapView}
              onView={(next) => {
                playback.setPlaying(false)
                setMapView(next)
              }}
              onFocus={(ids) => focus(ids)}
              onHover={setPointed}
              onCompare={simulation.compare}
              onCancel={simulation.cancel}
            />
          )}
        </div>
        <footer className="panel-foot">
          <Button
            variant="dark"
            size="large"
            wide
            keyHint="R"
            disabled={running || outdated || (saving.state === 'saved' && !ready)}
            onClick={run}
          >
            {running ? 'Duke simuluar…' : 'Simulo'}
          </Button>
        </footer>
      </aside>

      {!leftOpen && (
        <Button className="open-panel open-left" onClick={() => {
          setLeftOpen(true)
          if (narrow) setRightOpen(false)
        }}><Icon name="settings" /> Skenari</Button>
      )}
      {!rightOpen && (
        <Button className="open-panel open-right" onClick={() => {
          setRightOpen(true)
          if (narrow) setLeftOpen(false)
        }}><Icon name="chart" /> Masat</Button>
      )}

      <Button className="open-help" onClick={() => setHelpOpen(true)}>
        <Icon name="help" /> Ndihme
      </Button>
      {helpOpen && <HelpDialog onClose={() => setHelpOpen(false)} onDemo={openDemo} />}

      <div className="map-bottom">
        {(message || hoveredRoad || flowStart || tool === 'route') && !showResult && (
          <p className="hint" role="status">
            {message || hintFor(tool, flowStart, hoveredRoad)}
          </p>
        )}
        {showResult && mapView === 'vehicles' && (
          <Timeline
            playback={playback}
            duration={result.after.duration_s}
            measures={isCurrent ? shownMeasures : []}
            comparable={Boolean(result.before)}
          />
        )}
        {!showResult && (
          <ToolDock
            tool={tool}
            scope={scope}
            bothDirections={bothDirections}
            onTool={chooseTool}
            onScope={setScope}
            onBothDirections={setBothDirections}
            onPitch={togglePitch}
          />
        )}
      </div>
    </main>
  )
}

function Tab({ id, tab, onTab, children }) {
  return (
    <button type="button" role="tab" aria-selected={tab === id} onClick={() => onTab(id)}>
      {children}
    </button>
  )
}

function Issues({ issues, error, onRemoveFlows }) {
  const count = issues.blockedFlows.length
  return (
    <>
      {error && <p className="notice notice-bad" role="alert">{error}</p>}
      {issues.messages.map((text) => (
        <p className="notice notice-bad" role="alert" key={text}>{text}</p>
      ))}
      {count > 0 && (
        <div className="notice notice-bad" role="alert">
          <p>
            {count === 1 ? 'Nje drejtim i trafikut mbetet' : `${count} drejtime te trafikut mbeten`}
            {' '}pa asnje rruge, sepse mbyllja ua nderpret hyrjen ose daljen.
          </p>
          <Button onClick={onRemoveFlows}>Hiqe ate trafik</Button>
        </div>
      )}
    </>
  )
}

function hintFor(tool, flowStart, road) {
  const name = road ? ` · ${road.name}` : ''
  if (tool === 'route') {
    return (flowStart ? 'Kliko ku arrin trafiku' : 'Kliko prej ku niset trafiku') + name
  }
  return (tool === 'block' ? 'Kliko per ta mbyllur' : 'Kliko per ta ngadalesuar') + name
}

/** A click on a two-way road can hit the wrong side, so both sides are tried. */
async function reachable(from, to, roads) {
  const route = (id) => {
    const query = new URLSearchParams({ origin_id: from, destination_id: id })
    return apiGet(`/road-network/route?${query}`)
  }
  try {
    await route(to)
    return to
  } catch (error) {
    const opposite = roads.get(to)?.opposite_id
    if (error.status !== 404 || !opposite) throw error
    await route(opposite)
    return opposite
  }
}

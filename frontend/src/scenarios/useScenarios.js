import { useEffect, useRef, useState } from 'react'
import { apiGet, apiPost, apiPut } from '../shared/api.js'
import { createAutosave } from './autosave.js'
import { DEFAULT_PERIOD, toDesign, withTraffic } from './design.js'

const LAST_OPENED = 'cityscope.scenario'
const MAX_UNDO = 50
// A dragged slider makes many changes, but one undo should take back all of them.
const SAME_CHANGE_MS = 700

const NEW = { duration_s: 900, seed: 42, traffic_flows: [], restrictions: [] }

/** Load the scenarios that can be edited. */
export async function loadScenarios() {
  const scenarios = await apiGet('/scenarios')
  return scenarios.filter((item) => item.status !== 'ARCHIVED').map(toEntry)
}

export async function createScenario(design) {
  const { name, duration_s, seed } = design
  const { id } = await apiPost('/scenarios', { name, duration_s, seed })
  return toEntry(await apiPut(`/scenarios/${id}/design`, design))
}

export function newDesign(name, traffic, period = DEFAULT_PERIOD) {
  return withTraffic({ ...NEW, name }, traffic, period, 100)
}

export function lastOpened(scenarios) {
  const id = Number(localStorage.getItem(LAST_OPENED))
  return scenarios.find((item) => item.id === id) ?? scenarios[0]
}

function toEntry(scenario) {
  return { id: scenario.id, design: toDesign(scenario) }
}

async function saveEntry({ id, design }) {
  const name = design.name.trim() || 'Pa emer'
  await apiPut(`/scenarios/${id}/design`, { ...design, name })
  return apiPost(`/scenarios/${id}/validate`)
}

/**
 * The scenarios of the dashboard. Every change is saved and validated by
 * itself, so there is no save button.
 */
export function useScenarios(initial, firstId) {
  const [scenarios, setScenarios] = useState(initial)
  const [currentId, setCurrentId] = useState(firstId)
  const [saving, setSaving] = useState({ state: 'saving' })
  const [autosave] = useState(() => createAutosave(saveEntry, setSaving))
  const [past, setPast] = useState([])
  const lastChange = useRef(0)
  const current = scenarios.find((item) => item.id === currentId)

  // The opened scenario is validated once, even before the first change.
  useEffect(() => {
    autosave.schedule(initial.find((item) => item.id === firstId))
    return () => { autosave.flush().catch(() => {}) }
  }, [autosave, initial, firstId])

  useEffect(() => {
    localStorage.setItem(LAST_OPENED, currentId)
  }, [currentId])

  function store(design) {
    setScenarios(scenarios.map((item) => item.id === currentId ? { ...item, design } : item))
    autosave.schedule({ id: currentId, design })
  }

  function change(update) {
    const now = Date.now()
    if (now - lastChange.current > SAME_CHANGE_MS) {
      setPast([...past.slice(-MAX_UNDO), current.design])
    }
    lastChange.current = now
    store(update(current.design))
  }

  function undo() {
    if (!past.length) return
    lastChange.current = 0
    setPast(past.slice(0, -1))
    store(past.at(-1))
  }

  async function open(entry) {
    await autosave.flush().catch(() => {})
    setPast([])
    setCurrentId(entry.id)
    autosave.schedule(entry)
  }

  async function add(design) {
    const entry = await createScenario(design)
    setScenarios((items) => [...items, entry])
    await open(entry)
  }

  async function archive() {
    await autosave.flush().catch(() => {})
    await apiPost(`/scenarios/${currentId}/archive`)
    const others = scenarios.filter((item) => item.id !== currentId)
    setScenarios(others)
    await open(others[0])
  }

  return {
    scenarios,
    current,
    saving,
    canUndo: past.length > 0,
    change,
    undo,
    open: (id) => open(scenarios.find((item) => item.id === id)),
    add,
    archive,
    save: autosave.flush,
  }
}

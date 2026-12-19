/**
 * Changes to a scenario before it is saved.
 *
 * A design is the body of `PUT /scenarios/{id}/design`. Every function returns
 * a new design, so the page can undo a change by keeping the old one.
 */

/** Times move in steps of this many seconds. */
export const STEP_S = 30
export const CLOSURE = 'DIRECTION_CLOSURE'
export const SPEED = 'SPEED_REDUCTION'
/** The periods of the day with normal traffic. */
export const PERIODS = ['morning', 'midday', 'evening']
export const DEFAULT_PERIOD = 'midday'

// Nobody adds so many routes by hand. They are normal traffic from an old estimate.
const MAX_OWN_FLOWS = 40
const DEFAULT_START_S = 60
const DEFAULT_END_S = 540
const DEFAULT_SPEED_KMH = 20

export function toDesign({ name, duration_s, seed, traffic_flows, restrictions }) {
  return { name, duration_s, seed, traffic_flows, restrictions }
}

/** Change the duration and keep every time inside it. */
export function withDuration(design, duration_s) {
  return {
    ...design,
    duration_s,
    traffic_flows: design.traffic_flows.map((flow) => {
      const untilTheEnd = flow.end_s === design.duration_s
      const end_s = untilTheEnd ? duration_s : Math.min(flow.end_s, duration_s)
      return { ...flow, begin_s: startBefore(flow.begin_s, end_s), end_s }
    }),
    restrictions: design.restrictions.map((item) => {
      const end_s = Math.min(item.end_s, duration_s)
      return { ...item, start_s: startBefore(item.start_s, end_s), end_s }
    }),
  }
}

function startBefore(start, end) {
  return start < end ? start : Math.max(0, end - STEP_S)
}

// Traffic

const pairOf = (flow) => `${flow.origin_edge_id} ${flow.destination_edge_id}`

/** Tell if the design was made with an older network or an older normal traffic. */
export function isOutdated(design, roads, traffic) {
  return ownFlows(design, traffic).length > MAX_OWN_FLOWS
    || design.restrictions.some((item) => !roads.has(item.segment_id))
    || design.traffic_flows.some((flow) => (
      !roads.has(flow.origin_edge_id) || !roads.has(flow.destination_edge_id)
    ))
}

/** Keep the measures on known roads and start again with normal traffic. */
export function withCurrentRoads(design, roads, traffic) {
  const restrictions = design.restrictions.filter((item) => roads.has(item.segment_id))
  const empty = { ...design, traffic_flows: [], restrictions }
  return withTraffic(empty, traffic, DEFAULT_PERIOD, 100)
}

function isNormal(flow, design, pairs) {
  return pairs.has(pairOf(flow)) && flow.vehicle_class === 'CAR'
    && flow.begin_s === 0 && flow.end_s === design.duration_s
}

/**
 * Which normal traffic a design has: `{ period, percent }`, in steps of 10.
 *
 * A design only stores its flows, so this is the period that is closest to them.
 * `traffic` is from `/road-network/traffic`. The period is null without traffic.
 */
export function normalTraffic(design, traffic) {
  const routes = new Map(traffic.map((route) => [pairOf(route), route.vehicles_per_hour]))
  const flows = design.traffic_flows.filter((flow) => isNormal(flow, design, routes))
  const total = sum(flows.map((flow) => flow.vehicles_per_hour))
  if (!total) return { period: null, percent: 0 }

  let best = null
  for (const period of PERIODS) {
    const normal = flows.map((flow) => routes.get(pairOf(flow))[period])
    const share = total / sum(normal)
    const error = sum(flows.map((flow, index) => (
      Math.abs(flow.vehicles_per_hour - normal[index] * share)
    )))
    if (!best || error < best.error) {
      best = { period, percent: Math.round(share * 10) * 10, error }
    }
  }
  return { period: best.period, percent: best.percent }
}

/** Replace the normal traffic and keep the routes that the user added. */
export function withTraffic(design, traffic, period, percent) {
  const normal = percent === 0 ? [] : traffic.map((route) => ({
    origin_edge_id: route.origin_edge_id,
    destination_edge_id: route.destination_edge_id,
    vehicles_per_hour: Math.max(1, Math.round((route.vehicles_per_hour[period] * percent) / 100)),
    begin_s: 0,
    end_s: design.duration_s,
    vehicle_class: 'CAR',
  }))
  const own = ownFlows(design, traffic).map(({ flow }) => flow)
  return { ...design, traffic_flows: [...normal, ...own] }
}

/** The routes that the user added, with their position in the design. */
export function ownFlows(design, traffic) {
  const pairs = new Set(traffic.map(pairOf))
  return design.traffic_flows
    .map((flow, index) => ({ flow, index }))
    .filter(({ flow }) => !isNormal(flow, design, pairs))
}

export function withFlow(design, origin_edge_id, destination_edge_id) {
  const flow = {
    origin_edge_id,
    destination_edge_id,
    vehicles_per_hour: 300,
    begin_s: 0,
    end_s: design.duration_s,
    vehicle_class: 'CAR',
  }
  return { ...design, traffic_flows: [...design.traffic_flows, flow] }
}

export function withFlowChange(design, index, change) {
  return {
    ...design,
    traffic_flows: design.traffic_flows.map((flow, position) => (
      position === index ? { ...flow, ...change } : flow
    )),
  }
}

export function withoutFlows(design, indexes) {
  const removed = new Set(indexes)
  return {
    ...design,
    traffic_flows: design.traffic_flows.filter((_, index) => !removed.has(index)),
  }
}

/** How many vehicles want to use each segment in one hour of normal traffic. */
export function segmentTraffic(traffic, period) {
  const load = new Map()
  for (const { segment_ids, vehicles_per_hour } of traffic) {
    for (const id of segment_ids) load.set(id, (load.get(id) ?? 0) + vehicles_per_hour[period])
  }
  return load
}

// Closures and speed reductions

/** Put a measure on the segments. It replaces the measures that they had. */
export function withMeasure(design, segmentIds, type) {
  const end_s = Math.min(DEFAULT_END_S, design.duration_s)
  const start_s = startBefore(DEFAULT_START_S, end_s)
  const restrictions = segmentIds.map((segment_id) => ({
    type,
    segment_id,
    start_s,
    end_s,
    reason: '',
    exempt_classes: [],
    new_speed_limit_kmh: type === SPEED ? DEFAULT_SPEED_KMH : null,
  }))
  const others = withoutMeasures(design, segmentIds).restrictions
  return { ...design, restrictions: [...others, ...restrictions] }
}

export function withoutMeasures(design, segmentIds) {
  const removed = new Set(segmentIds)
  return {
    ...design,
    restrictions: design.restrictions.filter((item) => !removed.has(item.segment_id)),
  }
}

export function withMeasureChange(design, segmentIds, change) {
  const changed = new Set(segmentIds)
  return {
    ...design,
    restrictions: design.restrictions.map((item) => (
      changed.has(item.segment_id) ? { ...item, ...change } : item
    )),
  }
}

/** Equal measures on one street are one item for the user. */
export function measures(design, roads) {
  const groups = new Map()
  design.restrictions.forEach((item, index) => {
    const name = roads.get(item.segment_id)?.name ?? item.segment_id
    const key = JSON.stringify([
      item.type, name, item.start_s, item.end_s, item.new_speed_limit_kmh, item.exempt_classes,
    ])
    const group = groups.get(key)
    if (group) group.segmentIds.push(item.segment_id)
    // The position stays the same while the user drags a slider.
    else groups.set(key, { ...item, id: index, name, segmentIds: [item.segment_id] })
  })
  return [...groups.values()]
}

// Comparing designs and reading the validation

/** Two designs with the same key give the same simulation without measures. */
export function trafficKey({ duration_s, seed, traffic_flows }) {
  return JSON.stringify([duration_s, seed, traffic_flows.map(flowValues)])
}

export function designKey(design) {
  return JSON.stringify([trafficKey(design), design.restrictions.map((item) => [
    item.type, item.segment_id, item.start_s, item.end_s,
    item.new_speed_limit_kmh, item.exempt_classes,
  ])])
}

function flowValues(flow) {
  return [
    flow.origin_edge_id, flow.destination_edge_id, flow.vehicles_per_hour,
    flow.begin_s, flow.end_s, flow.vehicle_class,
  ]
}

/** Split the validation errors into flows without a route and other messages. */
export function readIssues(errors) {
  const blockedFlows = []
  const messages = []
  for (const error of errors) {
    const blocked = /^Traffic flow (\d+): No route /.exec(error)
    if (blocked) blockedFlows.push(Number(blocked[1]) - 1)
    else if (error.startsWith('The scenario needs at least one traffic flow')) {
      messages.push('Nuk ka trafik. Ngrite nivelin e trafikut ose shto nje rruge.')
    } else messages.push(error)
  }
  return { blockedFlows, messages }
}

function sum(values) {
  return values.reduce((total, value) => total + value, 0)
}

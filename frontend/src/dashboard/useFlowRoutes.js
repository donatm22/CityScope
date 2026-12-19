import { useEffect, useMemo, useState } from 'react'
import { apiGet } from '../shared/api.js'

/** The lines on the map for the traffic that the user added. */
export function useFlowRoutes(flows, roads) {
  const [found, setFound] = useState(new Map())
  const paths = [...new Set(flows.map((flow) => `/road-network/route?${new URLSearchParams({
    origin_id: flow.origin_edge_id,
    destination_id: flow.destination_edge_id,
  })}`))]
  const wanted = paths.join('\n')

  useEffect(() => {
    let active = true
    for (const path of wanted.split('\n').filter(Boolean)) {
      if (found.has(path)) continue
      apiGet(path).then(
        ({ segment_ids }) => active && setFound((old) => new Map(old).set(path, segment_ids)),
        // The validation already explains that there is no route.
        () => {},
      )
    }
    return () => { active = false }
  }, [wanted, found])

  return useMemo(() => wanted.split('\n')
    .map((path) => (found.get(path) ?? []).flatMap((id) => roads.get(id)?.coordinates ?? []))
    .filter((line) => line.length > 1), [wanted, found, roads])
}

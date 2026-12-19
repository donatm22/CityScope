const CHUNK_S = 60
const MAX_CHUNKS = 8
// A vehicle that jumps farther in one second was moved by SUMO (a teleport).
const MAX_STEP_DEGREES = 0.0006

/**
 * The vehicles of one run. Long runs have many megabytes of positions, so they
 * are loaded in parts. `load(from_s, to_s)` returns the frames of the API.
 */
export function createPlayback(duration, load) {
  const chunks = new Map()

  function chunkAt(time) {
    const index = Math.floor(time / CHUNK_S)
    let chunk = chunks.get(index)
    if (!chunk) {
      chunk = { frames: null, error: null }
      const from = index * CHUNK_S
      // One more second, so that the last frame can move towards the next one.
      load(from, Math.min(from + CHUNK_S + 1, duration)).then(
        (frames) => { chunk.frames = frames.map(toFrame) },
        (error) => { chunk.error = error },
      )
    }
    // The map keeps the order of insertion, so the oldest chunk is first.
    chunks.delete(index)
    chunks.set(index, chunk)
    if (chunks.size > MAX_CHUNKS) chunks.delete(chunks.keys().next().value)
    return chunk
  }

  return {
    /** Return the vehicles at a time, or null while they are loading. */
    vehiclesAt(time) {
      const chunk = chunkAt(time)
      const next = (Math.floor(time / CHUNK_S) + 1) * CHUNK_S
      if (next < duration) chunkAt(next)
      if (chunk.error) {
        chunks.delete(Math.floor(time / CHUNK_S))
        throw chunk.error
      }
      return chunk.frames && between(chunk.frames, time)
    },
  }
}

function toFrame({ time_s, vehicles }) {
  return {
    time: time_s,
    vehicles: new Map(vehicles.map((vehicle) => [
      vehicle.vehicle_id, [vehicle.longitude, vehicle.latitude, vehicle.speed_mps],
    ])),
  }
}

/** Return `[longitude, latitude, speed in m/s]` for each vehicle. */
export function between(frames, time) {
  const index = frames.findLastIndex((frame) => frame.time <= time)
  if (index < 0) return []
  const now = frames[index]
  const next = frames[index + 1]
  if (!next) return [...now.vehicles.values()]

  const part = (time - now.time) / (next.time - now.time)
  return [...now.vehicles].map(([id, position]) => {
    const target = next.vehicles.get(id)
    if (!target || isJump(position, target)) return position
    return position.map((value, axis) => value + (target[axis] - value) * part)
  })
}

function isJump(from, to) {
  return Math.hypot(to[0] - from[0], to[1] - from[1]) > MAX_STEP_DEGREES
}

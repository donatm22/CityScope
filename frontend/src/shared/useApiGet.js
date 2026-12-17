import { useEffect, useState } from 'react'
import { apiGet } from './api.js'

/** Load a path when it changes. Nothing is loaded while the path is null. */
export function useApiGet(path) {
  const [answer, setAnswer] = useState({ path: null })

  useEffect(() => {
    if (path === null) return undefined
    let current = true
    const save = (result) => current && setAnswer({ path, ...result })
    apiGet(path).then(
      (data) => save({ data }),
      (error) => save({ error }),
    )
    return () => {
      // A slower answer for an old path must not replace the new one.
      current = false
    }
  }, [path])

  // The last answer can belong to the previous path.
  if (answer.path !== path) return { loading: path !== null }
  return { loading: false, data: answer.data, error: answer.error }
}

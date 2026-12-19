/**
 * Save the newest value a moment after the last change, one request at a time.
 *
 * `onChange` gets `{ state: 'saving' | 'saved' | 'error', result, error }`.
 */
export function createAutosave(save, onChange, delay = 400) {
  let waiting = null
  let timer
  let last = Promise.resolve(null)

  async function saveNow(item) {
    try {
      const result = await save(item)
      if (!waiting) onChange({ state: 'saved', result })
      return result
    } catch (error) {
      // The next flush tries again, unless there is already a newer value.
      waiting ??= item
      onChange({ state: 'error', error })
      throw error
    }
  }

  function flush() {
    clearTimeout(timer)
    if (waiting) {
      const item = waiting
      waiting = null
      last = last.catch(() => {}).then(() => saveNow(item))
      last.catch(() => {})
    }
    return last
  }

  return {
    schedule(item) {
      waiting = item
      onChange({ state: 'saving' })
      clearTimeout(timer)
      timer = setTimeout(flush, delay)
    },
    /** Save what is waiting and return the result of the last save. */
    flush,
  }
}

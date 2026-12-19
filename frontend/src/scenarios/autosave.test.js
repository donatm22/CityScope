import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAutosave } from './autosave.js'

test('only the newest value is saved', async () => {
  const saved = []
  const states = []
  const autosave = createAutosave(async (item) => {
    saved.push(item)
    return item * 2
  }, ({ state }) => states.push(state))

  autosave.schedule(1)
  autosave.schedule(2)

  assert.equal(await autosave.flush(), 4)
  assert.deepEqual(saved, [2])
  assert.deepEqual(states, ['saving', 'saving', 'saved'])
})

test('it saves by itself after the delay', async () => {
  const result = new Promise((resolve) => {
    const autosave = createAutosave(async (item) => item, (change) => {
      if (change.state === 'saved') resolve(change.result)
    }, 1)
    autosave.schedule('value')
  })

  assert.equal(await result, 'value')
})

test('saves never overlap', async () => {
  const order = []
  const autosave = createAutosave(async (item) => {
    order.push(`start ${item}`)
    await new Promise((resolve) => setTimeout(resolve, 5))
    order.push(`end ${item}`)
  }, () => {})

  autosave.schedule(1)
  autosave.flush()
  autosave.schedule(2)
  await autosave.flush()

  assert.deepEqual(order, ['start 1', 'end 1', 'start 2', 'end 2'])
})

test('a failed value is saved again by the next flush', async () => {
  let online = false
  const states = []
  const autosave = createAutosave(async (item) => {
    if (!online) throw new Error('offline')
    return item
  }, ({ state }) => states.push(state))

  autosave.schedule('value')
  await assert.rejects(autosave.flush(), /offline/)
  online = true

  assert.equal(await autosave.flush(), 'value')
  assert.deepEqual(states, ['saving', 'error', 'saved'])
})

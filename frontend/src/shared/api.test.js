import assert from 'node:assert/strict'
import { afterEach, mock, test } from 'node:test'
import { ApiError, apiDownload, apiGet, apiPost } from './api.js'
import { saveAccessToken } from './session.js'

function answerWith(body, init) {
  return mock.method(globalThis, 'fetch', async () => new Response(body, init))
}

afterEach(() => mock.restoreAll())

test('apiGet calls /api and returns the JSON answer', async () => {
  const fetch = answerWith('{"run_id":"run-1"}')

  assert.deepEqual(await apiGet('/analysis/runs/run-1'), { run_id: 'run-1' })
  assert.deepEqual(fetch.mock.calls[0].arguments, [
    '/api/analysis/runs/run-1',
    { method: 'GET' },
  ])
})

test('apiPost sends the body as JSON', async () => {
  const fetch = answerWith('{"id":1}', { status: 201 })

  assert.deepEqual(await apiPost('/analysis/comparisons', { baseline_id: 'a' }), {
    id: 1,
  })
  const [, options] = fetch.mock.calls[0].arguments
  assert.equal(options.method, 'POST')
  assert.equal(options.headers['Content-Type'], 'application/json')
  assert.equal(options.body, '{"baseline_id":"a"}')
})

test('requests send the access token after the login', async (t) => {
  const original = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage')
  const entries = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', {
    configurable: true,
    value: {
      setItem: (key, value) => entries.set(key, value),
      getItem: (key) => entries.get(key) ?? null,
    },
  })
  t.after(() => {
    if (original) Object.defineProperty(globalThis, 'sessionStorage', original)
    else delete globalThis.sessionStorage
  })

  const fetch = answerWith('[]')
  saveAccessToken('secret')

  await apiGet('/analysis/runs')

  const [, options] = fetch.mock.calls[0].arguments
  assert.deepEqual(options.headers, { Authorization: 'Bearer secret' })
})

test('an empty 204 answer is null', async () => {
  answerWith(null, { status: 204 })

  assert.equal(await apiPost('/runs/run-1/cancel'), null)
})

test('apiDownload returns the file', async () => {
  answerWith('kpi,baseline')

  assert.equal(await (await apiDownload('/export')).text(), 'kpi,baseline')
})

const errors = [
  ['a message', '{"detail":"Unknown run: x"}', 404, 'Unknown run: x'],
  ['invalid fields', '{"detail":[{"msg":"A"},{"msg":"B"}]}', 422, 'A, B'],
  ['no JSON', 'Bad gateway', 502, 'Gabim ne server (502)'],
]
for (const [name, body, status, message] of errors) {
  test(`an error answer with ${name} becomes an ApiError`, async () => {
    answerWith(body, { status })

    await assert.rejects(apiGet('/x'), (error) => {
      assert.ok(error instanceof ApiError)
      assert.equal(error.status, status)
      assert.equal(error.message, message)
      return true
    })
  })
}

test('no connection becomes an ApiError with status 0', async () => {
  mock.method(globalThis, 'fetch', async () => {
    throw new TypeError('Failed to fetch')
  })

  await assert.rejects(apiGet('/x'), { name: 'ApiError', status: 0 })
})

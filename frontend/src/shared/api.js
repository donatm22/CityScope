import { accessToken } from './session.js'

/** An error answer from the backend. `status` is 0 if there was no answer. */
export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function apiGet(path) {
  return request('GET', path)
}

export function apiPost(path, body) {
  return request('POST', path, body)
}

export function apiPut(path, body) {
  return request('PUT', path, body)
}

export function apiDelete(path) {
  return request('DELETE', path)
}

/** Get a file as a Blob, or throw an ApiError. */
export async function apiDownload(path) {
  const response = await send('GET', path)
  return response.blob()
}

/** Call `/api` + path and return the JSON answer, or throw an ApiError. */
async function request(method, path, body) {
  const response = await send(method, path, body)
  return response.status === 204 ? null : response.json()
}

async function send(method, path, body) {
  const options = { method }
  const token = accessToken()
  if (token) options.headers = { Authorization: `Bearer ${token}` }
  if (body !== undefined) {
    options.headers = { ...options.headers, 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new ApiError(0, 'Serveri nuk u gjet')
  }
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response))
  }
  return response
}

async function errorMessage(response) {
  try {
    const { detail } = await response.json()
    if (typeof detail === 'string') return detail
    // FastAPI sends a list when the request has invalid fields.
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(', ')
  } catch {
    // The answer is not JSON, for example when the backend is not running.
  }
  return `Gabim ne server (${response.status})`
}

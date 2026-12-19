const KEY = 'cityscope.token'

/** The access token of the user. It is forgotten when the tab is closed. */
export function accessToken() {
  return globalThis.sessionStorage?.getItem(KEY) ?? null
}

export function saveAccessToken(token) {
  sessionStorage.setItem(KEY, token)
}

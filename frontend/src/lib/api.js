// Small fetch wrapper. Every request carries the current sign-in token, and
// API errors come back as ApiError with the server's message.

let tokenProvider = null

export function setTokenProvider(fn) {
  tokenProvider = fn
}

export async function currentToken() {
  return tokenProvider ? tokenProvider() : null
}

export class ApiError extends Error {
  constructor(message, code, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request(method, path, body) {
  const headers = { Accept: 'application/json' }
  const token = await currentToken()
  if (token) headers.Authorization = token
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let res
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError("Can't reach the server. Is the backend running?", 'network', 0)
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new ApiError(data.error || data.detail || `Request failed (${res.status})`, data.code, res.status)
  }
  return data
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body = {}) => request('POST', path, body),
  patch: (path, body) => request('PATCH', path, body),
  del: (path) => request('DELETE', path),
}

export function socketUrl(path, token) {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${window.location.host}${path}?token=${encodeURIComponent(token || '')}`
}

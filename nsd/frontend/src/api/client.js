// Small fetch wrapper: adds the JWT, refreshes it once when it expires, and normalises errors.
const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
const store = sessionStorage // tokens disappear when the browser is closed

export const tokens = {
  get access() { return store.getItem('nsd_access') },
  get refresh() { return store.getItem('nsd_refresh') },
  set(access, refresh) {
    if (access) store.setItem('nsd_access', access)
    if (refresh) store.setItem('nsd_refresh', refresh)
  },
  clear() { store.removeItem('nsd_access'); store.removeItem('nsd_refresh') },
}

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || `Request failed (${status})`)
    this.status = status
    this.data = data || {}
    this.errors = data?.errors || {}
  }
}

let onAuthLost = () => {}
export const setAuthLostHandler = (fn) => { onAuthLost = fn }

let refreshing = null
async function refreshAccess() {
  if (!tokens.refresh) return false
  refreshing ??= fetch(`${BASE}/auth/refresh/`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: tokens.refresh }),
  }).then(async (r) => {
    if (!r.ok) return false
    const d = await r.json()
    tokens.set(d.access, d.refresh)
    return true
  }).catch(() => false).finally(() => { setTimeout(() => { refreshing = null }, 0) })
  return refreshing
}

function qs(params) {
  if (!params) return ''
  const p = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') p.append(k, v) })
  const s = p.toString()
  return s ? `?${s}` : ''
}

export async function api(path, { method = 'GET', body, params, raw = false, retry = true, form } = {}) {
  const headers = {}
  if (tokens.access) headers.Authorization = `Bearer ${tokens.access}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  let res
  try {
    res = await fetch(`${BASE}${path}${qs(params)}`, { method, headers, body: form || (body !== undefined ? JSON.stringify(body) : undefined) })
  } catch {
    throw new ApiError(0, { detail: 'Cannot reach the server. Check that the backend is running.' })
  }
  if (res.status === 401 && retry && tokens.refresh && !path.startsWith('/auth/login')) {
    if (await refreshAccess()) return api(path, { method, body, params, raw, retry: false, form })
    tokens.clear(); onAuthLost()
  }
  if (raw && res.ok) return res
  if (res.status === 204) return null
  const ct = res.headers.get('content-type') || ''
  const data = ct.includes('json') ? await res.json() : { detail: await res.text() }
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

export async function download(path, params) {
  const res = await api(path, { params, raw: true })
  const blob = await res.blob()
  const cd = res.headers.get('content-disposition') || ''
  const name = (cd.match(/filename="?([^"]+)"?/) || [])[1] || 'report'
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
  return name
}

// Flatten DRF error objects into {"school.name": "message"} for forms
export function fieldErrors(err) {
  const out = {}
  const walk = (obj, prefix) => {
    if (Array.isArray(obj)) {
      if (obj.every((x) => typeof x === 'string')) out[prefix] = obj.join(' ')
      else obj.forEach((v, i) => walk(v, `${prefix}.${i}`))
    } else if (obj && typeof obj === 'object') {
      Object.entries(obj).forEach(([k, v]) => walk(v, prefix ? `${prefix}.${k}` : k))
    } else if (obj != null) out[prefix] = String(obj)
  }
  walk(err?.errors && Object.keys(err.errors).length ? err.errors : {}, '')
  return out
}

export function errorText(err) {
  const fe = fieldErrors(err)
  const extra = Object.entries(fe).slice(0, 3).map(([k, v]) => `${k.split('.').pop().replace(/_/g, ' ')}: ${v}`)
  const base = err?.message || 'Something went wrong.'
  return extra.length && base === 'Validation failed.' ? extra.join(' · ') : base
}

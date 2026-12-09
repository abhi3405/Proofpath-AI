const BASE = (import.meta as any).env?.VITE_API_URL || '/api'
const get = (k: string) => localStorage.getItem(k)
export const auth = {
  set(a: string, r: string) { localStorage.setItem('pp_a', a); localStorage.setItem('pp_r', r) },
  clear() { localStorage.removeItem('pp_a'); localStorage.removeItem('pp_r') },
  has: () => !!get('pp_a'),
}
let refreshing: Promise<boolean> | null = null
async function tryRefresh(): Promise<boolean> {
  const r = get('pp_r'); if (!r) return false
  refreshing ||= fetch(BASE + '/auth/refresh', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: r }) })
    .then(async res => { if (!res.ok) return false; const d = await res.json(); auth.set(d.access_token, d.refresh_token); return true }).catch(() => false).finally(() => { refreshing = null })
  return refreshing
}
export class ApiError extends Error { status: number; constructor(m: string, s: number) { super(m); this.status = s } }
async function raw(path: string, opts: RequestInit = {}, retry = true): Promise<Response> {
  const headers: any = { ...(opts.headers || {}) }
  if (!(opts.body instanceof FormData) && opts.body) headers['Content-Type'] = 'application/json'
  const a = get('pp_a'); if (a) headers.Authorization = 'Bearer ' + a
  const res = await fetch(BASE + path, { ...opts, headers })
  if (res.status === 401 && retry && get('pp_r') && await tryRefresh()) return raw(path, opts, false)
  if (res.status === 401 && a) { auth.clear(); if (!location.pathname.startsWith('/login')) location.href = '/login' }
  if (!res.ok) {
    let msg = 'Something went wrong'
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => d.msg).join('; ') : msg } catch {}
    throw new ApiError(msg, res.status)
  }
  return res
}
export async function api<T = any>(path: string, opts: RequestInit = {}): Promise<T> { return (await raw(path, opts)).json() }
export const post = <T = any>(p: string, body?: any) => api<T>(p, { method: 'POST', body: JSON.stringify(body ?? {}) })
export const put = <T = any>(p: string, body: any) => api<T>(p, { method: 'PUT', body: JSON.stringify(body) })
export const patch = <T = any>(p: string, body: any) => api<T>(p, { method: 'PATCH', body: JSON.stringify(body) })
export const del = <T = any>(p: string, body?: any) => api<T>(p, { method: 'DELETE', body: body ? JSON.stringify(body) : undefined })
export const upload = <T = any>(p: string, fd: FormData) => api<T>(p, { method: 'POST', body: fd })
export async function blob(path: string, opts: RequestInit = {}) { return (await raw(path, opts)).blob() }
export async function download(path: string, filename: string, opts: RequestInit = {}) {
  const b = await blob(path, opts); const url = URL.createObjectURL(b)
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(url), 2000)
}

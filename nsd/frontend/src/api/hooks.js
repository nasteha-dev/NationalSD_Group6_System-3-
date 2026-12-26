import { useCallback, useEffect, useState } from 'react'
import { api } from './client'

/** Load data from an endpoint; reloads when `deps` change. */
export function useApi(path, params, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(!!path)
  const [error, setError] = useState(null)
  const key = JSON.stringify(params || {})
  const load = useCallback(async () => {
    if (!path) return
    setLoading(true); setError(null)
    try { setData(await api(path, { params })) } catch (e) { setError(e) } finally { setLoading(false) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, key, ...deps])
  useEffect(() => { load() }, [load])
  return { data, loading, error, reload: load, setData }
}

const cache = {}
/** Cached lookup lists (regions, districts, choice lists). */
export function useLookups() {
  const [state, setState] = useState(cache.v || null)
  useEffect(() => {
    if (cache.v) return
    Promise.all([api('/regions/'), api('/districts/'), api('/schools/choices/')]).then(([regions, districts, choices]) => {
      cache.v = { regions, districts, choices }
      setState(cache.v)
    }).catch(() => {})
  }, [])
  return state || { regions: [], districts: [], choices: {} }
}
export const clearLookupCache = () => { delete cache.v }

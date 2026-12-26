import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { api, setAuthLostHandler, tokens } from '../api/client'

const AuthCtx = createContext(null)
const IDLE_MS = 30 * 60 * 1000 // automatic sign-out after 30 minutes without activity

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)
  const [sessionMsg, setSessionMsg] = useState('')
  const idleTimer = useRef(null)

  const clear = useCallback((msg = '') => { tokens.clear(); setUser(null); setSessionMsg(msg) }, [])

  useEffect(() => {
    setAuthLostHandler(() => clear('Your session has expired. Please sign in again.'))
    if (!tokens.access) { setReady(true); return }
    api('/auth/me/').then(setUser).catch(() => tokens.clear()).finally(() => setReady(true))
  }, [clear])

  const logout = useCallback(async (msg = '') => {
    try { await api('/auth/logout/', { method: 'POST', body: { refresh: tokens.refresh } }) } catch { /* ignore */ }
    clear(msg)
  }, [clear])

  useEffect(() => {
    if (!user) return
    const reset = () => {
      clearTimeout(idleTimer.current)
      idleTimer.current = setTimeout(() => logout('You were signed out after 30 minutes of inactivity.'), IDLE_MS)
    }
    const evts = ['mousemove', 'keydown', 'click', 'scroll']
    evts.forEach((e) => window.addEventListener(e, reset, { passive: true }))
    reset()
    return () => { clearTimeout(idleTimer.current); evts.forEach((e) => window.removeEventListener(e, reset)) }
  }, [user, logout])

  const login = async (username, password) => {
    const d = await api('/auth/login/', { method: 'POST', body: { username, password }, retry: false })
    tokens.set(d.access, d.refresh)
    setSessionMsg('')
    setUser(d.user)
    return d.user
  }

  const can = (perm) => !!user?.permissions?.includes(perm)
  const refreshMe = async () => setUser(await api('/auth/me/'))

  return <AuthCtx.Provider value={{ user, ready, login, logout, can, refreshMe, sessionMsg }}>{children}</AuthCtx.Provider>
}
export const useAuth = () => useContext(AuthCtx)

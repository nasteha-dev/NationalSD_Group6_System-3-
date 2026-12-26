import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Bell, Moon, Sun, BookOpen, Building2, ClipboardCheck,
  Flag, GraduationCap, LayoutGrid, LogOut, Menu,
  MessageSquareText, Search, Settings, Users, Wrench, X
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { api } from '../api/client'
import { ConfirmDialog, fmtDate } from './ui'

const SEEN_KEY = 'nsd_notif_seen'
const THEME_KEY = 'nsd_theme'

function useClickOutside(ref, close) {
  useEffect(() => {
    const h = (e) => ref.current && !ref.current.contains(e.target) && close()
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [ref, close])
}

function Notifications() {
  const { t } = useLang()
  const nav = useNavigate()
  const loc = useLocation()
  const [items, setItems] = useState([])
  const [open, setOpen] = useState(false)
  const [seen, setSeen] = useState(() => Number(localStorage.getItem(SEEN_KEY) || 0))
  const ref = useRef(null)

  useClickOutside(ref, () => setOpen(false))

  useEffect(() => {
    api('/requests/notifications/').then(setItems).catch(() => {})
  }, [loc.pathname])

  const unread = items.filter((i) => new Date(i.time).getTime() > seen).length

  const toggle = () => {
    setOpen(!open)
    if (!open) {
      const now = Date.now()
      localStorage.setItem(SEEN_KEY, String(now))
      setTimeout(() => setSeen(now), 1500)
    }
  }

  return (
    <div className="relative" ref={ref}>
      <button onClick={toggle} className="relative rounded-full p-2 text-slate-800 hover:bg-brand-50 dark:text-slate-100 dark:hover:bg-slate-700" aria-label={t('notifications')}>
        <Bell className="h-7 w-7" strokeWidth={1.6} />
        {unread > 0 && <span className="absolute right-1 top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-500 px-1 text-[11px] font-bold text-white">{unread}</span>}
      </button>

      {open && (
        <div className="card absolute right-0 z-50 mt-2 w-[22rem] overflow-hidden p-0 shadow-xl">
          <p className="border-b border-line px-4 py-3 text-sm font-semibold text-ink">{t('notifications')}</p>
          <ul className="max-h-96 overflow-y-auto">
            {!items.length && <li className="px-4 py-6 text-center text-sm text-slate-500">{t('noNotifications')}</li>}
            {items.map((i, k) => (
              <li key={k}>
                <button onClick={() => { setOpen(false); nav(`/approvals/${i.request_id}`) }} className="flex w-full gap-3 px-4 py-3 text-left hover:bg-brand-50 dark:hover:bg-slate-700">
                  <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${i.kind === 'action' ? 'bg-pending' : i.status === 'REJECTED' ? 'bg-red-500' : i.status === 'RETURNED' ? 'bg-amber-500' : 'bg-brand-600'}`} />
                  <span className="text-sm">
                    <span className="block text-slate-800 dark:text-slate-100">{i.text}</span>
                    <span className="text-xs text-slate-400">{fmtDate(i.time)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function UserMenu({ onLogout }) {
  const { user } = useAuth()
  const { t, lang, setLang } = useLang()
  const nav = useNavigate()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useClickOutside(ref, () => setOpen(false))
  const initial = (user.first_name || user.username || '?').charAt(0).toUpperCase()

  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen(!open)} className="flex h-[50px] w-[50px] items-center justify-center rounded-full bg-brand-600 font-display text-xl font-semibold text-white hover:bg-brand-700" aria-label="Account menu">
        {initial}
      </button>

      {open && (
        <div className="card absolute right-0 z-50 mt-2 w-64 p-2 shadow-xl">
          <div className="px-3 py-2">
            <p className="font-semibold text-ink">{user.first_name} {user.last_name}</p>
            <p className="text-xs text-slate-500">{user.role_name}{user.region_name ? ` · ${user.region_name}` : ' · National'}</p>
          </div>

          <div className="my-1 flex gap-1 px-3 py-1">
            {['en', 'so'].map((l) => (
              <button key={l} onClick={() => setLang(l)} className={`flex-1 rounded-md py-1 text-xs font-semibold ${lang === l ? 'bg-navy-800 text-white' : 'bg-brand-50 text-brand-700 dark:bg-slate-700 dark:text-slate-100'}`}>
                {l === 'en' ? 'English' : 'Soomaali'}
              </button>
            ))}
          </div>

          <button onClick={() => { setOpen(false); nav('/settings') }} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm hover:bg-brand-50 dark:hover:bg-slate-700">
            <Settings className="h-4 w-4" />{t('settings')}
          </button>

          <button onClick={() => { setOpen(false); onLogout() }} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-red-600 hover:bg-red-50 dark:hover:bg-slate-700">
            <LogOut className="h-4 w-4" />{t('logout')}
          </button>
        </div>
      )}
    </div>
  )
}

export default function Layout() {
  const { can, logout } = useAuth()
  const { t } = useLang()

  const [darkMode, setDarkMode] = useState(
    () => localStorage.getItem(THEME_KEY) === 'dark'
  )

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode)
    localStorage.setItem(THEME_KEY, darkMode ? 'dark' : 'light')
  }, [darkMode])

  const [mobileOpen, setMobileOpen] = useState(false)
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('nsd_sidebar') === 'min')
  const [badge, setBadge] = useState(0)
  const [q, setQ] = useState('')
  const [confirmOut, setConfirmOut] = useState(false)
  const loc = useLocation()
  const nav = useNavigate()

  useEffect(() => { setMobileOpen(false) }, [loc.pathname])

  useEffect(() => {
    api('/requests/counts/').then((c) => setBadge((c.my_queue || 0) + (c.my_open_drafts || 0))).catch(() => {})
  }, [loc.pathname])

  const items = [
    { to: '/', label: t('dashboard'), icon: LayoutGrid, perm: 'dashboard.view', end: true },
    { to: '/schools', label: t('schools'), icon: BookOpen, perm: 'school.view' },
    { to: '/facilities', label: t('facilitiesPage'), icon: Wrench, perm: 'school.view' },
    { to: '/buildings', label: t('buildingsPage'), icon: Building2, perm: 'school.view' },
    { to: '/enrollment', label: t('enrollmentPage'), icon: GraduationCap, perm: 'school.view' },
    { to: '/approvals', label: t('approvals'), icon: ClipboardCheck, perm: 'school.view', badge },
    { to: '/reports', label: t('reports'), icon: Flag, perm: 'report.view' },
    { to: '/chatbot', label: t('chatbot'), icon: MessageSquareText, perm: 'chatbot.use' },
    { to: '/users', label: t('users'), icon: Users, perm: 'user.manage' },
    { to: '/settings', label: t('settings'), icon: Settings },
  ].filter((i) => !i.perm || can(i.perm))

  const mini = collapsed && !mobileOpen

  const sidebar = (
    <aside className={`flex h-full flex-col rounded-[28px] bg-navy-800 text-white transition-all ${mini ? 'w-[88px]' : 'w-[276px]'}`}>
      <div className={`flex items-center gap-3 pt-8 pb-10 ${mini ? 'justify-center px-2' : 'px-10'}`}>
        <img src="/seal.png" alt="Ministry seal" className="h-[58px] w-[58px] shrink-0 rounded-full bg-white object-cover p-0.5 shadow" />
        {!mini && <span className="font-display text-[38px] font-bold tracking-tight">NSD</span>}
      </div>

      <nav className="flex-1 space-y-1.5 overflow-y-auto px-4">
        {items.map(({ to, label, icon: Icon, end, badge: b }) => (
          <NavLink key={to} to={to} end={end} title={mini ? label : undefined}
            className={({ isActive }) => `flex items-center gap-4 rounded-xl py-3 text-[17px] transition ${mini ? 'justify-center px-0' : 'px-5'} ${isActive ? 'bg-brand-600 font-medium shadow-[0_6px_16px_-6px_rgba(63,117,224,.8)]' : 'text-white/95 hover:bg-white/10'}`}>
            <Icon className="h-[22px] w-[22px] shrink-0" strokeWidth={1.7} />
            {!mini && <span className="flex-1">{label}</span>}
            {!mini && b > 0 && <span className="rounded-full bg-pending px-2 py-0.5 text-[11px] font-bold">{b}</span>}
          </NavLink>
        ))}
      </nav>

      <button onClick={() => setConfirmOut(true)} className={`mb-8 mt-4 flex items-center gap-4 rounded-xl py-3 text-[22px] font-semibold hover:bg-white/10 ${mini ? 'mx-4 justify-center' : 'mx-4 px-5'}`}>
        <LogOut className="h-6 w-6" strokeWidth={1.8} />
        {!mini && t('logout').replace('Sign out', 'Logout')}
      </button>
    </aside>
  )

  const toggleMenu = () => {
    if (window.innerWidth < 1024) setMobileOpen(true)
    else {
      const v = !collapsed
      setCollapsed(v)
      localStorage.setItem('nsd_sidebar', v ? 'min' : 'full')
    }
  }

  const search = (e) => {
    e.preventDefault()
    if (q.trim()) nav(`/schools?search=${encodeURIComponent(q.trim())}`)
    setQ('')
  }

  return (
    <div className="flex h-screen gap-6 overflow-hidden bg-page p-[18px] transition-colors duration-300 dark:bg-[#0b1220]">
      <div className="hidden lg:block">{sidebar}</div>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex bg-navy-900/40 p-3 lg:hidden" onClick={() => setMobileOpen(false)}>
          <div className="relative" onClick={(e) => e.stopPropagation()}>
            {sidebar}
            <button className="absolute right-3 top-3 rounded p-1 text-white" onClick={() => setMobileOpen(false)} aria-label="Close menu">
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="card flex h-[82px] shrink-0 items-center gap-4 rounded-xl px-5 shadow-[0_10px_30px_-14px_rgba(22,46,113,.25)] transition-colors duration-300 lg:px-6">
          <button onClick={toggleMenu} className="rounded-lg p-1.5 text-slate-800 hover:bg-brand-50 dark:text-slate-100 dark:hover:bg-slate-700" aria-label="Toggle menu">
            <Menu className="h-7 w-7" strokeWidth={1.6} />
          </button>

          <form onSubmit={search} className="relative hidden max-w-[590px] flex-1 sm:block">
            <Search className="pointer-events-none absolute left-8 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('searchTop')} aria-label={t('searchTop')}
              className="h-[34px] w-full rounded-full bg-brand-50 pl-14 pr-4 text-[12.5px] outline-none placeholder:text-slate-500 focus:ring-2 focus:ring-brand-600/25 dark:bg-slate-700 dark:text-white dark:placeholder:text-slate-300" />
          </form>

          <div className="ml-auto flex items-center gap-4 pr-2 lg:pr-10">
            <button
              onClick={() => setDarkMode((current) => !current)}
              className="rounded-full p-2 text-slate-800 transition hover:bg-brand-50 dark:text-slate-100 dark:hover:bg-slate-700"
              aria-label={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
              title={darkMode ? 'Light Mode' : 'Dark Mode'}
            >
              {darkMode
                ? <Sun className="h-6 w-6 text-amber-400" />
                : <Moon className="h-6 w-6" />
              }
            </button>

            <Notifications />
            <UserMenu onLogout={() => setConfirmOut(true)} />
          </div>
        </header>

        <main className="mt-2 flex-1 overflow-y-auto px-1 pb-6 pt-8 lg:px-5">
          <div className="mx-auto max-w-[1400px]">
            <Outlet />
          </div>
        </main>
      </div>

      <ConfirmDialog open={confirmOut} title={t('logout')} message="Do you want to sign out of NSD?" confirmLabel={t('logout')}
        onConfirm={() => logout()} onClose={() => setConfirmOut(false)} />
    </div>
  )
}
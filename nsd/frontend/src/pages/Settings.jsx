import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Bell, Lock, SlidersHorizontal, UserPlus } from 'lucide-react'
import { api, errorText, fieldErrors } from '../api/client'
import { useApi } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Empty, Field, Input, Spinner, fmtDate } from '../components/ui'

const big = 'input h-[49px] text-[15px]'
const lab = 'mb-3 block text-[18px] font-semibold text-ink'

function ProfileTab() {
  const { user, refreshMe } = useAuth()
  const toast = useToast()
  const [v, setV] = useState({ full: `${user.first_name} ${user.last_name}`.trim(), email: user.email, phone: user.phone })
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const save = async () => {
    const [first, ...rest] = v.full.trim().split(/\s+/)
    setBusy(true); setErrs({})
    try { await api('/auth/me/', { method: 'PATCH', body: { first_name: first || '', last_name: rest.join(' '), email: v.email, phone: v.phone } }); await refreshMe(); toast.success('Profile saved.') }
    catch (e) { setErrs(fieldErrors(e)); toast.error(errorText(e)) } finally { setBusy(false) }
  }
  return (<>
    <h2 className="font-display text-[34px] font-bold text-ink">Profile settings</h2>
    <div className="mt-6 grid gap-x-9 gap-y-6 md:grid-cols-2">
      <label><span className={lab}>Full Name</span><input className={big} value={v.full} onChange={(e) => setV({ ...v, full: e.target.value })} /></label>
      <label><span className={lab}>Email</span><input className={`${big} ${errs.email ? 'input-error' : ''}`} type="email" value={v.email} onChange={(e) => setV({ ...v, email: e.target.value })} />{errs.email && <span className="text-xs text-red-600">{errs.email}</span>}</label>
      <label><span className={lab}>Phone</span><input className={big} value={v.phone} onChange={(e) => setV({ ...v, phone: e.target.value })} /></label>
      <label><span className={lab}>Role</span><input className={big} value={`${user.role_name}${user.region_name ? ` · ${user.region_name}` : ''}`} disabled /></label>
    </div>
    <Button className="mt-9 h-[49px] w-[202px]" loading={busy} onClick={save}>Save changes</Button>
  </>)
}

function AccountTab() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const [pw, setPw] = useState({ current_password: '', new_password: '', confirm: '' })
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const change = async () => {
    if (pw.new_password !== pw.confirm) { setErrs({ confirm: 'Passwords do not match.' }); return }
    setBusy(true); setErrs({})
    try { await api('/auth/change-password/', { method: 'POST', body: { current_password: pw.current_password, new_password: pw.new_password } }); toast.success('Password changed. Please sign in again.'); logout('Password changed — sign in with your new password.') }
    catch (e) { setErrs(fieldErrors(e)); toast.error(errorText(e)) } finally { setBusy(false) }
  }
  return (<>
    <h2 className="font-display text-[34px] font-bold text-ink">Account</h2>
    {user.must_change_password && <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">Your administrator set a temporary password. Please change it now.</p>}
    <dl className="mt-6 grid gap-4 text-sm sm:grid-cols-3">
      <div><dt className="text-slate-500">Username</dt><dd className="font-semibold">@{user.username}</dd></div>
      <div><dt className="text-slate-500">Data scope</dt><dd className="font-semibold">{user.region_name || 'National'}</dd></div>
      <div><dt className="text-slate-500">Last sign-in</dt><dd className="font-semibold">{fmtDate(user.last_login)}</dd></div>
    </dl>
    <h3 className="mt-8 text-[18px] font-semibold text-ink">Change password</h3>
    <div className="mt-4 grid gap-5 md:grid-cols-3">
      <Field label="Current password" error={errs.current_password}><Input type="password" autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></Field>
      <Field label="New password" error={errs.new_password} hint="8+ characters, not common"><Input type="password" autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></Field>
      <Field label="Confirm new password" error={errs.confirm}><Input type="password" autoComplete="new-password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} /></Field>
    </div>
    <Button className="mt-6" loading={busy} disabled={!pw.current_password || !pw.new_password} onClick={change}>Change password</Button>
    <h3 className="mt-8 text-[18px] font-semibold text-ink">My permissions</h3>
    <div className="mt-3 flex flex-wrap gap-2">{user.permissions.map((p) => <Badge key={p} value="INFO">{p}</Badge>)}</div>
  </>)
}

function NotificationsTab() {
  const nav = useNavigate()
  const { t } = useLang()
  const { data, loading } = useApi('/requests/notifications/')
  return (<>
    <div className="flex items-center justify-between"><h2 className="font-display text-[34px] font-bold text-ink">{t('notifications')}</h2>
      <Button variant="soft" size="sm" onClick={() => localStorage.setItem('nsd_notif_seen', String(Date.now()))}>Mark all as read</Button></div>
    <p className="mt-2 text-sm text-slate-500">Requests waiting for you and decisions on your own submissions. The bell in the top bar shows new items.</p>
    {loading ? <Spinner /> : !data?.length ? <Empty title={t('noNotifications')} /> : (
      <ul className="mt-5 divide-y divide-line">
        {data.map((i, k) => <li key={k}><button onClick={() => nav(`/approvals/${i.request_id}`)} className="flex w-full items-start gap-3 py-3 text-left hover:bg-brand-50/50">
          <Badge value={i.kind === 'action' ? 'PENDING' : i.status}>{i.kind === 'action' ? 'Action needed' : i.status}</Badge>
          <span className="text-sm"><span className="block">{i.text}</span><span className="text-xs text-slate-400">{fmtDate(i.time)}</span></span></button></li>)}
      </ul>
    )}
  </>)
}

function PreferencesTab() {
  const { lang, setLang } = useLang()
  const { can } = useAuth()
  const nav = useNavigate()
  const [compact, setCompact] = useState(localStorage.getItem('nsd_sidebar') === 'min')
  return (<>
    <h2 className="font-display text-[34px] font-bold text-ink">System Preferences</h2>
    <div className="mt-6 space-y-6">
      <div><p className={lab}>Language / Luqadda</p>
        <div className="flex gap-2">{[['en', 'English'], ['so', 'Soomaali']].map(([k, l]) => <button key={k} onClick={() => setLang(k)} className={`rounded-lg px-5 py-2.5 text-sm font-semibold ${lang === k ? 'bg-brand-600 text-white' : 'bg-brand-50 text-brand-700'}`}>{l}</button>)}</div></div>
      <label className="flex items-center gap-3 text-[15px]"><input type="checkbox" className="h-5 w-5 accent-brand-600" checked={compact}
        onChange={(e) => { setCompact(e.target.checked); localStorage.setItem('nsd_sidebar', e.target.checked ? 'min' : 'full'); window.location.reload() }} />Compact sidebar (icons only)</label>
      <div className="rounded-xl bg-brand-50 p-4 text-sm text-slate-700">
        <p className="font-semibold text-ink">Session security</p>
        <p className="mt-1">You are signed out automatically after 30 minutes without activity. Accounts lock after 3 failed sign-in attempts.</p>
      </div>
      {can('user.manage') && <div className="flex flex-wrap gap-3"><Button variant="soft" onClick={() => nav('/users')}>Manage users</Button><Button variant="soft" onClick={() => nav('/users?tab=audit')}>Open audit log</Button></div>}
    </div>
  </>)
}

export default function Settings() {
  const { t } = useLang()
  const [sp, setSp] = useSearchParams()
  const tab = sp.get('tab') || 'profile'
  const items = [['profile', 'Profile', UserPlus], ['account', 'Account', Lock], ['notifications', 'Notifications', Bell], ['preferences', 'System Preferences', SlidersHorizontal]]
  return (
    <div>
      <h1 className="page-title mb-14">{t('settings')}</h1>
      <div className="grid items-start gap-8 lg:grid-cols-[410px_1fr]">
        <nav className="card rounded-[22px] p-5">
          {items.map(([k, l, Icon]) => (
            <button key={k} onClick={() => setSp(k === 'profile' ? {} : { tab: k })} className={`flex w-full items-center gap-6 rounded-xl px-2.5 py-2 text-left text-[26px] ${tab === k ? 'bg-brand-50 text-ink' : 'text-slate-900 hover:bg-slate-50'}`}>
              <Icon className={`h-8 w-8 ${tab === k ? 'text-ink' : 'text-slate-700'}`} strokeWidth={1.4} />{l}</button>
          ))}
        </nav>
        <section className="card rounded-[22px] px-8 py-6 lg:px-9">
          {tab === 'profile' && <ProfileTab />}
          {tab === 'account' && <AccountTab />}
          {tab === 'notifications' && <NotificationsTab />}
          {tab === 'preferences' && <PreferencesTab />}
        </section>
      </div>
    </div>
  )
}

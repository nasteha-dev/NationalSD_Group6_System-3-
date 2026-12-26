import { useState } from 'react'
import { Lock, Pencil, Search, Unlock, UserPlus, UserX } from 'lucide-react'
import { api, errorText, fieldErrors } from '../api/client'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, ConfirmDialog, Empty, ErrorBox, Field, Input, Modal, Pagination, Select, Spinner, fmtDate } from '../components/ui'

const EMPTY = { username: '', first_name: '', last_name: '', email: '', phone: '', role_code: '', region: '', password: '', is_active: true }

function UserModal({ open, user, roles, onClose, onSaved }) {
  const { regions } = useLookups()
  const toast = useToast()
  const [v, setV] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [last, setLast] = useState(null)
  if (open && last !== (user?.id ?? 'new')) { setLast(user?.id ?? 'new'); setV(user ? { ...EMPTY, ...user, region: user.region || '', password: '' } : EMPTY); setErrors({}) }
  const scoped = ['DATA_ENTRY', 'REGIONAL'].includes(v.role_code)
  const save = async () => {
    setBusy(true); setErrors({})
    const body = { ...v, region: scoped ? v.region || null : null }
    if (!body.password) delete body.password
    try {
      await api(user ? `/users/${user.id}/` : '/users/', { method: user ? 'PATCH' : 'POST', body })
      toast.success(user ? 'User updated.' : 'User created. They must change the password at first sign-in.'); onSaved(); onClose()
    } catch (e) { setErrors(fieldErrors(e)); toast.error(errorText(e)) } finally { setBusy(false) }
  }
  const s = (k) => (e) => setV({ ...v, [k]: e.target.value })
  return (
    <Modal open={open} onClose={onClose} title={user ? `Edit ${user.username}` : 'New user account'}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>Save</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Username" required error={errors.username}><Input value={v.username} disabled={!!user} onChange={s('username')} /></Field>
        <Field label="Role" required error={errors.role_code}><Select value={v.role_code} onChange={s('role_code')} placeholder="— Select role —" options={roles.map((r) => ({ value: r.code, label: r.name }))} /></Field>
        <Field label="First name" error={errors.first_name}><Input value={v.first_name} onChange={s('first_name')} /></Field>
        <Field label="Last name" error={errors.last_name}><Input value={v.last_name} onChange={s('last_name')} /></Field>
        <Field label="Email" error={errors.email}><Input type="email" value={v.email} onChange={s('email')} /></Field>
        <Field label="Phone" error={errors.phone}><Input value={v.phone} onChange={s('phone')} /></Field>
        {scoped && <Field label="Assigned region" required error={errors.region} hint="Regional data stays within the assigned region"><Select value={v.region} onChange={s('region')} placeholder="— Select region —" options={regions.map((r) => ({ value: r.id, label: r.name }))} /></Field>}
        <Field label={user ? 'Reset password' : 'Initial password'} required={!user} error={errors.password} hint="At least 8 characters, not too common"><Input type="password" autoComplete="new-password" value={v.password} onChange={s('password')} /></Field>
        {user && <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4 accent-teal-600" checked={v.is_active} onChange={(e) => setV({ ...v, is_active: e.target.checked })} />Account active</label>}
      </div>
    </Modal>
  )
}

export default function UsersAccounts() {
  const { user: me } = useAuth()
  const { t } = useLang()
  const toast = useToast()
  const [f, setF] = useState({ search: '', role__code: '', is_locked: '' })
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useApi('/users/', { ...f, page })
  const { data: roles } = useApi('/roles/')
  const [modal, setModal] = useState(null)
  const [confirm, setConfirm] = useState(null)
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }

  return (
    <div>
      <div className="mb-4 flex justify-end"><Button icon={UserPlus} onClick={() => setModal({ user: null })}>New user</Button></div>
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {(roles || []).map((r) => <div key={r.id} className="card p-4"><p className="text-xs text-slate-500">{r.name}</p><p className="text-xl font-bold text-navy-800">{r.user_count}</p><p className="mt-1 text-[11px] text-slate-400">{r.permissions.length} permissions</p></div>)}
      </div>
      <Card bodyClass="p-4" className="mb-4"><div className="grid gap-3 md:grid-cols-3">
        <div className="relative"><Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" /><input className="input pl-9" placeholder="Search users" value={f.search} onChange={(e) => set('search', e.target.value)} /></div>
        <Select value={f.role__code} onChange={(e) => set('role__code', e.target.value)} placeholder="All roles" options={(roles || []).map((r) => ({ value: r.code, label: r.name }))} />
        <Select value={f.is_locked} onChange={(e) => set('is_locked', e.target.value)} placeholder="Locked & unlocked" options={[{ value: 'true', label: 'Locked only' }, { value: 'false', label: 'Unlocked only' }]} />
      </div></Card>
      <ErrorBox error={error} onRetry={reload} />
      <Card bodyClass="px-5 pb-2 pt-5">
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty /> : (<>
          <div className="overflow-x-auto"><table className="tbl min-w-[860px]">
            <thead><tr>{['User', 'Role', 'Region', 'Status', 'Last login', ''].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{data.results.map((u) => (
              <tr key={u.id} className="hover:bg-slate-50">
                <td className="td"><p className="font-medium text-navy-800">{u.first_name} {u.last_name}</p><p className="text-xs text-slate-500">@{u.username} · {u.email || 'no email'}</p></td>
                <td className="td">{u.role_name}</td><td className="td">{u.region_name || 'National'}</td>
                <td className="td space-x-1">{u.is_locked ? <Badge value="CRITICAL"><Lock className="mr-1 h-3 w-3" />Locked</Badge> : u.is_active ? <Badge value="ACTIVE">Active</Badge> : <Badge value="INACTIVE">Inactive</Badge>}
                  {u.failed_login_attempts > 0 && !u.is_locked && <span className="text-xs text-amber-700">{u.failed_login_attempts} failed</span>}</td>
                <td className="td text-xs text-slate-500">{fmtDate(u.last_login)}</td>
                <td className="td whitespace-nowrap text-right">
                  {u.is_locked && <Button size="sm" variant="secondary" icon={Unlock} onClick={() => setConfirm({ kind: 'unlock', u })}>Unlock</Button>}
                  <Button size="sm" variant="ghost" icon={Pencil} onClick={() => setModal({ user: u })} aria-label="Edit" />
                  {u.is_active && u.id !== me.id && <Button size="sm" variant="ghost" icon={UserX} className="text-red-600" onClick={() => setConfirm({ kind: 'deactivate', u })} aria-label="Deactivate" />}
                </td>
              </tr>))}</tbody>
          </table></div>
          <Pagination page={page} count={data.count} onPage={setPage} />
        </>)}
      </Card>
      {modal && <UserModal open user={modal.user} roles={roles || []} onClose={() => setModal(null)} onSaved={reload} />}
      <ConfirmDialog open={!!confirm} title={confirm?.kind === 'unlock' ? 'Unlock account' : 'Deactivate account'}
        message={confirm?.kind === 'unlock' ? `Unlock ${confirm?.u.username}? Their failed-attempt counter will reset.` : `Deactivate ${confirm?.u.username}? They will no longer be able to sign in.`}
        variant={confirm?.kind === 'unlock' ? 'primary' : 'danger'} confirmLabel={confirm?.kind === 'unlock' ? 'Unlock' : 'Deactivate'}
        onConfirm={async () => {
          try {
            if (confirm.kind === 'unlock') await api(`/users/${confirm.u.id}/unlock/`, { method: 'POST' })
            else await api(`/users/${confirm.u.id}/`, { method: 'DELETE' })
            toast.success('Done.'); reload()
          } catch (e) { throw new Error(errorText(e)) }
        }} onClose={() => setConfirm(null)} />
    </div>
  )
}

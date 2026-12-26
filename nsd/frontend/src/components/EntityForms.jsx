import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorText, fieldErrors } from '../api/client'
import { useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Button, Field, Input, Modal, Select, Textarea } from './ui'

// ---- field specifications shared by the registration wizard and the change-request dialog
export const SPECS = {
  school: [
    { k: 'name', l: 'Official school name', req: true, ph: 'e.g. Hodan Primary School' },
    { k: '_code', l: 'School code', type: 'code' },
    { k: 'school_type', l: 'School type', type: 'select', ch: 'school_type', req: true },
    { k: 'ownership', l: 'Ownership', type: 'select', ch: 'ownership', req: true },
    { k: 'region', l: 'Region', type: 'region', req: true },
    { k: 'district', l: 'District', type: 'district', req: true },
    { k: 'village', l: 'Village / locality', ph: 'Enter village' },
    { k: 'latitude', l: 'GPS coordinates', type: 'gps', ph: 'Latitude, longitude', hint: 'e.g. 2.0441, 45.3022' },
    { k: 'phone', l: 'Contact phone', ph: 'Enter phone number', hint: 'e.g. +252 61 5551234' },
    { k: 'email', l: 'Contact email', type: 'email', ph: 'Enter email address' },
    { k: 'address', l: 'Address' },
    { k: 'established_year', l: 'Year established', type: 'number' },
    { k: 'status', l: 'Status', type: 'select', ch: 'status', req: true },
  ],
  contact: [
    { k: 'full_name', l: 'Full name', req: true },
    { k: 'role', l: 'Role', type: 'select', ch: 'contact_role', req: true },
    { k: 'phone', l: 'Phone', req: true },
    { k: 'email', l: 'Email', type: 'email' },
    { k: 'is_primary', l: 'Primary contact', type: 'checkbox' },
  ],
  building: [
    { k: 'name', l: 'Building name', req: true, hint: 'e.g. Block A' },
    { k: 'building_type', l: 'Building type', type: 'select', ch: 'building_type', req: true },
    { k: 'material', l: 'Construction material', type: 'select', ch: 'material' },
    { k: 'classrooms', l: 'Classrooms', type: 'number' },
    { k: 'floors', l: 'Floors', type: 'number' },
    { k: 'year_built', l: 'Year built', type: 'number' },
    { k: 'condition', l: 'Condition', type: 'select', ch: 'building_condition', req: true },
    { k: 'maintenance_status', l: 'Maintenance status', type: 'select', ch: 'maintenance_status', req: true },
    { k: 'last_inspection_date', l: 'Last inspection', type: 'date' },
    { k: 'notes', l: 'Notes', span: 2 },
  ],
  facility: [
    { k: 'facility_type', l: 'Facility', type: 'select', ch: 'facility_type', req: true },
    { k: 'is_available', l: 'Available at the school', type: 'checkbox' },
    { k: 'quantity', l: 'Quantity', type: 'number' },
    { k: 'condition', l: 'Condition', type: 'select', ch: 'facility_condition' },
    { k: 'notes', l: 'Notes', span: 2 },
  ],
  enrollment: [
    { k: 'academic_year', l: 'Academic year', req: true, hint: 'Format 2025-2026' },
    { k: 'male_students', l: 'Boys', type: 'number', req: true },
    { k: 'female_students', l: 'Girls', type: 'number', req: true },
    { k: 'students_with_disability', l: 'Students with disability', type: 'number' },
    { k: 'teachers', l: 'Teachers', type: 'number' },
  ],
}

export const DEFAULTS = {
  school: { name: '', school_type: '', ownership: '', region: '', district: '', village: '', address: '', latitude: '', longitude: '', phone: '', email: '', established_year: '', status: 'ACTIVE' },
  contact: { full_name: '', role: 'HEAD_TEACHER', phone: '', email: '', is_primary: false },
  building: { name: '', building_type: 'CLASSROOM_BLOCK', material: 'CONCRETE', classrooms: 0, floors: 1, year_built: '', condition: '', maintenance_status: 'NONE', last_inspection_date: '', notes: '' },
  facility: { facility_type: '', is_available: true, quantity: 1, condition: 'GOOD', notes: '' },
  enrollment: { academic_year: '2025-2026', male_students: '', female_students: '', students_with_disability: 0, teachers: '' },
}

/** Upload a photo for a draft request (multipart). */
export async function uploadPhoto(requestId, file) {
  const fd = new FormData()
  fd.append('photo', file)
  return api(`/requests/${requestId}/photo/`, { method: 'POST', form: fd })
}

/** Remove empty strings so optional numbers/dates are sent as "not provided". */
export function cleanValues(v) {
  const out = {}
  Object.entries(v).forEach(([k, x]) => {
    if (['id', 'total_students', 'code', 'photo'].includes(k) || k.startsWith('_') || k.endsWith('_display')) return
    out[k] = x === '' ? null : x
  })
  ;['village', 'address', 'phone', 'email', 'notes'].forEach((k) => { if (k in out && out[k] === null) out[k] = '' })
  return out
}

function GpsField({ label, hint, placeholder, error, lat, lon, onChange }) {
  const join = (a, b) => (a === '' || a === null || a === undefined ? '' : `${a}, ${b ?? ''}`)
  const [text, setText] = useState(join(lat, lon))
  const [bad, setBad] = useState('')
  const parse = (v) => {
    setText(v)
    if (!v.trim()) { setBad(''); onChange('', ''); return }
    const m = v.match(/^\s*(-?\d+(?:\.\d+)?)\s*[,; ]\s*(-?\d+(?:\.\d+)?)\s*$/)
    if (!m) { setBad('Write two numbers: latitude, longitude'); return }
    setBad(''); onChange(m[1], m[2])
  }
  return <Field label={label} error={bad || error} hint={hint}><Input value={text} error={bad || error} placeholder={placeholder} onChange={(e) => parse(e.target.value)} /></Field>
}

/** Optional school photo picker with preview (sent after the request is saved). */
export function PhotoPicker({ file, current, onChange }) {
  const [preview, setPreview] = useState(null)
  useEffect(() => {
    if (!file) { setPreview(null); return }
    const u = URL.createObjectURL(file); setPreview(u)
    return () => URL.revokeObjectURL(u)
  }, [file])
  const src = preview || current
  return (
    <div className="flex items-center gap-4 rounded-xl border border-dashed border-brand-200 bg-brand-50/50 p-3">
      {src ? <img src={src} alt="School" className="h-16 w-24 rounded-lg object-cover" /> : <div className="flex h-16 w-24 items-center justify-center rounded-lg bg-white text-xs text-slate-400">No photo</div>}
      <div className="text-sm">
        <label className="cursor-pointer font-medium text-brand-600 hover:underline">{src ? 'Change photo' : 'Add school photo'}
          <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => onChange(e.target.files?.[0] || null)} /></label>
        {file && <button type="button" className="ml-3 text-xs text-red-600" onClick={() => onChange(null)}>Remove</button>}
        <p className="text-xs text-slate-500">JPG, PNG or WEBP, max 5 MB. Shown after approval.</p>
      </div>
    </div>
  )
}

/** Searchable school selector (used by the Buildings / Facilities / Enrollment pages). */
export function SchoolPicker({ value, onChange }) {
  const [q, setQ] = useState('')
  const [opts, setOpts] = useState([])
  useEffect(() => {
    const h = setTimeout(() => api('/schools/', { params: { search: q, page_size: 20, ordering: 'name' } }).then((d) => setOpts(d.results)).catch(() => {}), 250)
    return () => clearTimeout(h)
  }, [q])
  return (
    <div className="space-y-2">
      <Input placeholder="Type a school name or code" value={q} onChange={(e) => setQ(e.target.value)} autoFocus />
      <ul className="max-h-64 overflow-y-auto rounded-lg border border-line">
        {opts.map((s) => (
          <li key={s.id}><button type="button" onClick={() => onChange(s)} className={`flex w-full justify-between px-3 py-2 text-left text-sm hover:bg-brand-50 ${value?.id === s.id ? 'bg-brand-50 font-semibold' : ''}`}>
            <span>{s.name}</span><span className="text-xs text-slate-500">{s.code} · {s.district_name}</span></button></li>
        ))}
        {!opts.length && <li className="px-3 py-3 text-sm text-slate-500">No approved schools found.</li>}
      </ul>
    </div>
  )
}

export function EntityFields({ spec, values, onChange, errors = {}, prefix = '', lockRegion, showCode = false }) {
  const { regions, districts, choices } = useLookups()
  const set = (k, v) => onChange({ ...values, [k]: v, ...(k === 'region' ? { district: '' } : {}) })
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {SPECS[spec].map((f) => {
        const err = errors[`${prefix}${f.k}`]
        const val = values[f.k] ?? ''
        let input
        if (f.type === 'code') {
          if (!showCode) return null
          input = <Input value={values.code || ''} placeholder="Generated after approval" disabled />
        } else if (f.type === 'gps') {
          const gpsErr = errors[`${prefix}latitude`] || errors[`${prefix}longitude`]
          return <GpsField key="gps" label={f.l} hint={f.hint} placeholder={f.ph} error={gpsErr} lat={values.latitude} lon={values.longitude}
            onChange={(lat, lon) => onChange({ ...values, latitude: lat, longitude: lon })} />
        } else if (f.type === 'select') input = <Select value={val} error={err} onChange={(e) => set(f.k, e.target.value)} placeholder="— Select —" options={choices[f.ch] || []} />
        else if (f.type === 'region') input = <Select value={val} error={err} disabled={lockRegion} onChange={(e) => set(f.k, e.target.value ? Number(e.target.value) : '')} placeholder="— Select region —" options={regions.map((r) => ({ value: r.id, label: r.name }))} />
        else if (f.type === 'district') input = <Select value={val} error={err} disabled={!values.region} onChange={(e) => set(f.k, e.target.value ? Number(e.target.value) : '')} placeholder={values.region ? '— Select district —' : 'Choose a region first'} options={districts.filter((d) => String(d.region) === String(values.region)).map((d) => ({ value: d.id, label: d.name }))} />
        else if (f.type === 'checkbox') return (
          <label key={f.k} className="flex items-center gap-2 self-end pb-2 text-sm"><input type="checkbox" className="h-4 w-4 accent-teal-600" checked={!!values[f.k]} onChange={(e) => set(f.k, e.target.checked)} />{f.l}{err && <span className="text-xs text-red-600">{err}</span>}</label>
        )
        else if (f.k === 'notes' && spec !== 'facility') input = <Textarea value={val} error={err} onChange={(e) => set(f.k, e.target.value)} className="min-h-[60px]" />
        else input = <Input type={f.type || 'text'} step={f.step} value={val} error={err} placeholder={f.ph} onChange={(e) => set(f.k, e.target.value)} />
        return <Field key={f.k} label={f.l} required={f.req} error={err} hint={f.hint} className={f.span === 2 ? 'sm:col-span-2' : ''}>{input}</Field>
      })}
    </div>
  )
}

const TYPE_SPEC = { SCHOOL_UPDATE: 'school', CONTACT: 'contact', BUILDING: 'building', FACILITY: 'facility', ENROLLMENT: 'enrollment' }
const TYPE_LABEL = { SCHOOL_UPDATE: 'school profile', CONTACT: 'contact', BUILDING: 'building', FACILITY: 'facility', ENROLLMENT: 'enrollment record' }

/** Dialog to propose a change to an approved school (goes into the approval workflow). */
export function ChangeRequestModal({ open, onClose, school, type, action, target, onDone }) {
  const { user } = useAuth()
  const { t } = useLang()
  const toast = useToast()
  const nav = useNavigate()
  const spec = TYPE_SPEC[type]
  const initial = () => {
    if (!spec) return {}
    if (type === 'SCHOOL_UPDATE') return Object.fromEntries(Object.keys(DEFAULTS.school).map((k) => [k, school[k] ?? '']))
    if (target) return Object.fromEntries(Object.keys(DEFAULTS[spec]).map((k) => [k, target[k] ?? '']))
    return { ...DEFAULTS[spec] }
  }
  const [values, setValues] = useState(initial)
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState('')
  const [photo, setPhoto] = useState(null)
  const [lastKey, setLastKey] = useState(null)
  const key = `${type}-${action}-${target?.id}-${open}`
  if (open && key !== lastKey) { setLastKey(key); setValues(initial()); setErrors({}); setPhoto(null) }

  const send = async (submit) => {
    setBusy(submit ? 'submit' : 'draft'); setErrors({})
    try {
      let req = await api('/requests/', { method: 'POST', body: {
        request_type: type, action, school_id: school.id, target_id: target?.id, submit: submit && !photo,
        payload: action === 'DELETE' ? {} : cleanValues(values),
      } })
      if (photo) {
        req = await uploadPhoto(req.id, photo)
        if (submit) req = await api(`/requests/${req.id}/submit/`, { method: 'POST' })
      }
      toast.success(submit ? `${req.reference} submitted for approval.` : `${req.reference} saved as draft.`)
      onDone?.(req); onClose()
      if (!submit) nav(`/approvals/${req.id}`)
    } catch (e) {
      setErrors(fieldErrors(e)); toast.error(errorText(e))
    } finally { setBusy('') }
  }

  const verb = { CREATE: 'Add', UPDATE: 'Update', DELETE: 'Remove' }[action]
  return (
    <Modal open={open} onClose={onClose} size="lg" title={`${verb} ${TYPE_LABEL[type]} — ${school?.name}`}
      footer={<>
        <Button variant="secondary" onClick={onClose}>{t('cancel')}</Button>
        <Button variant="secondary" loading={busy === 'draft'} onClick={() => send(false)}>{t('saveDraft')}</Button>
        <Button variant={action === 'DELETE' ? 'danger' : 'primary'} loading={busy === 'submit'} onClick={() => send(true)}>{t('submit')}</Button>
      </>}>
      <p className="mb-4 rounded-lg bg-teal-50 px-3 py-2 text-xs text-teal-800">This creates an approval request. The official record stays unchanged until a Ministry Officer approves it.</p>
      {errors.detail && <p className="mb-3 text-sm text-red-600">{errors.detail}</p>}
      {errors.duplicate && <p className="mb-3 text-sm text-red-600">{errors.duplicate}</p>}
      {action === 'DELETE'
        ? <p className="text-sm">Request removal of <b>{target?.name || target?.full_name || target?.facility_type_display || target?.academic_year}</b>? This only happens after approval.</p>
        : <EntityFields spec={spec} values={values} onChange={setValues} errors={errors} lockRegion={!!user.region} />}
      {type === 'SCHOOL_UPDATE' && <div className="mt-5"><PhotoPicker file={photo} current={school.photo} onChange={setPhoto} />{errors.photo && <p className="mt-1 text-xs text-red-600">{errors.photo}</p>}</div>}
    </Modal>
  )
}

import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Ban, CheckCircle2, CornerUpLeft, Pencil, Send, ShieldCheck, XCircle } from 'lucide-react'
import { api, errorText } from '../api/client'
import { useApi, useLookups } from '../api/hooks'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, ConfirmDialog, ErrorBox, Spinner, StatusBadge, fmtDate, fmtNum } from '../components/ui'

const FLOW = ['DRAFT', 'PENDING', 'REVIEW', 'DECISION']
const LABELS = { name: 'Name', school_type: 'Type', ownership: 'Ownership', region: 'Region', district: 'District', village: 'Village', address: 'Address', latitude: 'Latitude', longitude: 'Longitude',
  phone: 'Phone', email: 'Email', established_year: 'Established', status: 'Status', full_name: 'Full name', role: 'Role', is_primary: 'Primary', building_type: 'Building type', material: 'Material',
  classrooms: 'Classrooms', floors: 'Floors', year_built: 'Year built', condition: 'Condition', maintenance_status: 'Maintenance', last_inspection_date: 'Last inspection', notes: 'Notes',
  facility_type: 'Facility', is_available: 'Available', quantity: 'Quantity', academic_year: 'Academic year', male_students: 'Boys', female_students: 'Girls', students_with_disability: 'With disability', teachers: 'Teachers' }

function Timeline({ status }) {
  const { statusLabel } = useLang()
  const idx = status === 'DRAFT' ? 0 : status === 'PENDING' ? 1 : status === 'REVIEW' ? 2 : status === 'RETURNED' ? 0 : 3
  return (
    <ol className="flex items-center gap-2 overflow-x-auto text-xs">
      {FLOW.map((s, i) => {
        const done = i < idx || (i === 3 && idx === 3)
        const cur = i === idx
        const label = i === 3 ? (['APPROVED', 'REJECTED', 'CANCELLED'].includes(status) ? statusLabel(status) : 'Decision') : statusLabel(s)
        const tone = i === 3 && status === 'REJECTED' ? 'bg-red-600 text-white' : done ? 'bg-teal-600 text-white' : cur ? 'bg-navy-800 text-white' : 'bg-slate-200 text-slate-500'
        return (<li key={s} className="flex items-center gap-2"><span className={`whitespace-nowrap rounded-full px-3 py-1 font-semibold ${tone}`}>{i + 1}. {status === 'RETURNED' && i === 0 ? statusLabel('RETURNED') : label}</span>{i < 3 && <span className="h-px w-6 bg-slate-300" />}</li>)
      })}
    </ol>
  )
}

function useDisplay() {
  const { regions, districts, choices } = useLookups()
  const chMap = { school_type: 'school_type', ownership: 'ownership', status: 'status', role: 'contact_role', building_type: 'building_type', material: 'material', maintenance_status: 'maintenance_status', facility_type: 'facility_type' }
  return (k, v, type) => {
    if (v === null || v === undefined || v === '') return '—'
    if (typeof v === 'boolean') return v ? 'Yes' : 'No'
    if (k === 'region') return regions.find((r) => r.id === Number(v))?.name || v
    if (k === 'district') return districts.find((d) => d.id === Number(v))?.name || v
    if (k === 'condition') return (choices[type === 'FACILITY' ? 'facility_condition' : 'building_condition'] || []).find((c) => c.value === v)?.label || v
    if (chMap[k]) return (choices[chMap[k]] || []).find((c) => c.value === v)?.label || v
    if (typeof v === 'number') return fmtNum(v)
    return String(v)
  }
}

function KV({ data, type }) {
  const show = useDisplay()
  return <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-3">{Object.entries(data).map(([k, v]) => <div key={k}><dt className="text-xs text-slate-500">{LABELS[k] || k}</dt><dd className="text-sm font-medium">{show(k, v, type)}</dd></div>)}</dl>
}

export default function RequestDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const toast = useToast()
  const { t } = useLang()
  const show = useDisplay()
  const { data: r, error, reload, setData } = useApi(`/requests/${id}/`)
  const [dlg, setDlg] = useState(null)

  if (error) return <ErrorBox error={error.status === 404 ? { message: 'Request not found or not accessible to your role.' } : error} />
  if (!r) return <Spinner />

  const act = async (path, body, msg) => {
    try { const d = await api(`/requests/${id}/${path}/`, { method: 'POST', body }); setData(d); toast.success(msg) } catch (e) { toast.error(errorText(e)); throw new Error(errorText(e)) }
  }
  const A = r.allowed_actions
  const isUpdate = r.action === 'UPDATE' && r.original && Object.keys(r.original).length
  const changed = isUpdate ? Object.keys(r.payload).filter((k) => String(r.payload[k] ?? '') !== String(r.original[k] ?? '')) : []
  const DIALOGS = {
    submit: { title: 'Submit for approval', message: 'Send this request for regional verification?', confirmLabel: t('submit'), go: () => act('submit', {}, 'Submitted for approval.') },
    cancel: { title: 'Cancel request', message: 'Cancel this request? It will be closed and cannot be submitted again.', confirmLabel: 'Cancel request', variant: 'danger', go: () => act('cancel', {}, 'Request cancelled.') },
    verify: { title: 'Verify submission', message: 'Confirm the regional information is correct and send it to the Ministry for review?', confirmLabel: t('verify'), withComment: true, go: (c) => act('verify', { decision: 'verify', comment: c }, 'Verified and sent to Ministry review.') },
    rreturn: { title: 'Return for correction', message: 'Return this request to the submitter. Explain what must be corrected.', confirmLabel: t('return'), variant: 'warning', requireComment: true, go: (c) => act('verify', { decision: 'return', comment: c }, 'Returned to submitter.') },
    approve: { title: 'Approve request', message: 'Approve this request? The data will become the OFFICIAL school record immediately.', confirmLabel: t('approve'), withComment: true, go: (c) => act('decide', { decision: 'approve', comment: c }, 'Approved — official record updated.') },
    mreturn: { title: 'Return for correction', message: 'Return this request to the submitter for correction.', confirmLabel: t('return'), variant: 'warning', requireComment: true, go: (c) => act('decide', { decision: 'return', comment: c }, 'Returned to submitter.') },
    reject: { title: 'Reject request', message: 'Reject this request? It will be closed permanently.', confirmLabel: t('reject'), variant: 'danger', requireComment: true, go: (c) => act('decide', { decision: 'reject', comment: c }, 'Request rejected.') },
  }
  const isMinistry = A.includes('approve')

  return (
    <div className="space-y-5">
      <Link to="/approvals" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-navy-800"><ArrowLeft className="h-4 w-4" />{t('approvals')}</Link>
      <div className="card p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-semibold text-teal-700">{r.reference}</p>
            <h1 className="font-display mt-1 text-2xl font-bold text-ink">{r.title}</h1>
            <p className="mt-1 text-sm text-slate-500">{r.request_type_display} · {r.action.toLowerCase()} · {r.region_name} · by {r.created_by_name} · {fmtDate(r.created_at)}</p>
            {r.school && <Link to={`/schools/${r.school}`} className="mt-1 inline-block text-sm font-medium text-teal-700 hover:underline">{r.school_code} — {r.school_name}</Link>}
          </div>
          <StatusBadge status={r.status} />
        </div>
        <div className="mt-4"><Timeline status={r.status} /></div>
        {A.length > 0 && (
          <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
            {A.includes('edit') && <Button variant="secondary" icon={Pencil} onClick={() => nav(`/approvals/${id}/edit`)}>{t('edit')}</Button>}
            {A.includes('submit') && <Button icon={Send} onClick={() => setDlg('submit')}>{t('submit')}</Button>}
            {A.includes('cancel') && <Button variant="ghost" icon={Ban} className="text-red-600" onClick={() => setDlg('cancel')}>Cancel request</Button>}
            {A.includes('verify') && <Button icon={ShieldCheck} onClick={() => setDlg('verify')}>{t('verify')}</Button>}
            {isMinistry && <Button icon={CheckCircle2} onClick={() => setDlg('approve')}>{t('approve')}</Button>}
            {A.includes('return') && <Button variant="warning" icon={CornerUpLeft} onClick={() => setDlg(isMinistry ? 'mreturn' : 'rreturn')}>{t('return')}</Button>}
            {A.includes('reject') && <Button variant="danger" icon={XCircle} onClick={() => setDlg('reject')}>{t('reject')}</Button>}
          </div>
        )}
        {r.decision_comment && <p className="mt-4 rounded-lg bg-slate-50 p-3 text-sm"><b>Decision note{r.decided_by_name ? ` (${r.decided_by_name})` : ''}:</b> {r.decision_comment}</p>}
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          {r.photo && <Card title="Proposed school photo" subtitle="Becomes the official photo when approved"><img src={r.photo} alt="Proposed school" className="max-h-64 rounded-xl object-cover" /></Card>}
          {r.request_type === 'NEW_SCHOOL' ? (<>
            <Card title="Proposed school"><KV data={r.payload.school} /></Card>
            {['contacts', 'buildings', 'facilities', 'enrollments'].map((k) => (
              <Card key={k} title={`${k[0].toUpperCase()}${k.slice(1)} (${r.payload[k]?.length || 0})`}>
                {r.payload[k]?.length ? <div className="space-y-4 divide-y divide-slate-100">{r.payload[k].map((x, i) => <div key={i} className={i ? 'pt-4' : ''}><KV data={x} type={k === 'facilities' ? 'FACILITY' : ''} /></div>)}</div> : <p className="text-sm text-slate-500">None provided.</p>}
              </Card>
            ))}
          </>) : r.action === 'DELETE' ? (
            <Card title="Record to be removed"><KV data={r.original} type={r.request_type} /></Card>
          ) : isUpdate ? (
            <Card title="Proposed changes" subtitle={`${changed.length} field(s) changed · compared with official record v${r.base_version}`} bodyClass="p-0">
              <table className="w-full"><thead><tr><th className="th">Field</th><th className="th">Official (current)</th><th className="th">Proposed</th></tr></thead>
                <tbody>{Object.keys(r.payload).map((k) => (
                  <tr key={k} className={changed.includes(k) ? 'bg-amber-50/60' : ''}><td className="td text-slate-500">{LABELS[k] || k}</td>
                    <td className="td">{show(k, r.original[k], r.request_type)}</td>
                    <td className={`td ${changed.includes(k) ? 'font-semibold text-navy-800' : ''}`}>{show(k, r.payload[k], r.request_type)}{changed.includes(k) && <Badge value="POOR" className="ml-2">changed</Badge>}</td></tr>
                ))}</tbody></table>
            </Card>
          ) : <Card title="Proposed record"><KV data={r.payload} type={r.request_type} /></Card>}
        </div>

        <Card title={t('history')}>
          <ol className="relative space-y-5 border-l-2 border-slate-200 pl-5">
            {r.history.map((h) => (
              <li key={h.id} className="relative">
                <span className="absolute -left-[27px] top-1 h-3 w-3 rounded-full border-2 border-white bg-teal-600 ring-2 ring-teal-100" />
                <p className="text-sm font-semibold text-navy-800">{h.action.replace('_', ' ')}</p>
                <p className="text-xs text-slate-500">{h.actor_name} · {h.actor_role} · {fmtDate(h.created_at)}</p>
                {h.from_status && <p className="text-xs text-slate-400">{h.from_status} → {h.to_status}</p>}
                {h.comment && <p className="mt-1 rounded bg-slate-50 p-2 text-sm">{h.comment}</p>}
              </li>
            ))}
          </ol>
        </Card>
      </div>

      {dlg && <ConfirmDialog open {...DIALOGS[dlg]} onConfirm={DIALOGS[dlg].go} onClose={() => { setDlg(null); reload() }} />}
    </div>
  )
}

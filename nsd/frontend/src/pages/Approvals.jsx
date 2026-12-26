import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ClipboardCheck, Eye } from 'lucide-react'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { Empty, ErrorBox, Pagination, SearchBox, Select, Spinner, StatusBadge } from '../components/ui'

const NOUN = { CONTACT: 'contact', BUILDING: 'building', FACILITY: 'facility', ENROLLMENT: 'enrollment' }
export function requestLabel(r) {
  if (r.request_type === 'NEW_SCHOOL') return 'New school registration'
  if (r.request_type === 'SCHOOL_UPDATE') return 'School profile update'
  const n = NOUN[r.request_type]
  if (r.action === 'CREATE') return `New ${n} record`
  if (r.action === 'DELETE') return `Remove ${n} record`
  return { BUILDING: 'Building update', ENROLLMENT: 'Enrollment correction', FACILITY: 'Facility update', CONTACT: 'Contact update' }[r.request_type]
}

export default function Approvals() {
  const { user } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const { regions } = useLookups()
  const creator = ['DATA_ENTRY', 'REGIONAL'].includes(user.role)
  const [tab, setTab] = useState('pending')
  const [f, setF] = useState({ search: '', request_type: '', region: '' })
  const [page, setPage] = useState(1)
  const STATUS = { pending: 'PENDING,REVIEW', approved: 'APPROVED', rejected: 'REJECTED', drafts: 'DRAFT,RETURNED' }
  const params = { page, ...f, status__in: STATUS[tab], ...(tab === 'drafts' ? { mine: 1 } : {}), ordering: '-updated_at' }
  const { data, loading, error, reload } = useApi('/requests/', params)
  const { data: counts } = useApi('/requests/counts/', null, [data])
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }
  const c = counts?.by_status || {}
  const tabs = [
    ['pending', t('pendingRequests'), (c.PENDING || 0) + (c.REVIEW || 0)],
    ['approved', t('approvedRequests'), c.APPROVED || 0],
    ['rejected', t('rejectedRequests'), c.REJECTED || 0],
    creator && ['drafts', t('draftsReturned'), counts?.my_open_drafts || 0],
  ].filter(Boolean)
  const hint = tab === 'pending' && (user.role === 'REGIONAL' ? 'Requests marked “Pending verification” are waiting for you.' : user.role === 'MINISTRY' ? 'Requests marked “Ministry review” are waiting for your decision.' : '')

  return (
    <div>
      <h1 className="page-title mb-10">{t('approvals')}</h1>
      <div className="mb-5 flex flex-wrap items-center gap-4">
        <SearchBox className="min-w-[220px] flex-1" value={f.search} onChange={(v) => set('search', v)} placeholder="Search by reference or school..." />
        <Select className="h-12 !w-56" value={f.request_type} onChange={(e) => set('request_type', e.target.value)} placeholder="All request types" aria-label={t('type')}
          options={[['NEW_SCHOOL', 'New school'], ['SCHOOL_UPDATE', 'Profile update'], ['CONTACT', 'Contact'], ['BUILDING', 'Building'], ['FACILITY', 'Facility'], ['ENROLLMENT', 'Enrollment']].map(([value, label]) => ({ value, label }))} />
        {!user.region && <Select className="h-12 !w-48" value={f.region} onChange={(e) => set('region', e.target.value)} placeholder={t('allRegions')} aria-label={t('region')} options={regions.map((r) => ({ value: r.id, label: r.name }))} />}
      </div>

      <div className="overflow-hidden border border-line bg-white">
        <div className="flex flex-wrap gap-x-16 gap-y-2 border-b border-slate-400/70 px-14 pt-4">
          {tabs.map(([k, l, n]) => (
            <button key={k} onClick={() => { setTab(k); setPage(1) }} className={`flex items-center gap-3 border-b-[3px] pb-2.5 text-[20px] font-semibold ${tab === k ? 'border-brand-600 text-slate-500' : 'border-transparent text-slate-500 hover:text-ink'}`}>
              {l}<span className="flex h-7 min-w-7 items-center justify-center rounded-full bg-brand-100 px-1.5 text-[18px] font-bold text-brand-600">{n}</span>
            </button>
          ))}
        </div>
        {hint && <p className="px-6 pt-3 text-sm text-slate-500">{hint}</p>}
        <ErrorBox error={error} onRetry={reload} />
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty icon={ClipboardCheck} title={tab === 'pending' ? 'Nothing is waiting for approval.' : undefined} /> : (<>
          <div className={`overflow-x-auto px-3.5 pt-6 ${loading ? 'opacity-60' : ''}`}>
            <table className="tbl min-w-[900px]">
              <thead><tr>{['Request', 'School', 'Submitted by', 'Date', 'Status', 'Actions'].map((h, i) => <th key={h} className={`th !py-6 !text-[20px] ${i > 2 ? 'text-center' : ''}`}>{h}</th>)}</tr></thead>
              <tbody>{data.results.map((r) => (
                <tr key={r.id} className="cursor-pointer hover:bg-brand-50/40" onClick={() => nav(`/approvals/${r.id}`)}>
                  <td className="td border-slate-400/60 !py-4 !text-[16px] !font-semibold">{requestLabel(r)}<p className="text-xs font-normal text-slate-400">{r.reference}</p></td>
                  <td className="td border-slate-400/60 !text-[16px] !font-semibold">{r.school_name}<p className="text-xs font-normal text-slate-400">{r.school_code || r.region_name}</p></td>
                  <td className="td border-slate-400/60 !text-[16px] !font-semibold">{r.created_by_role}<p className="text-xs font-normal text-slate-400">{r.created_by_name}</p></td>
                  <td className="td border-slate-400/60 text-center !text-[16px] !font-semibold">{(r.submitted_at || r.created_at).slice(0, 10)}</td>
                  <td className="td border-slate-400/60 text-center"><StatusBadge status={r.status} /></td>
                  <td className="td border-slate-400/60 text-center"><span className="inline-flex items-center gap-1.5 rounded-md bg-brand-50 px-3 py-1 text-[14px] font-semibold text-slate-500"><Eye className="h-3.5 w-3.5" />{t('review')}</span></td>
                </tr>))}</tbody>
            </table>
          </div>
          <Pagination page={page} count={data.count} onPage={setPage} />
        </>)}
      </div>
    </div>
  )
}

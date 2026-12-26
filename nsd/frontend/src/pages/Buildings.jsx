import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Building2, Pencil, Plus, Trash2 } from 'lucide-react'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import AddRecord from '../components/AddRecord'
import { ChangeRequestModal } from '../components/EntityForms'
import { Badge, Button, Empty, ErrorBox, Pagination, SearchBox, Select, Spinner, StatCard, fmtNum } from '../components/ui'

const COND_LABEL = { GOOD: 'Good', FAIR: 'Fair', POOR: 'Poor', CRITICAL: 'Critical' }

export default function Buildings() {
  const { can } = useAuth()
  const { t } = useLang()
  const { choices } = useLookups()
  const [f, setF] = useState({ search: '', condition: '' })
  const [page, setPage] = useState(1)
  const params = { ...f, page, page_size: 15 }
  const { data, loading, error, reload } = useApi('/buildings/', params)
  const { data: stats, reload: reloadStats } = useApi('/buildings/stats/', { search: f.search })
  const [modal, setModal] = useState(null)
  const [adding, setAdding] = useState(false)
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }
  const done = () => { reload(); reloadStats() }
  const propose = can('school.propose')
  const by = Object.fromEntries((stats?.by_condition || []).map((c) => [c.key, c.count]))

  return (
    <div>
      <h1 className="page-title mb-8">{t('buildingsPage')}</h1>
      <div className="mb-7 grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Building2} label="Total buildings" value={fmtNum(stats?.total)} note={`${fmtNum(stats?.classrooms)} classrooms`} noteTone="gray" />
        <StatCard icon={Building2} tone="green" label="Good condition" value={fmtNum(by.GOOD)} note={stats?.total ? `${Math.round((100 * (by.GOOD || 0)) / stats.total)}% of total` : ''} noteTone="gray" onClick={() => set('condition', 'GOOD')} />
        <StatCard icon={Building2} tone="blue" label="Fair condition" value={fmtNum(by.FAIR)} note="Monitor" noteTone="gray" onClick={() => set('condition', 'FAIR')} />
        <StatCard icon={Building2} tone="orange" label="Poor / critical" value={fmtNum((by.POOR || 0) + (by.CRITICAL || 0))} note="Need maintenance" noteTone="orange" onClick={() => set('condition', 'POOR')} />
      </div>
      <div className="card px-6 py-7">
        <div className="mb-6 flex flex-wrap items-center gap-4">
          <SearchBox className="min-w-[240px] flex-1" value={f.search} onChange={(v) => set('search', v)} placeholder="Search buildings or schools..." />
          <Select className="h-12 !w-48 font-semibold" value={f.condition} onChange={(e) => set('condition', e.target.value)} placeholder="Condition: all" options={(choices.building_condition || []).map((c) => ({ value: c.value, label: `Condition: ${c.label}` }))} aria-label="Condition" />
          {propose && <Button icon={Plus} className="h-12" onClick={() => setAdding(true)}>Add building record</Button>}
        </div>
        <ErrorBox error={error} onRetry={reload} />
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty icon={Building2} /> : (<>
          <div className={`overflow-x-auto ${loading ? 'opacity-60' : ''}`}><table className="tbl min-w-[860px]">
            <thead><tr>{['School', 'Building', 'Classrooms', 'Year Built', 'Condition', 'Maintenance'].map((x) => <th key={x} className="th !text-[18px]">{x}</th>)}{propose && <th className="th text-right !text-[18px]">Actions</th>}</tr></thead>
            <tbody>{data.results.map((b) => (
              <tr key={b.id} className="hover:bg-brand-50/40">
                <td className="td !text-[17px] !font-semibold"><Link to={`/schools/${b.school_id}?tab=buildings`} className="hover:text-brand-600">{b.school_name}</Link><p className="text-xs font-normal text-slate-500">{b.school_code} · {b.district}, {b.region}</p></td>
                <td className="td !text-[17px] !font-semibold">{b.name}</td>
                <td className="td !text-[17px] !font-semibold">{b.classrooms}</td>
                <td className="td !text-[17px] !font-semibold">{b.year_built || '—'}</td>
                <td className="td !text-[17px] !font-semibold">{['POOR', 'CRITICAL'].includes(b.condition) ? <Badge value={b.condition}>{COND_LABEL[b.condition]}</Badge> : COND_LABEL[b.condition]}</td>
                <td className="td !font-normal text-slate-600">{b.maintenance_status_display}</td>
                {propose && <td className="td whitespace-nowrap text-right">
                  <button className="mr-4 text-slate-800 hover:text-brand-600" onClick={() => setModal({ action: 'UPDATE', b })} aria-label="Propose update"><Pencil className="h-5 w-5" /></button>
                  <button className="text-red-600 hover:text-red-700" onClick={() => setModal({ action: 'DELETE', b })} aria-label="Propose removal"><Trash2 className="h-5 w-5" /></button></td>}
              </tr>))}</tbody>
          </table></div>
          <Pagination page={page} count={data.count} pageSize={15} onPage={setPage} />
        </>)}
      </div>
      {modal && <ChangeRequestModal open type="BUILDING" action={modal.action} target={modal.b} school={{ id: modal.b.school_id, name: modal.b.school_name }} onClose={() => setModal(null)} onDone={done} />}
      <AddRecord open={adding} onClose={() => setAdding(false)} type="BUILDING" title="Add building record" onDone={done} />
    </div>
  )
}

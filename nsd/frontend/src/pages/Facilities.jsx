import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BookOpenCheck, Droplet, FlaskConical, Pencil, Plus, ShowerHead, Wifi, Wrench, Zap } from 'lucide-react'
import { useApi } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import AddRecord from '../components/AddRecord'
import { Badge, Button, Empty, ErrorBox, Pagination, SearchBox, Select, Spinner, StatCard } from '../components/ui'

const COLS = [['WATER', 'Water', Droplet, 'blue', 'Water Availability'], ['ELECTRICITY', 'Electricity', Zap, 'green', 'Electricity'], ['TOILETS', 'Toilets', ShowerHead, 'orange', 'Toilets'],
  ['INTERNET', 'Internet', Wifi, 'blue', 'Internet'], ['LIBRARY', 'Library', BookOpenCheck, 'green', 'Library'], ['SCIENCE_LAB', 'Laboratory', FlaskConical, 'orange', 'Laboratory']]

export default function Facilities() {
  const { can } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const [f, setF] = useState({ search: '', facility: 'WATER', available: '' })
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useApi('/facility-overview/', { ...f, page, page_size: 15 })
  const { data: stats, reload: reloadStats } = useApi('/facility-overview/stats/')
  const [adding, setAdding] = useState(false)
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }
  const st = Object.fromEntries((stats || []).map((x) => [x.key, x]))
  const cell = (v) => (v === null ? <span className="text-sm font-normal text-slate-400">—</span> : v.available ? 'Yes' : <Badge value="NO" className="!rounded-lg !px-4 !py-1 !text-[17px]">No</Badge>)

  return (
    <div>
      <h1 className="page-title mb-8">{t('facilitiesPage')}</h1>
      <div className="mb-7 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {COLS.map(([k, , Icon, tone, label]) => (
          <StatCard key={k} icon={Icon} tone={tone} label={label} value={st[k] ? `${Math.round(st[k].percent)}%` : '—'} note={st[k] ? `${st[k].schools_with} of ${st[k].total_schools} schools` : ''} noteTone="gray"
            onClick={() => setF({ ...f, facility: k, available: 'yes' })} />
        ))}
      </div>
      <div className="card px-6 py-7">
        <div className="mb-6 flex flex-wrap items-center gap-4">
          <SearchBox className="min-w-[240px] flex-1" value={f.search} onChange={(v) => set('search', v)} placeholder="Search facilities by school..." />
          <Select className="h-12 !w-48 font-semibold" value={f.available ? `${f.facility}:${f.available}` : ''} aria-label="Facility filter"
            onChange={(e) => { const [fac, av] = e.target.value.split(':'); setF({ ...f, facility: fac || 'WATER', available: av || '' }); setPage(1) }}
            placeholder={`${(COLS.find((c) => c[0] === f.facility) || COLS[0])[1]}: all`}
            options={COLS.flatMap(([k, l]) => [{ value: `${k}:yes`, label: `${l}: yes` }, { value: `${k}:no`, label: `${l}: no` }])} />
          {can('school.propose') && <Button icon={Plus} className="h-12" onClick={() => setAdding(true)}>Add facility record</Button>}
        </div>
        <ErrorBox error={error} onRetry={reload} />
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty icon={Wrench} /> : (<>
          <div className={`overflow-x-auto ${loading ? 'opacity-60' : ''}`}><table className="tbl min-w-[900px]">
            <thead><tr><th className="th !text-[18px]">School</th>{COLS.map(([k, l]) => <th key={k} className="th !text-[18px]">{l}</th>)}<th className="th text-right !text-[18px]">Actions</th></tr></thead>
            <tbody>{data.results.map((r) => (
              <tr key={r.school_id} className="hover:bg-brand-50/40">
                <td className="td !text-[17px] !font-semibold"><Link to={`/schools/${r.school_id}?tab=facilities`} className="hover:text-brand-600">{r.school_name}</Link><p className="text-xs font-normal text-slate-500">{r.district}, {r.region}</p></td>
                {COLS.map(([k]) => <td key={k} className="td !text-[17px] !font-semibold">{cell(r[k])}</td>)}
                <td className="td text-right"><button className="text-slate-800 hover:text-brand-600" title="Open the school's facilities to propose changes" onClick={() => nav(`/schools/${r.school_id}?tab=facilities`)} aria-label="Edit facilities"><Pencil className="h-5 w-5" /></button></td>
              </tr>))}</tbody>
          </table></div>
          <Pagination page={page} count={data.count} pageSize={15} onPage={setPage} />
        </>)}
      </div>
      <AddRecord open={adding} onClose={() => setAdding(false)} type="FACILITY" title="Add facility record" onDone={() => { reload(); reloadStats() }} />
    </div>
  )
}

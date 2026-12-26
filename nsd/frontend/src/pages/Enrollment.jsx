import { useState } from 'react'
import { Link } from 'react-router-dom'
import { GraduationCap, Pencil, Plus, School, Trash2 } from 'lucide-react'
import { useApi } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import AddRecord from '../components/AddRecord'
import { ChangeRequestModal } from '../components/EntityForms'
import { Button, Empty, ErrorBox, Pagination, SearchBox, Select, Spinner, StatCard, fmtNum } from '../components/ui'

const Letter = (ch) => function L(props) { return <span {...props} className={`${props.className} flex items-center justify-center rounded border-2 border-current text-sm font-bold`} style={{ width: 22, height: 22 }}>{ch}</span> }

export default function Enrollment() {
  const { can } = useAuth()
  const { t } = useLang()
  const [f, setF] = useState({ search: '', academic_year: '' })
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useApi('/enrollments/', { ...f, page, page_size: 15 })
  const { data: st, reload: reloadSt } = useApi('/enrollments/stats/', { academic_year: f.academic_year, search: f.search })
  const [modal, setModal] = useState(null)
  const [adding, setAdding] = useState(false)
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }
  const done = () => { reload(); reloadSt() }
  const propose = can('school.propose')
  const pct = (n) => (st?.total ? `${Math.round((100 * n) / st.total)}% of total` : '')

  return (
    <div>
      <h1 className="page-title mb-8">{t('enrollmentPage')}</h1>
      <div className="mb-7 grid gap-5 md:grid-cols-3">
        <StatCard icon={School} label="Total Students" value={fmtNum(st?.total)} note={st?.academic_year ? `Academic year ${st.academic_year} · ${fmtNum(st.records)} schools` : ''} noteTone="gray" />
        <StatCard icon={Letter('M')} tone="green" label="Male Students" value={fmtNum(st?.male)} note={pct(st?.male || 0)} noteTone="gray" />
        <StatCard icon={Letter('F')} tone="orange" label="Female Students" value={fmtNum(st?.female)} note={pct(st?.female || 0)} noteTone="gray" />
      </div>
      <div className="card px-6 py-7">
        <div className="mb-6 flex flex-wrap items-center gap-4">
          <SearchBox className="min-w-[240px] flex-1" value={f.search} onChange={(v) => set('search', v)} placeholder="Search schools..." />
          <Select className="h-12 !w-52 font-semibold" value={f.academic_year} onChange={(e) => set('academic_year', e.target.value)} placeholder="All academic years" options={(st?.years || []).map((y) => ({ value: y, label: y }))} aria-label="Academic year" />
          {propose && <Button icon={Plus} className="h-12" onClick={() => setAdding(true)}>Add enrollment record</Button>}
        </div>
        <ErrorBox error={error} onRetry={reload} />
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty icon={GraduationCap} /> : (<>
          <div className={`overflow-x-auto ${loading ? 'opacity-60' : ''}`}><table className="tbl min-w-[860px]">
            <thead><tr>{['Academic Year', 'School', 'Region', 'Male', 'Female', 'Total'].map((x) => <th key={x} className="th !text-[18px]">{x}</th>)}{propose && <th className="th text-right !text-[18px]">Actions</th>}</tr></thead>
            <tbody>{data.results.map((e) => (
              <tr key={e.id} className="hover:bg-brand-50/40">
                <td className="td !text-[17px] !font-semibold">{e.academic_year}</td>
                <td className="td !text-[17px] !font-semibold"><Link to={`/schools/${e.school_id}?tab=enrollment`} className="hover:text-brand-600">{e.school_name}</Link></td>
                <td className="td !text-[17px] !font-semibold">{e.region}</td>
                <td className="td !text-[17px] !font-semibold">{fmtNum(e.male_students)}</td>
                <td className="td !text-[17px] !font-semibold">{fmtNum(e.female_students)}</td>
                <td className="td !text-[17px] !font-semibold">{fmtNum(e.total_students)}</td>
                {propose && <td className="td whitespace-nowrap text-right">
                  <button className="mr-4 text-slate-800 hover:text-brand-600" onClick={() => setModal({ action: 'UPDATE', e })} aria-label="Propose update"><Pencil className="h-5 w-5" /></button>
                  <button className="text-red-600 hover:text-red-700" onClick={() => setModal({ action: 'DELETE', e })} aria-label="Propose removal"><Trash2 className="h-5 w-5" /></button></td>}
              </tr>))}</tbody>
          </table></div>
          <Pagination page={page} count={data.count} pageSize={15} onPage={setPage} />
        </>)}
      </div>
      {modal && <ChangeRequestModal open type="ENROLLMENT" action={modal.action} target={modal.e} school={{ id: modal.e.school_id, name: modal.e.school_name }} onClose={() => setModal(null)} onDone={done} />}
      <AddRecord open={adding} onClose={() => setAdding(false)} type="ENROLLMENT" title="Add enrollment record" onDone={done} />
    </div>
  )
}

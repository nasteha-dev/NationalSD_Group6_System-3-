import { useEffect, useState } from 'react'
import { Eye } from 'lucide-react'
import { api, download, errorText } from '../api/client'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import ChatPanel from '../components/ChatPanel'
import { Button, Card, Empty, Field, Input, Pagination, Select, Spinner } from '../components/ui'

const SHORT = { national: 'National summary', regional: 'Regional', directory: 'School directory', enrollment: 'Enrollment', infrastructure: 'Buildings & facilities', approvals: 'Approvals' }
const FILTERS = {
  national: ['academic_year'], regional: ['region', 'district', 'school_type', 'ownership', 'academic_year'],
  directory: ['search', 'region', 'district', 'school_type', 'ownership', 'status'], enrollment: ['region', 'district', 'school_type', 'ownership', 'academic_year'],
  infrastructure: ['region', 'district', 'school_type', 'condition'], approvals: ['region', 'status_req', 'date_from', 'date_to'],
}
const PAGE = 25

export default function Reports() {
  const { user, can } = useAuth()
  const { t } = useLang()
  const toast = useToast()
  const { regions, districts, choices } = useLookups()
  const { data: dash } = useApi('/dashboard/')
  const [type, setType] = useState('directory')
  const [f, setF] = useState({})
  const [rep, setRep] = useState(null)
  const [busy, setBusy] = useState('')
  const [page, setPage] = useState(1)
  const [sid, setSid] = useState(null)

  useEffect(() => { setRep(null); setF({}) }, [type])
  const params = () => { const p = { ...f }; if (p.status_req) { p.status = p.status_req; delete p.status_req } return p }
  const run = async () => {
    setBusy('run'); setPage(1)
    try { setRep(await api(`/reports/${type}/`, { params: params() })) } catch (e) { toast.error(errorText(e)); setRep(null) } finally { setBusy('') }
  }
  const exp = async (fmt) => {
    setBusy(fmt)
    try { const name = await download(`/reports/${type}/`, { ...params(), export: fmt }); toast.success(`Downloaded ${name}`) } catch (e) { toast.error(errorText(e)) } finally { setBusy('') }
  }
  const set = (k, v) => setF({ ...f, [k]: v, ...(k === 'region' ? { district: '' } : {}) })
  const rid = user.region || f.region
  const show = (k) => FILTERS[type].includes(k) && !(k === 'region' && user.region)
  const years = ['2025-2026', '2024-2025', '2023-2024'].map((y) => ({ value: y, label: y }))

  const fac = Object.fromEntries((dash?.facilities || []).map((x) => [x.key, x.percent]))
  const bc = dash?.building_conditions || []
  const good = bc.length ? Math.round((100 * (bc.find((c) => c.key === 'GOOD')?.count || 0)) / Math.max(1, bc.reduce((a, c) => a + c.count, 0))) : 0
  const indicators = [['Schools with water', fac.WATER], ['Schools with electricity', fac.ELECTRICITY], ['Schools with toilets', fac.TOILETS], ['Schools with internet', fac.INTERNET], ['Buildings in good condition', good]]

  return (
    <div>
      <h1 className="page-title">{t('analyticsReports')}</h1>
      <p className="mt-6 mb-10 text-[16px] text-slate-500">Monitor school coverage, enrollment and infrastructure indicators{user.region_name ? ` — ${user.region_name}` : ''}</p>

      <div className="grid gap-8 xl:grid-cols-[1fr_465px]">
        <Card title="Infrastructure indicators">
          {!dash ? <Spinner /> : <div className="space-y-3 pt-8 pb-2">
            {indicators.map(([l, v]) => (
              <div key={l} className="grid grid-cols-[230px_1fr] items-center gap-6 text-[13px] text-slate-600">
                <span>{l}</span>
                <div className="relative h-[13px] rounded-full bg-brand-100/80"><div className="h-full rounded-full bg-brand-600" style={{ width: `${v || 0}%` }} />
                  <span className="absolute -right-1 top-1/2 -translate-y-1/2 translate-x-full pl-1 text-[10px] text-brand-600">{Math.round(v || 0)}%</span></div>
              </div>
            ))}
          </div>}
        </Card>
        <Card title="Export report" subtitle="Choose report type">
          <div className="flex flex-wrap gap-2 pt-3">
            {Object.entries(SHORT).map(([k, l]) => <button key={k} onClick={() => setType(k)} className={`rounded-md px-3 py-1.5 text-[11.5px] font-semibold ${type === k ? 'bg-brand-600 text-white' : 'bg-brand-50 text-brand-700 hover:bg-brand-100'}`}>{l}</button>)}
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3">
            {show('search') && <Field label={t('search')}><Input value={f.search || ''} onChange={(e) => set('search', e.target.value)} placeholder="Name or code" /></Field>}
            {show('region') && <Field label={t('region')} required={type === 'regional'}><Select value={f.region || ''} onChange={(e) => set('region', e.target.value)} placeholder={type === 'regional' ? '— Select —' : t('allRegions')} options={regions.map((r) => ({ value: r.id, label: r.name }))} /></Field>}
            {show('district') && <Field label={t('district')}><Select value={f.district || ''} onChange={(e) => set('district', e.target.value)} placeholder="All" options={districts.filter((d) => !rid || String(d.region) === String(rid)).map((d) => ({ value: d.id, label: d.name }))} /></Field>}
            {show('school_type') && <Field label={t('type')}><Select value={f.school_type || ''} onChange={(e) => set('school_type', e.target.value)} placeholder="All" options={choices.school_type || []} /></Field>}
            {show('ownership') && <Field label={t('ownership')}><Select value={f.ownership || ''} onChange={(e) => set('ownership', e.target.value)} placeholder="All" options={choices.ownership || []} /></Field>}
            {show('status') && <Field label={t('status')}><Select value={f.status || ''} onChange={(e) => set('status', e.target.value)} placeholder="All" options={choices.status || []} /></Field>}
            {show('condition') && <Field label="Building condition"><Select value={f.condition || ''} onChange={(e) => set('condition', e.target.value)} placeholder="Any" options={choices.building_condition || []} /></Field>}
            {show('academic_year') && <Field label="Academic year"><Select value={f.academic_year || ''} onChange={(e) => set('academic_year', e.target.value)} placeholder="Latest" options={years} /></Field>}
            {show('status_req') && <Field label={t('status')}><Select value={f.status_req || ''} onChange={(e) => set('status_req', e.target.value)} placeholder="All" options={['PENDING', 'REVIEW', 'RETURNED', 'APPROVED', 'REJECTED', 'CANCELLED'].map((s) => ({ value: s, label: s }))} /></Field>}
            {show('date_from') && <Field label="From"><Input type="date" value={f.date_from || ''} onChange={(e) => set('date_from', e.target.value)} /></Field>}
            {show('date_to') && <Field label="To"><Input type="date" value={f.date_to || ''} onChange={(e) => set('date_to', e.target.value)} /></Field>}
          </div>
          <div className="mx-auto mt-5 flex max-w-[326px] flex-col gap-2.5">
            {can('report.export') && <Button className="h-[41px]" loading={busy === 'pdf'} onClick={() => exp('pdf')}>Download PDF</Button>}
            {can('report.export') && <Button variant="soft" className="h-[41px]" loading={busy === 'xlsx'} onClick={() => exp('xlsx')}>Export Excel</Button>}
            <Button variant="ghost" icon={Eye} className="h-[36px]" loading={busy === 'run'} onClick={run}>Preview on screen</Button>
          </div>
        </Card>
      </div>

      {(rep || busy === 'run') && (
        <Card className="mt-8" title={rep?.title || 'Preview'} subtitle={rep ? `${rep.subtitle} · ${rep.scope} · generated ${rep.generated_at}` : ''} bodyClass="px-5 pb-2 pt-3">
          {busy === 'run' ? <Spinner /> : !rep.rows.length ? <Empty /> : (<>
            <div className="overflow-x-auto"><table className="tbl min-w-[800px]">
              <thead><tr>{rep.columns.map((c) => <th key={c.key} className="th !text-[13px]">{c.label}</th>)}</tr></thead>
              <tbody>
                {rep.rows.slice((page - 1) * PAGE, page * PAGE).map((r, i) => <tr key={i} className="hover:bg-brand-50/40">{rep.columns.map((c) => <td key={c.key} className="td whitespace-nowrap !text-[13px] !font-normal">{typeof r[c.key] === 'number' ? r[c.key].toLocaleString() : r[c.key] || '—'}</td>)}</tr>)}
                {rep.totals && page === Math.ceil(rep.rows.length / PAGE) && <tr className="bg-brand-50 font-semibold">{rep.columns.map((c) => <td key={c.key} className="td whitespace-nowrap !text-[13px]">{typeof rep.totals[c.key] === 'number' ? rep.totals[c.key].toLocaleString() : rep.totals[c.key] ?? ''}</td>)}</tr>}
              </tbody>
            </table></div>
            <Pagination page={page} count={rep.rows.length} pageSize={PAGE} onPage={setPage} />
          </>)}
        </Card>
      )}

      {can('chatbot.use') && <section className="mt-8 border border-line bg-white px-8 py-8 shadow-[0_10px_30px_-18px_rgba(22,46,113,.3)]">
        <ChatPanel sid={sid} onSession={setSid} height="h-[300px]" showSuggestions />
      </section>}
    </div>
  )
}

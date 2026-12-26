import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowRight } from 'lucide-react'
import { download, errorText } from '../api/client'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, ErrorBox, Select, Spinner, StatCard, fmtNum } from '../components/ui'

const PALETTE = ['#3F75E0', '#162E71', '#8FB0EE', '#F09343', '#C2502D', '#7A8CA3']
const COND = { GOOD: '#3FAE52', FAIR: '#3F75E0', POOR: '#F09343', CRITICAL: '#D64545' }
const tip = { contentStyle: { borderRadius: 10, border: '1px solid #e3e8f2', fontSize: 12 }, formatter: (v) => fmtNum(v) }

function relDay(d) {
  if (!d) return '—'
  const days = Math.floor((Date.now() - new Date(d).getTime()) / 86400000)
  if (days <= 0) return 'Today'
  if (days === 1) return 'Yesterday'
  if (days < 30) return `${days} days ago`
  return new Date(d).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default function Dashboard() {
  const { user, can } = useAuth()
  const { t } = useLang()
  const nav = useNavigate()
  const toast = useToast()
  const { regions } = useLookups()
  const [region, setRegion] = useState('')
  const [pdfBusy, setPdfBusy] = useState(false)
  const [showAllRegions, setShowAllRegions] = useState(false)
  const { data, error, reload } = useApi('/dashboard/', { region })

  if (error) return <ErrorBox error={error} onRetry={reload} />
  if (!data) return <Spinner />
  const k = data.kpis
  const h = new Date().getHours()
  const greet = h < 12 ? t('goodMorning') : h < 17 ? t('goodAfternoon') : t('goodEvening')
  const max = Math.max(1, ...data.schools_by_region.map((r) => r.schools))
  const bars = showAllRegions ? data.schools_by_region : data.schools_by_region.slice(0, 6)
  const pdf = async () => {
    setPdfBusy(true)
    try { await download(user.region ? '/reports/regional/' : '/reports/national/', { export: 'pdf' }); toast.success('PDF report downloaded.') } catch (e) { toast.error(errorText(e)) } finally { setPdfBusy(false) }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{greet}, Ministery Of Education</h1>
          <p className="mt-6 text-[16px] text-slate-500">{data.scope.region_name ? `${data.scope.region_name} region school information at a glance` : t('atAGlance')} · {user.role_name}</p>
        </div>
        {!user.region && <Select value={region} onChange={(e) => setRegion(e.target.value)} className="!w-56" placeholder={t('allRegions')} options={regions.map((r) => ({ value: r.id, label: r.name }))} aria-label={t('region')} />}
      </div>

      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label={t('totalSchools')} value={fmtNum(k.total_schools)} note={`+${k.new_this_year} this year`} onClick={() => nav('/schools')} />
        <StatCard label="Total students" value={fmtNum(k.total_students)} note={data.scope.region_name ? `Academic year ${k.academic_year}` : `Across all regions · ${k.academic_year}`} onClick={() => nav('/enrollment')} />
        <StatCard label={t('regionsCovered')} value={k.regions_covered} note={user.region ? 'Your assigned region' : `National coverage · ${k.total_regions} regions`} />
        <StatCard label={t('pendingApprovals')} value={fmtNum(k.pending_approvals)} note={k.pending_approvals ? 'Needs review' : 'Nothing waiting'} noteTone={k.pending_approvals ? 'green' : 'gray'} onClick={() => nav('/approvals')} />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_470px]">
        <Card title={t('schoolDistribution')} action={data.schools_by_region.length > 6 && <button className="text-sm font-medium text-brand-600" onClick={() => setShowAllRegions(!showAllRegions)}>{showAllRegions ? 'Show top 6' : `All ${data.schools_by_region.length} regions`}</button>}>
          <div className="space-y-3 pt-4">
            {bars.map((r) => (
              <div key={r.region_id} className="grid grid-cols-[150px_1fr_44px] items-center gap-4 text-[13px]">
                <span className="truncate text-slate-600">{r.region}</span>
                <div className="h-[15px] overflow-hidden rounded-full bg-brand-100/70"><div className="h-full rounded-full bg-brand-600" style={{ width: `${(100 * r.schools) / max}%` }} /></div>
                <span className="text-right font-semibold text-slate-900">{fmtNum(r.schools)}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card title={t('quickActions')}>
          <div className="mx-auto flex max-w-[326px] flex-col gap-3 pt-6 pb-2">
            {can('school.propose') && <Button onClick={() => nav('/schools/new')} className="h-[41px]">+ {t('registerSchool')}</Button>}
            <Button variant="soft" onClick={() => nav('/approvals')} className="h-[41px]">Review submissions</Button>
            {can('report.export') && <Button variant="soft" loading={pdfBusy} onClick={pdf} className="h-[41px]">Generate PDF report</Button>}
            {can('chatbot.use') && <Button variant="soft" onClick={() => nav('/chatbot')} className="h-[41px]">Ask the AI assistant</Button>}
          </div>
        </Card>
      </div>

      <Card title={t('recentlyUpdated')} bodyClass="px-5 pb-4 pt-4">
        <div className="overflow-x-auto"><table className="tbl min-w-[760px]">
          <thead><tr>{['School name', 'Region', 'Last updated', 'Status', 'Action'].map((x) => <th key={x} className="th !text-brand-600">{x}</th>)}</tr></thead>
          <tbody>{data.recent_updates.map((s) => (
            <tr key={s.id} className="hover:bg-brand-50/40">
              <td className="td"><Link to={`/schools/${s.id}`} className="font-semibold text-ink hover:text-brand-600">{s.name}</Link><p className="text-xs font-normal text-slate-500">{s.code} · {s.district}</p></td>
              <td className="td font-normal text-slate-600">{s.region}</td>
              <td className="td font-normal text-slate-600">{relDay(s.approved_at)}</td>
              <td className="td font-normal text-slate-600">Approved</td>
              <td className="td"><Link to={`/schools/${s.id}`} className="inline-flex items-center gap-1 font-normal text-slate-600 hover:text-brand-600">View <ArrowRight className="h-4 w-4" /></Link></td>
            </tr>
          ))}</tbody>
        </table></div>
      </Card>

      <div>
        <h2 className="font-display mb-4 text-xl font-semibold text-ink">Analytics</h2>
        <div className="grid gap-6 lg:grid-cols-2 xl:grid-cols-3">
          <Card title={t('ownershipStats')} bodyClass="p-3">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart><Pie data={data.ownership} dataKey="count" nameKey="label" innerRadius={55} outerRadius={90} paddingAngle={2} isAnimationActive={false}>
                {data.ownership.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Pie><Tooltip {...tip} /><Legend wrapperStyle={{ fontSize: 12 }} /></PieChart>
            </ResponsiveContainer>
          </Card>
          <Card title={t('typeStats')} bodyClass="p-3">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data.school_types}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eef1f7" />
                <XAxis dataKey="label" tick={{ fontSize: 10 }} interval={0} tickFormatter={(v) => v.split(' ')[0]} /><YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip {...tip} /><Bar dataKey="count" name="Schools" fill="#162E71" radius={[6, 6, 0, 0]} /></BarChart>
            </ResponsiveContainer>
          </Card>
          <Card title={t('buildingConditions')} subtitle={`${fmtNum(k.buildings)} buildings · ${fmtNum(k.classrooms)} classrooms`} bodyClass="p-3">
            <ResponsiveContainer width="100%" height={245}>
              <BarChart data={data.building_conditions}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eef1f7" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} tickFormatter={(v) => v.split(' ')[0]} /><YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip {...tip} /><Bar dataKey="count" name="Buildings" radius={[6, 6, 0, 0]}>{data.building_conditions.map((c) => <Cell key={c.key} fill={COND[c.key]} />)}</Bar></BarChart>
            </ResponsiveContainer>
          </Card>
          <Card title={t('enrollmentTrend')} bodyClass="p-3">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={data.enrollment_trend}><CartesianGrid strokeDasharray="3 3" stroke="#eef1f7" />
                <XAxis dataKey="academic_year" tick={{ fontSize: 11 }} /><YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => (v >= 1000 ? `${Math.round(v / 1000)}k` : v)} />
                <Tooltip {...tip} /><Legend wrapperStyle={{ fontSize: 12 }} />
                <Line dataKey="total" name="Total" stroke="#162E71" strokeWidth={2.5} /><Line dataKey="male" name="Boys" stroke="#3F75E0" strokeWidth={2} /><Line dataKey="female" name="Girls" stroke="#F09343" strokeWidth={2} /></LineChart>
            </ResponsiveContainer>
          </Card>
          <Card title={t('enrollmentByRegion')} subtitle={k.academic_year} className="lg:col-span-2" bodyClass="p-3">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data.enrollment_by_region}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eef1f7" />
                <XAxis dataKey="region" tick={{ fontSize: 10 }} interval={0} angle={-30} textAnchor="end" height={64} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => (v >= 1000 ? `${Math.round(v / 1000)}k` : v)} />
                <Tooltip {...tip} /><Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="male" name="Boys" stackId="e" fill="#3F75E0" /><Bar dataKey="female" name="Girls" stackId="e" fill="#F09343" radius={[6, 6, 0, 0]} /></BarChart>
            </ResponsiveContainer>
          </Card>
          <Card title={t('approvals')} subtitle="Requests by status" className="xl:col-span-3">
            <div className="flex flex-wrap gap-3 pt-2">{data.approvals.map((a) => <button key={a.key} onClick={() => nav('/approvals')} className="flex items-center gap-2 rounded-xl bg-brand-50 px-4 py-2 text-sm"><Badge value={a.key}>{a.label}</Badge><b className="text-ink">{fmtNum(a.count)}</b></button>)}</div>
          </Card>
        </div>
      </div>
    </div>
  )
}

import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink, History, Pencil, Plus, Trash2 } from 'lucide-react'
import { useApi } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { ChangeRequestModal } from '../components/EntityForms'
import { Badge, Button, Card, Empty, ErrorBox, Spinner, StatusBadge, fmtDate, fmtNum } from '../components/ui'
import { SchoolPhoto } from './Schools'

const OWN_LABEL = { PUBLIC: 'Government', PRIVATE: 'Private', COMMUNITY: 'Community', NGO: 'NGO / Faith-based' }

function Row({ label, children }) {
  return <div className="grid grid-cols-[130px_1fr] items-start gap-3 py-2"><dt className="pt-0.5 text-[12px] text-slate-500">{label}</dt><dd className="text-[16px] font-medium text-slate-900">{children === null || children === undefined || children === '' ? '—' : children}</dd></div>
}

function Table({ cols, rows, actions }) {
  if (!rows.length) return <Empty />
  return (
    <div className="overflow-x-auto"><table className="tbl min-w-[640px]">
      <thead><tr>{cols.map((c) => <th key={c[0]} className="th">{c[1]}</th>)}{actions && <th className="th text-right">Actions</th>}</tr></thead>
      <tbody>{rows.map((r) => (
        <tr key={r.id} className="hover:bg-brand-50/40">
          {cols.map(([k, , render]) => <td key={k} className="td">{render ? render(r) : r[k] ?? '—'}</td>)}
          {actions && <td className="td whitespace-nowrap text-right">{actions(r)}</td>}
        </tr>))}</tbody>
    </table></div>
  )
}

export default function SchoolProfile() {
  const { id } = useParams()
  const [sp, setSp] = useSearchParams()
  const { can } = useAuth()
  const { t } = useLang()
  const { data: s, error, loading, reload } = useApi(`/schools/${id}/`)
  const { data: hist, reload: reloadHist } = useApi(`/schools/${id}/history/`)
  const tab = sp.get('tab') || 'overview'
  const setTab = (k) => setSp(k === 'overview' ? {} : { tab: k }, { replace: true })
  const [modal, setModal] = useState(null)

  if (error) return <ErrorBox error={error.status === 404 ? { message: 'School not found or outside your assigned region.' } : error} onRetry={reload} />
  if (loading || !s) return <Spinner />
  const propose = can('school.propose')
  const open = (type, action, target) => setModal({ type, action, target })
  const rowActions = (type) => propose ? (r) => (
    <span className="inline-flex gap-3">
      <button onClick={() => open(type, 'UPDATE', r)} className="text-slate-800 hover:text-brand-600" aria-label="Propose update"><Pencil className="h-5 w-5" /></button>
      <button onClick={() => open(type, 'DELETE', r)} className="text-red-600 hover:text-red-700" aria-label="Propose removal"><Trash2 className="h-5 w-5" /></button>
    </span>
  ) : null
  const addBtn = (type, label) => propose && <Button size="sm" icon={Plus} onClick={() => open(type, 'CREATE')}>{label}</Button>
  const fac = Object.fromEntries(s.facilities.map((f) => [f.facility_type, f]))
  const facText = (k) => (!fac[k] ? <span className="text-slate-400">Not recorded</span> : fac[k].is_available ? `Available · ${fac[k].condition_display}` : <Badge value="NO">Not available</Badge>)
  const poor = s.buildings.filter((b) => ['POOR', 'CRITICAL'].includes(b.condition)).length
  const classrooms = s.buildings.reduce((a, b) => a + b.classrooms, 0)
  const tabs = [['overview', 'Overview'], ['buildings', 'Buildings'], ['facilities', 'Facilities'], ['enrollment', 'Enrollment'], ['contacts', 'Contacts'], ['location', 'Location'], ['history', 'History']]

  return (
    <div className="space-y-7">
      <div className="flex items-center justify-between">
        <Link to="/schools" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-ink"><ArrowLeft className="h-4 w-4" />{t('schoolsDirectory')}</Link>
        {propose && <Button icon={Pencil} onClick={() => open('SCHOOL_UPDATE', 'UPDATE')}>{t('proposeChange')}</Button>}
      </div>
      <div className="flex flex-col gap-6 md:flex-row md:items-center">
        <SchoolPhoto school={s} className="h-[160px] w-full shrink-0 rounded-2xl md:w-[343px]" />
        <div>
          <h1 className="text-[17px] font-semibold text-ink md:text-[20px]">{s.name}</h1>
          <div className="mt-3 flex flex-wrap gap-2"><Badge value="APPROVED">APPROVED</Badge>{s.status !== 'ACTIVE' && <Badge value={s.status}>{s.status}</Badge>}
            {s.open_requests > 0 && <Badge value="PENDING">{s.open_requests} pending change(s)</Badge>}</div>
          <p className="mt-3 text-[13px] text-slate-500"><span className="mr-4 font-medium">{s.code}</span>{[s.village !== s.district_name && s.village, s.district_name, s.region_name].filter(Boolean).join(', ')}</p>
          <p className="mt-2 text-[13px] text-slate-800">{s.name} profile: contacts, GPS coordinates, building condition, facilities and annual student enrollment records · official record v{s.version}, approved {fmtDate(s.approved_at, false)}{s.approved_by_name ? ` by ${s.approved_by_name}` : ''}.</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-3 md:justify-between">
        {tabs.map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`min-w-[90px] rounded-full border px-4 py-1 text-[13px] transition ${tab === k ? 'border-brand-600 bg-brand-600 text-white' : 'border-brand-600/70 bg-brand-50 text-brand-700 hover:bg-brand-100'}`}>{l}</button>)}
      </div>

      {tab === 'overview' && (<>
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="School Profile"><dl>
            <Row label="School Name:">{s.name}</Row>
            <Row label="School Type:">{OWN_LABEL[s.ownership]} {s.school_type_display} School</Row>
            <Row label="Region / District:">{s.region_name} / {s.district_name}</Row>
            <Row label="Phone:">{s.phone}</Row>
            <Row label="Email:">{s.email}</Row>
            <Row label="Head teacher:">{s.contacts.find((c) => c.is_primary)?.full_name}</Row>
            <Row label="GPS:">{s.latitude ? `${Number(s.latitude).toFixed(5)}° N, ${Number(s.longitude).toFixed(5)}° E` : null}</Row>
          </dl></Card>
          <Card title="Infrastructure summary"><dl>
            <Row label="Buildings">{s.buildings.length ? `${s.buildings.length}${poor ? ` (${poor} poor/critical)` : ''}` : <span className="text-slate-400">Not recorded</span>}</Row>
            <Row label="Classrooms">{s.buildings.length ? classrooms : <span className="text-slate-400">Not recorded</span>}</Row>
            <Row label="Water">{facText('WATER')}</Row>
            <Row label="Toilets">{facText('TOILETS')}</Row>
            <Row label="Electricity:">{facText('ELECTRICITY')}</Row>
            <Row label="Internet">{facText('INTERNET')}</Row>
          </dl></Card>
        </div>
        <Card bodyClass="px-5 py-5">
          {!s.enrollments.length ? <Empty title="No enrollment records yet" /> : (
            <table className="tbl"><thead><tr>{['Academic Year', 'Male Students', 'Female Students', 'Teachers', 'Total'].map((x, i) => <th key={x} className={`th !text-[13px] !font-normal !text-brand-600 ${i === 4 ? 'text-right' : ''}`}>{x}</th>)}</tr></thead>
              <tbody>{s.enrollments.map((e) => <tr key={e.id}>{[e.academic_year.replace('-', ' / '), fmtNum(e.male_students), fmtNum(e.female_students), fmtNum(e.teachers), fmtNum(e.total_students)].map((v, i) => <td key={i} className={`td !text-[13px] !font-normal text-slate-600 ${i === 4 ? 'text-right !font-semibold !text-ink' : ''}`}>{v}</td>)}</tr>)}</tbody></table>
          )}
        </Card>
      </>)}

      {tab === 'buildings' && <Card title="Buildings" action={addBtn('BUILDING', 'Add building')} bodyClass="px-5 pb-5 pt-3">
        <Table rows={s.buildings} actions={rowActions('BUILDING')} cols={[['name', 'Building'], ['building_type_display', 'Type'], ['classrooms', 'Classrooms'], ['year_built', 'Year Built'],
          ['condition', 'Condition', (r) => <Badge value={r.condition}>{r.condition_display}</Badge>], ['maintenance_status_display', 'Maintenance'], ['last_inspection_date', 'Inspected']]} />
      </Card>}

      {tab === 'facilities' && <Card title="Facilities" action={addBtn('FACILITY', 'Add facility')} bodyClass="px-5 pb-5 pt-3">
        <Table rows={s.facilities} actions={rowActions('FACILITY')} cols={[['facility_type_display', 'Facility'], ['is_available', 'Available', (r) => (r.is_available ? 'Yes' : <Badge value="NO">No</Badge>)],
          ['quantity', 'Quantity'], ['condition', 'Condition', (r) => <Badge value={r.condition}>{r.condition_display}</Badge>], ['notes', 'Notes']]} />
      </Card>}

      {tab === 'enrollment' && <Card title="Enrollment" action={addBtn('ENROLLMENT', 'Add enrollment record')} bodyClass="px-5 pb-5 pt-3">
        <Table rows={s.enrollments} actions={rowActions('ENROLLMENT')} cols={[['academic_year', 'Academic Year'], ['male_students', 'Male', (r) => fmtNum(r.male_students)], ['female_students', 'Female', (r) => fmtNum(r.female_students)],
          ['total_students', 'Total', (r) => <b>{fmtNum(r.total_students)}</b>], ['students_with_disability', 'With disability'], ['teachers', 'Teachers']]} />
      </Card>}

      {tab === 'contacts' && <Card title="Contacts" action={addBtn('CONTACT', 'Add contact')} bodyClass="px-5 pb-5 pt-3">
        <Table rows={s.contacts} actions={rowActions('CONTACT')} cols={[['full_name', 'Name', (r) => <>{r.full_name}{r.is_primary && <Badge value="INFO" className="ml-2">Primary</Badge>}</>], ['role_display', 'Role'], ['phone', 'Phone'], ['email', 'Email']]} />
      </Card>}

      {tab === 'location' && <Card title="Location" subtitle={s.latitude ? `${Number(s.latitude).toFixed(5)}, ${Number(s.longitude).toFixed(5)} · ${s.district_name}, ${s.region_name}` : 'No GPS coordinates recorded'}>
        {s.latitude ? (<>
          <iframe title="School location map" className="h-[380px] w-full rounded-xl border border-line"
            src={`https://www.openstreetmap.org/export/embed.html?bbox=${Number(s.longitude) - 0.01},${Number(s.latitude) - 0.007},${Number(s.longitude) + 0.01},${Number(s.latitude) + 0.007}&layer=mapnik&marker=${s.latitude},${s.longitude}`} />
          <a className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-brand-600 hover:underline" target="_blank" rel="noreferrer"
            href={`https://www.openstreetmap.org/?mlat=${s.latitude}&mlon=${s.longitude}#map=16/${s.latitude}/${s.longitude}`}>Open larger map <ExternalLink className="h-3.5 w-3.5" /></a>
        </>) : <Empty title="No GPS coordinates recorded">{propose && 'Use “Propose change” to add latitude and longitude.'}</Empty>}
      </Card>}

      {tab === 'history' && <Card title="Approval history" bodyClass="px-5 pb-5 pt-3">
        {!hist?.length ? <Empty icon={History} /> : <Table rows={hist} cols={[['reference', 'Ref', (r) => <Link className="text-brand-600 hover:underline" to={`/approvals/${r.id}`}>{r.reference}</Link>],
          ['title', 'Change'], ['status', 'Status', (r) => <StatusBadge status={r.status} />], ['created_by', 'By'], ['created_at', 'Created', (r) => fmtDate(r.created_at)], ['decision_comment', 'Comment']]} />}
      </Card>}

      {modal && <ChangeRequestModal open onClose={() => setModal(null)} school={s} {...modal} onDone={() => { reload(); reloadHist() }} />}
    </div>
  )
}

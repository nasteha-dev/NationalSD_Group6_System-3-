import { useSearchParams } from 'react-router-dom'
import { useApi } from '../api/hooks'
import { useLang } from '../context/LangContext'
import AuditLog from './AuditLog'
import UsersAccounts from './Users'

const ACCESS = { ADMIN: 'All settings', MINISTRY: 'National review', REGIONAL: 'Assigned region', DATA_ENTRY: 'Draft records' }
const ENTITIES = [['SCHOOL', 'Permanent code • profile • contacts • GPS', 'total_schools'], ['BUILDING', 'Classrooms • condition', 'buildings'],
  ['FACILITY', 'Water • toilets • power'], ['ENROLLMENT', 'Academic-year student totals', 'total_students'], ['APPROVAL REQUEST', 'Submitted and reviewed changes', 'pending_approvals']]

function Overview() {
  const { data: roles } = useApi('/roles/')
  const { data: dash } = useApi('/dashboard/')
  const k = dash?.kpis || {}
  return (
    <div>
      <h2 className="page-title !text-[30px]">Administration, Security &amp; Data Structure</h2>
      <p className="mt-3 mb-10 text-[16px] text-slate-500">System controls support secure access, reliable records and traceable changes</p>
      <div className="grid gap-8 xl:grid-cols-3">
        <div className="card rounded-[28px] px-6 py-7">
          <h3 className="text-[16px] font-semibold text-slate-900">User &amp; role management</h3>
          <div className="mt-12 grid grid-cols-[1.2fr_1fr] rounded-xl bg-brand-50 px-7 py-5 text-[16px] text-brand-600"><span>User / role</span><span>Access</span></div>
          <ul className="mt-6 space-y-9 px-7 text-[16px] text-slate-900">
            {(roles || []).map((r) => <li key={r.id} className="grid grid-cols-[1.2fr_1fr]"><span>{r.name} <span className="text-xs text-slate-400">({r.user_count})</span></span><span>{ACCESS[r.code]}</span></li>)}
          </ul>
          <h4 className="mt-16 px-7 text-[20px] font-semibold text-ink">Security controls</h4>
          <ul className="mt-5 space-y-5 px-7 text-[16px] text-slate-900">
            {['Role-based permissions', 'Regional data boundaries', 'Approval history / audit log', 'Secure authentication (lock after 3 failed attempts)'].map((x) => <li key={x}>• {x}</li>)}
          </ul>
        </div>
        <div className="card rounded-[28px] px-6 py-7">
          <h3 className="text-[16px] font-semibold text-slate-900">Core data entities</h3>
          <div className="mt-12 space-y-8 px-1">
            {ENTITIES.map(([n, d, key]) => (
              <div key={n} className="rounded-xl border border-[#c9d1e1] bg-page px-6 py-4">
                <div className="flex items-baseline justify-between"><p className="text-[18px] font-semibold text-ink">{n}</p>{key && k[key] !== undefined && <span className="text-sm font-semibold text-brand-600">{Number(k[key]).toLocaleString()}</span>}</div>
                <p className="mt-2 text-[13px] text-slate-500">{d}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="card rounded-[28px] px-6 py-7">
          <h3 className="text-[16px] font-semibold text-slate-900">Three-tier architecture</h3>
          <div className="mt-20 space-y-12 px-4">
            {[['PRESENTATION LAYER', 'Bilingual web UI • forms • dashboard • chatbot', 'bg-page'], ['APPLICATION LAYER', 'Django APIs • authentication • approval • reporting • AI', 'bg-[#d8e1f6]'],
              ['DATA LAYER', 'MySQL • schools • locations • facilities • enrollment • audit', 'bg-[#d5f1d6]']].map(([n, d, bg]) => (
              <div key={n} className={`rounded-2xl px-6 py-8 ${bg}`}><p className="text-[16px] font-semibold text-ink">{n}</p><p className="mt-4 text-[13px] text-slate-500">{d}</p></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function UsersPage() {
  const { t } = useLang()
  const [sp, setSp] = useSearchParams()
  const tab = sp.get('tab') || 'accounts'
  const tabs = [['accounts', 'User accounts'], ['security', 'Roles, security & data'], ['audit', t('audit')]]
  return (
    <div>
      <h1 className="page-title mb-6">{t('users')}</h1>
      <div className="mb-8 flex flex-wrap gap-3">
        {tabs.map(([k, l]) => <button key={k} onClick={() => setSp(k === 'accounts' ? {} : { tab: k })} className={`rounded-full px-5 py-2 text-sm font-medium ${tab === k ? 'bg-brand-600 text-white' : 'bg-brand-50 text-brand-700 hover:bg-brand-100'}`}>{l}</button>)}
      </div>
      {tab === 'accounts' && <UsersAccounts />}
      {tab === 'security' && <Overview />}
      {tab === 'audit' && <AuditLog />}
    </div>
  )
}

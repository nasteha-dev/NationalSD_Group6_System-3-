import { useState } from 'react'
import { Search, ScrollText } from 'lucide-react'
import { useApi } from '../api/hooks'
import { Badge, Card, Empty, ErrorBox, Input, Pagination, Select, Spinner, fmtDate } from '../components/ui'

const ACTIONS = ['LOGIN', 'LOGIN_FAILED', 'ACCOUNT_LOCKED', 'ACCOUNT_UNLOCKED', 'LOGOUT', 'REQUEST_CREATED', 'REQUEST_SUBMITTED', 'REQUEST_VERIFIED', 'REQUEST_APPROVED',
  'REQUEST_RETURNED', 'REQUEST_REJECTED', 'REQUEST_CANCELLED', 'USER_CREATED', 'USER_UPDATED', 'USER_DEACTIVATED', 'REPORT_EXPORTED', 'CHAT_QUERY', 'PASSWORD_CHANGED']
const tone = (a) => (a.includes('FAIL') || a.includes('LOCKED') || a.includes('REJECT') ? 'CRITICAL' : a.includes('APPROVED') ? 'APPROVED' : a.includes('RETURN') ? 'RETURNED' : 'DRAFT')

export default function AuditLog() {
  const [f, setF] = useState({ search: '', action: '', created_at__date__gte: '', created_at__date__lte: '' })
  const [page, setPage] = useState(1)
  const { data, loading, error, reload } = useApi('/audit-logs/', { ...f, page, page_size: 20 })
  const set = (k, v) => { setF({ ...f, [k]: v }); setPage(1) }
  return (
    <div>
      <p className="mb-4 text-sm text-slate-500">Every important action: sign-ins, approvals, exports, user changes and AI questions.</p>
      <Card bodyClass="p-4" className="mb-4"><div className="grid gap-3 md:grid-cols-4">
        <div className="relative"><Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" /><input className="input pl-9" placeholder="Search description, user, reference" value={f.search} onChange={(e) => set('search', e.target.value)} /></div>
        <Select value={f.action} onChange={(e) => set('action', e.target.value)} placeholder="All actions" options={ACTIONS.map((a) => ({ value: a, label: a }))} />
        <Input type="date" value={f.created_at__date__gte} onChange={(e) => set('created_at__date__gte', e.target.value)} aria-label="From date" />
        <Input type="date" value={f.created_at__date__lte} onChange={(e) => set('created_at__date__lte', e.target.value)} aria-label="To date" />
      </div></Card>
      <ErrorBox error={error} onRetry={reload} />
      <Card bodyClass="px-5 pb-2 pt-5">
        {loading && !data ? <Spinner /> : !data?.results.length ? <Empty icon={ScrollText} /> : (<>
          <div className="overflow-x-auto"><table className="tbl min-w-[860px]">
            <thead><tr>{['Time', 'User', 'Action', 'Description', 'Entity', 'IP'].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{data.results.map((l) => (
              <tr key={l.id} className="hover:bg-slate-50"><td className="td whitespace-nowrap text-xs text-slate-500">{fmtDate(l.created_at)}</td><td className="td">{l.username || '—'}</td>
                <td className="td"><Badge value={tone(l.action)}>{l.action}</Badge></td><td className="td">{l.description}</td>
                <td className="td text-xs text-slate-500">{l.entity_type} {l.entity_id}</td><td className="td text-xs text-slate-500">{l.ip_address || '—'}</td></tr>))}</tbody>
          </table></div>
          <Pagination page={page} count={data.count} pageSize={20} onPage={setPage} />
        </>)}
      </Card>
    </div>
  )
}

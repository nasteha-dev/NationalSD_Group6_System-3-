import { Fragment, useEffect, useRef, useState } from 'react'
import { Database, Send } from 'lucide-react'
import { api, errorText } from '../api/client'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { Spinner, fmtNum } from './ui'

export const SUGGEST = {
  en: ['How many schools are registered nationally?', 'Which region has the highest number of schools?', 'How many students are enrolled in Somalia?',
    'How many schools are awaiting approval?', 'Which schools have poor building conditions?', 'Show me the number of public and private schools.',
    'Give me a summary of school enrollment by region.', 'How does the approval workflow work?'],
  so: ['Imisa dugsi ayaa dalka ka diiwaan gashan?', 'Gobolkee ayaa ugu badan dugsiyada?', 'Imisa arday ayaa dhigta Banaadir?', 'Imisa codsi ayaa sugaya ansixin?',
    'Dugsiyadee ayaa leh dhismayaal xaalad xun?', 'Sidee buu u shaqeeyaa habka ansixinta?'],
}

// tiny, safe markdown: **bold**, *italic*, "- " lists (no HTML injection)
function inline(text) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((p, i) =>
    p.startsWith('**') ? <strong key={i} className="text-ink">{p.slice(2, -2)}</strong> : p.startsWith('*') && p.length > 2 ? <em key={i}>{p.slice(1, -1)}</em> : <Fragment key={i}>{p}</Fragment>)
}
function Markdown({ text }) {
  const blocks = []
  let list = null
  text.split('\n').forEach((line, i) => {
    if (/^\s*[-•]\s+/.test(line)) { list ??= []; list.push(<li key={i}>{inline(line.replace(/^\s*[-•]\s+/, ''))}</li>) }
    else { if (list) { blocks.push(<ul key={`u${i}`}>{list}</ul>); list = null } if (line.trim()) blocks.push(<p key={i}>{inline(line)}</p>) }
  })
  if (list) blocks.push(<ul key="ul-end">{list}</ul>)
  return <div className="chat-md text-[15px] leading-relaxed text-slate-800">{blocks}</div>
}

function Display({ d }) {
  if (d.type === 'stats') return (
    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
      {d.items.map((x, i) => <div key={i} className="rounded-lg bg-white p-2.5"><p className="text-[11px] text-slate-500">{x.label}</p><p className="text-lg font-bold text-ink">{fmtNum(x.value)}</p>{x.hint && <p className="truncate text-[11px] text-slate-400">{x.hint}</p>}</div>)}
    </div>
  )
  if (d.type === 'table' && d.rows?.length) return (
    <div className="mt-3 max-h-72 overflow-auto rounded-lg bg-white">
      <p className="sticky top-0 bg-white px-3 py-2 text-xs font-semibold text-ink">{d.title}</p>
      <table className="w-full text-xs"><thead><tr>{d.columns.map(([k, l]) => <th key={k} className="bg-brand-50 px-3 py-1.5 text-left font-semibold text-ink">{l}</th>)}</tr></thead>
        <tbody>{d.rows.slice(0, 30).map((r, i) => <tr key={i}>{d.columns.map(([k]) => <td key={k} className="border-b border-slate-100 px-3 py-1.5">{typeof r[k] === 'number' ? fmtNum(r[k]) : r[k] ?? '—'}</td>)}</tr>)}</tbody></table>
    </div>
  )
  return null
}

/** Chat UI in the design style (grey-blue bubbles, assistant left, user right). Used on Reports and Chatbot pages. */
export default function ChatPanel({ sid, onSession, height = 'h-[520px]', title = 'AI Assistant • Online', showSuggestions = true }) {
  const { t, lang } = useLang()
  const toast = useToast()
  const [msgs, setMsgs] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(false)
  const end = useRef(null)
  const box = useRef(null)
  const local = useRef(sid)

  useEffect(() => {
    if (sid && sid === local.current && msgs.length) return
    local.current = sid
    if (!sid) { setMsgs([]); return }
    setLoading(true)
    api(`/chat/sessions/${sid}/messages/`).then(setMsgs).catch((e) => toast.error(e.message)).finally(() => setLoading(false))
  }, [sid]) // eslint-disable-line
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight }, [msgs, busy])

  const ask = async (q) => {
    const question = (q ?? text).trim()
    if (!question || busy) return
    setText(''); setBusy(true)
    setMsgs((m) => [...m, { id: `tmp${Date.now()}`, role: 'user', content: question }])
    try {
      const d = await api('/chat/sessions/ask/', { method: 'POST', body: { message: question, session_id: local.current } })
      setMsgs((m) => [...m, d.message])
      if (local.current !== d.session_id) { local.current = d.session_id; onSession?.(d.session_id) }
    } catch (e) {
      setMsgs((m) => [...m, { id: `err${Date.now()}`, role: 'assistant', content: `⚠ ${errorText(e)}`, data: {} }])
    } finally { setBusy(false) }
  }

  const bubble = 'rounded-md bg-[#e9eef7] px-5 py-4 shadow-[3px_4px_6px_-2px_rgba(22,46,113,.18)]'
  return (
    <div className="flex flex-col">
      <p className="mb-4 flex items-center gap-2 text-[16px] font-semibold text-slate-900">{title}<span className="h-2 w-2 rounded-full bg-ok" /></p>
      <div ref={box} className={`${height} space-y-6 overflow-y-auto pr-1`}>
        <div className={`${bubble} max-w-[88%] text-[15px]`}>{lang === 'so' ? 'Salaan! Waxaan kaga jawaabaa su’aalaha xogta dugsiyada ee la ansixiyey.' : 'Hello! I can answer questions using authorized school records.'}
          <p className="mt-1 flex items-center gap-1 text-[11px] text-slate-500"><Database className="h-3 w-3" />Approved records only · respects your role and region</p></div>
        {loading && <Spinner />}
        {!loading && !msgs.length && showSuggestions && (
          <div className="flex flex-wrap gap-2">{SUGGEST[lang].map((s) => <button key={s} onClick={() => ask(s)} className="rounded-full border border-line bg-white px-3 py-1.5 text-xs text-slate-700 hover:border-brand-600 hover:text-brand-600">{s}</button>)}</div>
        )}
        {msgs.map((m) => m.role === 'user'
          ? <div key={m.id} className="flex justify-end"><div className={`${bubble} max-w-[70%] whitespace-pre-wrap text-[15px]`}>{m.content}</div></div>
          : <div key={m.id} className={`${bubble} max-w-[88%]`}><Markdown text={m.content} />{(m.data?.displays || []).map((d, i) => <Display key={i} d={d} />)}
            {m.tools_used?.length > 0 && <p className="mt-2 text-[10px] uppercase tracking-wide text-slate-400">Source: {m.tools_used.map((x) => x.tool).join(', ')} · {m.engine}</p>}</div>)}
        {busy && <div className={`${bubble} inline-flex gap-1`}>{[0, 1, 2].map((i) => <span key={i} className="h-2 w-2 animate-bounce rounded-full bg-brand-600" style={{ animationDelay: `${i * 0.15}s` }} />)}</div>}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); ask() }} className="mt-5 flex items-center gap-4">
        <input className="input h-[45px] flex-1" value={text} onChange={(e) => setText(e.target.value)} placeholder={t('askPlaceholder')} maxLength={1000} aria-label={t('askPlaceholder')} />
        <button type="submit" disabled={!text.trim() || busy} className="flex h-[45px] w-[175px] items-center justify-between rounded-md bg-brand-600 px-4 text-[17px] font-semibold text-white hover:bg-brand-700 disabled:opacity-60">{t('send')}<Send className="h-6 w-6" strokeWidth={1.6} /></button>
      </form>
    </div>
  )
}

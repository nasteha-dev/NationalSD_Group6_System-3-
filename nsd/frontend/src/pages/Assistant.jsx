import { useEffect, useState } from 'react'
import { MessageSquarePlus, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import ChatPanel from '../components/ChatPanel'
import { Button } from '../components/ui'

export default function Assistant() {
  const { user } = useAuth()
  const { t } = useLang()
  const [sessions, setSessions] = useState([])
  const [sid, setSid] = useState(null)
  const load = () => api('/chat/sessions/').then(setSessions).catch(() => {})
  useEffect(() => { load() }, [])
  const remove = async (id) => { await api(`/chat/sessions/${id}/`, { method: 'DELETE' }).catch(() => {}); if (id === sid) setSid(null); load() }

  return (
    <div>
      <h1 className="page-title">{t('chatbot')}</h1>
      <p className="mt-3 mb-8 text-[15px] text-slate-500">AI answers are grounded in approved records · {user.region_name ? `${user.region_name} region` : 'national scope'} · English &amp; Soomaali</p>
      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <aside className="card flex flex-col p-3 lg:h-[calc(100vh-260px)]">
          <Button className="w-full" icon={MessageSquarePlus} onClick={() => setSid(null)}>{t('newChat')}</Button>
          <ul className="mt-3 flex-1 overflow-y-auto">
            {sessions.map((s) => (
              <li key={s.id} className={`group flex items-center rounded-lg ${s.id === sid ? 'bg-brand-50' : 'hover:bg-slate-50'}`}>
                <button className="flex-1 truncate px-3 py-2 text-left text-sm" onClick={() => setSid(s.id)} title={s.title}>{s.title}</button>
                <button onClick={() => remove(s.id)} className="mr-1 hidden rounded p-1 text-slate-400 hover:text-red-600 group-hover:block" aria-label="Delete conversation"><Trash2 className="h-3.5 w-3.5" /></button>
              </li>
            ))}
            {!sessions.length && <p className="p-3 text-xs text-slate-400">No conversations yet.</p>}
          </ul>
        </aside>
        <section className="card px-6 py-6 lg:px-8">
          <ChatPanel sid={sid} onSession={(id) => { setSid(id); load() }} height="h-[calc(100vh-430px)] min-h-[320px]" />
        </section>
      </div>
    </div>
  )
}

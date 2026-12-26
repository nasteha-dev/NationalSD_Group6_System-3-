import { createContext, useCallback, useContext, useState } from 'react'
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react'

const ToastCtx = createContext(null)
let nextId = 1

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const dismiss = (id) => setItems((x) => x.filter((i) => i.id !== id))
  const push = useCallback((type, text) => {
    const id = nextId++
    setItems((x) => [...x, { id, type, text }])
    setTimeout(() => dismiss(id), type === 'error' ? 7000 : 4000)
  }, [])
  const toast = { success: (t) => push('success', t), error: (t) => push('error', t), info: (t) => push('info', t) }
  const icon = { success: <CheckCircle2 className="h-5 w-5 text-teal-600" />, error: <AlertTriangle className="h-5 w-5 text-red-600" />, info: <Info className="h-5 w-5 text-navy-500" /> }
  return (
    <ToastCtx.Provider value={toast}>
      {children}
      <div className="fixed right-4 top-4 z-[100] flex w-[22rem] max-w-[calc(100vw-2rem)] flex-col gap-2" role="status" aria-live="polite">
        {items.map((i) => (
          <div key={i.id} className={`card flex items-start gap-3 p-3 pr-2 shadow-lg ${i.type === 'error' ? 'border-red-200' : ''}`}>
            {icon[i.type]}
            <p className="flex-1 text-sm">{i.text}</p>
            <button onClick={() => dismiss(i.id)} className="rounded p-1 text-slate-400 hover:bg-slate-100" aria-label="Dismiss"><X className="h-4 w-4" /></button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}
export const useToast = () => useContext(ToastCtx)

import { useEffect, useState } from 'react'
import { AlertTriangle, ChevronLeft, ChevronRight, Loader2, X } from 'lucide-react'
import { useLang } from '../context/LangContext'

export function Button({ variant = 'primary', size = 'md', loading, icon: Icon, children, className = '', ...p }) {
  const v = {
    primary: 'bg-brand-600 text-white hover:bg-brand-700 shadow-sm',
    soft: 'bg-brand-50 text-brand-700 hover:bg-brand-100',
    navy: 'bg-navy-800 text-white hover:bg-navy-700 shadow-sm',
    secondary: 'bg-white text-slate-700 border border-line hover:bg-slate-50',
    danger: 'bg-red-600 text-white hover:bg-red-700',
    warning: 'bg-amber-500 text-white hover:bg-amber-600',
    ghost: 'text-slate-600 hover:bg-slate-100',
  }[variant]
  const s = { sm: 'px-2.5 py-1.5 text-xs', md: 'px-4 py-2.5 text-sm', lg: 'px-6 py-3 text-base' }[size]
  return (
    <button className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium transition disabled:cursor-not-allowed disabled:opacity-60 ${v} ${s} ${className}`}
      disabled={loading || p.disabled} {...p}>
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : Icon ? <Icon className="h-4 w-4" /> : null}
      {children}
    </button>
  )
}

export function Spinner({ label }) {
  const { t } = useLang()
  return <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500"><Loader2 className="h-5 w-5 animate-spin text-teal-600" />{label || t('loading')}</div>
}

export function Card({ title, subtitle, action, children, className = '', bodyClass = 'p-6 pt-3' }) {
  return (
    <section className={`card ${className}`}>
      {(title || action) && (
        <header className="flex items-center justify-between gap-3 px-6 pt-5 pb-2">
          <div><h3 className="text-[16px] font-semibold text-slate-900">{title}</h3>{subtitle && <p className="mt-0.5 text-[13px] text-slate-500">{subtitle}</p>}</div>
          {action}
        </header>
      )}
      <div className={bodyClass}>{children}</div>
    </section>
  )
}

const BADGE = {
  DRAFT: 'bg-slate-100 text-slate-700', PENDING: 'bg-pending-bg text-pending', REVIEW: 'bg-pending-bg text-pending',
  RETURNED: 'bg-amber-50 text-amber-800 ring-amber-200', REJECTED: 'bg-red-50 text-red-700 ring-red-200',
  APPROVED: 'bg-green-50 text-green-700 ring-1 ring-green-300', CANCELLED: 'bg-slate-100 text-slate-500',
  GOOD: 'bg-green-50 text-green-700', FAIR: 'bg-brand-50 text-brand-700', POOR: 'bg-pending-bg text-pending',
  CRITICAL: 'bg-red-50 text-red-700', NOT_FUNCTIONAL: 'bg-red-50 text-red-700', NO: 'bg-red-100 text-red-600',
  ACTIVE: 'bg-green-50 text-green-700', INACTIVE: 'bg-slate-100 text-slate-600', CLOSED: 'bg-red-50 text-red-700',
  INFO: 'bg-brand-50 text-brand-700',
}
export function Badge({ value, children, className = '' }) {
  return <span className={`inline-flex items-center whitespace-nowrap rounded-full px-3 py-0.5 text-[13px] font-semibold ${BADGE[value] || 'bg-slate-100 text-slate-700'} ${className}`}>{children ?? value}</span>
}
export function StatusBadge({ status }) {
  const { statusLabel } = useLang()
  return <Badge value={status}>{statusLabel(status)}</Badge>
}

export function Field({ label, error, required, hint, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      {label && <span className="label">{label}{required && <span className="text-red-500"> *</span>}</span>}
      {children}
      {error ? <span className="mt-1 block text-xs text-red-600">{error}</span> : hint ? <span className="mt-1 block text-xs text-slate-500">{hint}</span> : null}
    </label>
  )
}
export function Input({ error, className = '', ...p }) {
  return <input className={`input ${error ? 'input-error' : ''} ${className}`} {...p} />
}
export function Select({ error, options = [], placeholder, className = '', ...p }) {
  return (
    <select className={`input ${error ? 'input-error' : ''} ${className}`} {...p}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  )
}
export function Textarea({ error, className = '', ...p }) {
  return <textarea className={`input min-h-[84px] ${error ? 'input-error' : ''} ${className}`} {...p} />
}

export function Modal({ open, onClose, title, children, footer, size = 'md' }) {
  useEffect(() => {
    if (!open) return
    const h = (e) => e.key === 'Escape' && onClose?.()
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [open, onClose])
  if (!open) return null
  const w = { sm: 'max-w-md', md: 'max-w-xl', lg: 'max-w-3xl', xl: 'max-w-5xl' }[size]
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-navy-900/40 p-4 pt-[6vh] backdrop-blur-[1px]" onMouseDown={(e) => e.target === e.currentTarget && onClose?.()}>
      <div className={`card w-full ${w} shadow-2xl`} role="dialog" aria-modal="true" aria-label={title}>
        <header className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
          <h3 className="font-semibold text-navy-800">{title}</h3>
          <button onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100" aria-label="Close"><X className="h-5 w-5" /></button>
        </header>
        <div className="max-h-[70vh] overflow-y-auto p-5">{children}</div>
        {footer && <footer className="flex justify-end gap-2 border-t border-slate-100 px-5 py-3">{footer}</footer>}
      </div>
    </div>
  )
}

/** Confirmation dialog for important actions. requireComment → comment textarea is mandatory. */
export function ConfirmDialog({ open, title, message, confirmLabel = 'Confirm', variant = 'primary', withComment, requireComment, onConfirm, onClose }) {
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  useEffect(() => { if (open) { setComment(''); setErr('') } }, [open])
  const go = async () => {
    if (requireComment && !comment.trim()) { setErr('A reason is required.'); return }
    setBusy(true)
    try { await onConfirm(comment) ; onClose() } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  return (
    <Modal open={open} onClose={onClose} title={title} size="sm"
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button variant={variant} loading={busy} onClick={go}>{confirmLabel}</Button></>}>
      <div className="flex gap-3">
        <AlertTriangle className={`h-5 w-5 shrink-0 ${variant === 'danger' ? 'text-red-600' : 'text-amber-500'}`} />
        <div className="flex-1 space-y-3 text-sm text-slate-700">
          <p>{message}</p>
          {(withComment || requireComment) && (
            <Field label={requireComment ? 'Reason (required)' : 'Comment (optional)'} error={err}>
              <Textarea value={comment} onChange={(e) => setComment(e.target.value)} autoFocus />
            </Field>
          )}
          {err && !(withComment || requireComment) && <p className="text-red-600">{err}</p>}
        </div>
      </div>
    </Modal>
  )
}

export function Pagination({ page, count, pageSize = 10, onPage }) {
  const pages = Math.max(1, Math.ceil(count / pageSize))
  return (
    <div className="flex items-center justify-between px-5 py-3.5 text-sm text-slate-500">
      <span>{count} record{count === 1 ? '' : 's'}</span>
      <div className="flex items-center gap-1 font-semibold text-ink">
        <button className="rounded p-1 disabled:opacity-30" disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page"><ChevronLeft className="h-5 w-5" /></button>
        <span>Page {page} of {pages}</span>
        <button className="rounded p-1 disabled:opacity-30" disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label="Next page"><ChevronRight className="h-5 w-5" /></button>
      </div>
    </div>
  )
}

export function Empty({ icon: Icon, title, children }) {
  const { t } = useLang()
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      {Icon && <Icon className="h-8 w-8 text-slate-300" />}
      <p className="font-medium text-slate-600">{title || t('noData')}</p>
      {children && <div className="text-sm text-slate-500">{children}</div>}
    </div>
  )
}

export function ErrorBox({ error, onRetry }) {
  if (!error) return null
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
      <span>{error.message || String(error)}</span>
      {onRetry && <Button size="sm" variant="secondary" onClick={onRetry}>Retry</Button>}
    </div>
  )
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div><h1 className="page-title">{title}</h1>{subtitle && <p className="mt-2 text-[15px] text-slate-500">{subtitle}</p>}</div>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  )
}

export const fmtNum = (n) => (n === null || n === undefined || n === '' ? '—' : Number(n).toLocaleString('en-US'))
export const fmtDate = (d, time = true) => {
  if (!d) return '—'
  const x = new Date(d)
  return time ? x.toLocaleString('en-GB', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
    : x.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
}

/** KPI card from the design: optional coloured icon square, label, big number, small coloured note */
export function StatCard({ icon: Icon, tone = 'blue', label, value, note, noteTone = 'green', onClick }) {
  const tones = { blue: 'bg-brand-50 text-brand-600', green: 'bg-green-100 text-green-600', orange: 'bg-orange-100 text-orange-500', navy: 'bg-navy-50 text-navy-800' }
  const notes = { green: 'text-ok', gray: 'text-slate-500', orange: 'text-pending' }
  const Tag = onClick ? 'button' : 'div'
  return (
    <Tag onClick={onClick} className={`card flex w-full items-start gap-4 p-6 text-left ${onClick ? 'transition hover:-translate-y-0.5 hover:shadow-lg' : ''}`}>
      {Icon && <div className={`mt-1 flex h-14 w-14 shrink-0 items-center justify-center rounded-xl ${tones[tone]}`}><Icon className="h-7 w-7" /></div>}
      <div className="min-w-0">
        <p className="text-[16px] font-medium text-slate-500">{label}</p>
        <p className="font-display mt-1 text-[32px] font-bold leading-tight text-ink">{value}</p>
        {note && <p className={`mt-1 text-[13px] font-medium ${notes[noteTone]}`}>{note}</p>}
      </div>
    </Tag>
  )
}

/** Search box styled like the design (icon inside a rounded field) */
export function SearchBox({ value, onChange, placeholder, className = '' }) {
  return (
    <div className={`relative ${className}`}>
      <svg className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
      <input className="input h-12 pl-12" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder} />
    </div>
  )
}

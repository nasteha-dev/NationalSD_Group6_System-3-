
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, PlusCircle, School as SchoolIcon } from 'lucide-react'
import { useApi, useLookups } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { Button, Empty, ErrorBox, Pagination, Select, Spinner } from '../components/ui'
import SchoolForm from './SchoolForm'

const TYPE_SHORT = {
  COMBINED: 'Primary & Secondary',
  PRIMARY: 'Primary',
  SECONDARY: 'Secondary',
  ECE: 'Kindergarten',
  TVET: 'Technical / TVET'
}

/** Photo of the school, or a clean placeholder when no photo was uploaded. */
export function SchoolPhoto({ school, className = '' }) {
  if (school.photo) {
    return (
      <img
        src={school.photo}
        alt={school.name}
        className={`object-cover ${className}`}
        loading="lazy"
      />
    )
  }

  const initials = school.name
    .split(/\s+/)
    .filter((w) => /^[A-Za-z0-9]/.test(w))
    .slice(0, 2)
    .map((w) => w[0])
    .join('')
    .toUpperCase()

  return (
    <div className={`flex items-center justify-center bg-gradient-to-br from-navy-800 to-brand-600 ${className}`}>
      <span className="font-display text-4xl font-bold text-white/90">
        {initials}
      </span>
    </div>
  )
}

export default function Schools() {
  const { user, can } = useAuth()
  const { t } = useLang()
  const { regions, choices } = useLookups()
  const [sp, setSp] = useSearchParams()
  const [showAddSchool, setShowAddSchool] = useState(false)

  const f = Object.fromEntries(sp.entries())
  const [q, setQ] = useState(f.search || '')
  const page = Number(f.page || 1)

  const set = (k, v) => {
    const n = { ...f, [k]: v, page: k === 'page' ? v : 1 }

    Object.keys(n).forEach((x) => {
      if (n[x] === '' || n[x] === undefined) delete n[x]
    })

    setSp(n)
  }

  useEffect(() => {
    setQ(f.search || '')
  }, [f.search])

  useEffect(() => {
    const id = setTimeout(() => {
      if (q !== (f.search || '')) set('search', q)
    }, 350)

    return () => clearTimeout(id)
  }, [q]) // eslint-disable-line

  const { data, loading, error, reload } = useApi('/schools/', {
    ...f,
    page,
    page_size: 12,
    ordering: f.ordering || 'code'
  })

  return (
    <div>
      <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{t('schoolsDirectory')}</h1>
          <p className="mt-5 text-[16px] text-slate-500">
            {t('browseApproved')}
            {user.region_name ? ` — ${user.region_name}` : ''}
          </p>
        </div>

        {can('school.propose') && (
          <Button
            icon={PlusCircle}
            onClick={() => setShowAddSchool(true)}
          >
            {t('registerSchool')}
          </Button>
        )}
      </div>

      <div className="mb-7 grid gap-6 md:grid-cols-[1.5fr_1fr_1fr]">
        <label>
          <span className="mb-3 block text-[16px] font-semibold text-slate-900">
            Search schools
          </span>
          <input
            className="input h-[34px] text-[12.5px]"
            placeholder="Search by name or school code"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label>
          <span className="mb-3 block text-[16px] font-semibold text-slate-900">
            {t('region')}
          </span>

          {user.region ? (
            <input
              className="input h-[34px] text-[12.5px]"
              value={user.region_name}
              disabled
            />
          ) : (
            <Select
              className="h-[34px] !py-1 text-[12.5px]"
              value={f.region || ''}
              onChange={(e) => set('region', e.target.value)}
              placeholder={t('allRegions')}
              options={regions.map((r) => ({
                value: r.id,
                label: r.name
              }))}
            />
          )}
        </label>

        <label>
          <span className="mb-3 block text-[16px] font-semibold text-slate-900">
            {t('status')}
          </span>
          <Select
            className="h-[34px] !py-1 text-[12.5px]"
            value={f.status || ''}
            onChange={(e) => set('status', e.target.value)}
            placeholder="Approved (all)"
            options={(choices.status || []).map((c) => ({
              value: c.value,
              label: `Approved · ${c.label}`
            }))}
          />
        </label>
      </div>

      <div className="-mt-3 mb-6 flex flex-wrap gap-2">
        {[
          { k: '', l: 'All types' },
          ...Object.entries(TYPE_SHORT).map(([k, l]) => ({ k, l }))
        ].map((x) => (
          <button
            key={x.k}
            type="button"
            onClick={() => set('school_type', x.k)}
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              (f.school_type || '') === x.k
                ? 'bg-brand-600 text-white'
                : 'bg-brand-50 text-brand-700 hover:bg-brand-100'
            }`}
          >
            {x.l}
          </button>
        ))}
      </div>

      <ErrorBox error={error} onRetry={reload} />

      {loading && !data ? (
        <Spinner />
      ) : !data?.results.length ? (
        <div className="card">
          <Empty icon={SchoolIcon} />
        </div>
      ) : (
        <>
          <div className={`grid gap-7 sm:grid-cols-2 xl:grid-cols-3 ${loading ? 'opacity-60' : ''}`}>
            {data.results.map((s) => (
              <Link
                key={s.id}
                to={`/schools/${s.id}`}
                className="group overflow-hidden rounded-xl border border-line bg-white shadow-[0_6px_20px_-14px_rgba(22,46,113,.3)] transition hover:-translate-y-0.5 hover:shadow-lg"
              >
                <SchoolPhoto
                  school={s}
                  className="h-[175px] w-full rounded-b-xl"
                />

                <div className="px-2 pt-4 pb-3">
                  <p className="text-[14.5px] font-semibold text-ink">
                    {s.name}
                  </p>

                  <p className="mt-2 text-[12.5px] text-slate-500">
                    {s.code}
                  </p>

                  <p className="mt-1 text-[12.5px] text-slate-500">
                    {[
                      s.village && s.village !== s.district_name ? s.village : null,
                      s.district_name,
                      s.region_name
                    ].filter(Boolean).join(', ')}
                  </p>

                  <div className="mt-3 flex items-center justify-between">
                    <span className="rounded-full bg-brand-50 px-4 py-1.5 text-[10px] font-semibold text-brand-700">
                      {TYPE_SHORT[s.school_type] || s.school_type_display}
                    </span>

                    <span className="inline-flex items-center gap-1 text-[10px] font-medium text-brand-600 group-hover:underline">
                      {t('viewDetails')}
                      <ArrowRight className="h-3 w-3" />
                    </span>
                  </div>

                  {(s.open_requests > 0 || s.status !== 'ACTIVE') && (
                    <p className="mt-2 text-[11px] font-medium text-pending">
                      {s.status !== 'ACTIVE' ? `${s.status.toLowerCase()} · ` : ''}
                      {s.open_requests > 0 ? `${s.open_requests} pending change(s)` : ''}
                    </p>
                  )}
                </div>
              </Link>
            ))}
          </div>

          <div className="card mt-6">
            <Pagination
              page={page}
              count={data.count}
              pageSize={12}
              onPage={(p) => set('page', p)}
            />
          </div>
        </>
      )}

      {showAddSchool && (
        <SchoolForm
          modal
          onClose={() => setShowAddSchool(false)}
          onSaved={() => {
            setShowAddSchool(false)
            reload()
          }}
        />
      )}
    </div>
  )
}

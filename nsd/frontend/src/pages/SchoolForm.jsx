
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, Check, Plus, Trash2, X } from 'lucide-react'
import { api, errorText, fieldErrors } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { useToast } from '../context/ToastContext'
import { DEFAULTS, EntityFields, PhotoPicker, SPECS, cleanValues, uploadPhoto } from '../components/EntityForms'
import { Badge, Button, Card, ConfirmDialog, PageHeader, Spinner, StatusBadge } from '../components/ui'

const SECTIONS = [
  ['school', 'School profile'],
  ['contacts', 'Contacts'],
  ['buildings', 'Buildings'],
  ['facilities', 'Facilities'],
  ['enrollments', 'Enrollment']
]

const LIST_SPEC = {
  contacts: 'contact',
  buildings: 'building',
  facilities: 'facility',
  enrollments: 'enrollment'
}

const TYPE_SPEC = {
  SCHOOL_UPDATE: 'school',
  CONTACT: 'contact',
  BUILDING: 'building',
  FACILITY: 'facility',
  ENROLLMENT: 'enrollment'
}

function requiredMissing(spec, v, prefix) {
  const e = {}

  SPECS[spec].forEach((f) => {
    if (f.req && (v[f.k] === '' || v[f.k] === null || v[f.k] === undefined)) {
      e[`${prefix}${f.k}`] = 'This field is required.'
    }
  })

  return e
}

function WorkflowCard({ status = 'DRAFT', dup }) {
  const stages = [
    ['01', 'DRAFT', 'Regional user enters school information', 'bg-navy-800'],
    ['02', 'PENDING', 'Submission is sent for review', 'bg-brand-600'],
    ['03', 'REVIEW', 'Ministry Officer checks the changes', 'bg-pending'],
    ['04', 'APPROVED', 'Official school record is updated', 'bg-[#3cc35a]']
  ]

  const cur = {
    DRAFT: 0,
    RETURNED: 0,
    PENDING: 1,
    REVIEW: 2,
    APPROVED: 3
  }[status] ?? 0

  return (
    <div className="card flex flex-col rounded-[28px] px-8 py-10 lg:px-14">
      <h2 className="text-[22px] font-semibold text-slate-900">
        Review and approval workflow
      </h2>

      <ol className="mt-12 space-y-0">
        {stages.map(([n, name, desc, color], i) => (
          <li key={n} className="relative flex gap-10 pb-14 last:pb-0">
            {i < 3 && (
              <span className="absolute left-[37px] top-[74px] h-[60px] w-[3px] bg-slate-300" />
            )}

            <span className={`flex h-[75px] w-[75px] shrink-0 items-center justify-center rounded-full font-display text-[26px] font-semibold text-white ${color} ${i === cur ? 'ring-4 ring-offset-2 ring-brand-200' : ''}`}>
              {n}
            </span>

            <div className="pt-3">
              <p className="text-[26px] font-semibold tracking-wide text-ink">
                {name}
              </p>
              <p className="mt-1 text-[14px] text-slate-500">
                {desc}
              </p>
            </div>
          </li>
        ))}
      </ol>

      {dup && (dup.blocking.length > 0 || dup.warnings.length > 0) && (
        <div className={`mt-8 rounded-2xl border p-4 text-sm ${dup.blocking.length ? 'border-red-200 bg-red-50 text-red-800' : 'border-amber-200 bg-amber-50 text-amber-800'}`}>
          <p className="mb-1 flex items-center gap-2 font-semibold">
            <AlertTriangle className="h-4 w-4" />
            {dup.blocking.length
              ? 'Possible duplicate — this registration will be blocked'
              : 'Please check for duplicates'}
          </p>

          <ul className="list-disc pl-5">
            {[...dup.blocking, ...dup.warnings].map((d, i) => (
              <li key={i}>
                <b>{d.code}</b> {d.name} — {d.reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-auto self-end pt-10">
        <div className="w-[300px] rounded-2xl border border-orange-200 bg-orange-50/60 px-8 py-6">
          <p className="text-[16px] font-medium text-pending">
            RETURN / REJECT
          </p>
          <p className="mt-4 text-[13px] text-slate-900">
            The reviewer can request corrections or reject a submission with a reason.
          </p>
          <p className="mt-4 text-[12px] font-semibold text-red-600">
            Pending changes never overwrite official school data.
          </p>
        </div>
      </div>
    </div>
  )
}

export default function SchoolForm({ modal = false, onClose, onSaved }) {
  const { id } = useParams()
  const { user } = useAuth()
  const { t } = useLang()
  const toast = useToast()
  const nav = useNavigate()

  const [sec, setSec] = useState('school')
  const [req, setReq] = useState(null)

  const [form, setForm] = useState({
    school: { ...DEFAULTS.school, region: user.region || '' },
    contacts: [{ ...DEFAULTS.contact, is_primary: true }],
    buildings: [],
    facilities: [],
    enrollments: []
  })

  const [single, setSingle] = useState(null)
  const [photo, setPhoto] = useState(null)
  const [errors, setErrors] = useState({})
  const [dup, setDup] = useState(null)
  const [busy, setBusy] = useState('')
  const [confirm, setConfirm] = useState(false)
  const [loading, setLoading] = useState(!!id)

  useEffect(() => {
    if (!id) return

    api(`/requests/${id}/`)
      .then((r) => {
        setReq(r)

        if (r.request_type === 'NEW_SCHOOL') {
          setForm({
            contacts: [],
            buildings: [],
            facilities: [],
            enrollments: [],
            ...r.payload
          })
        } else {
          setSingle(r.payload)
        }
      })
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false))
  }, [id]) // eslint-disable-line

  const s = form.school

  useEffect(() => {
    if (!s.name || s.name.length < 3 || !s.district) {
      setDup(null)
      return
    }

    const h = setTimeout(() => {
      api('/schools/check-duplicate/', {
        method: 'POST',
        body: {
          name: s.name,
          district: s.district,
          email: s.email,
          phone: s.phone
        }
      })
        .then(setDup)
        .catch(() => {})
    }, 500)

    return () => clearTimeout(h)
  }, [s.name, s.district, s.email, s.phone])

  if (loading) return <Spinner />

  if (req && !req.allowed_actions.includes('edit')) {
    return (
      <Card>
        <p className="text-sm">
          This request can no longer be edited (status: <StatusBadge status={req.status} />).
        </p>
      </Card>
    )
  }

  const setList = (k, list) => {
    setForm({ ...form, [k]: list })
  }

  const validate = () => {
    let e = requiredMissing('school', form.school, 'school.')

    Object.keys(LIST_SPEC).forEach((k) => {
      form[k].forEach((row, n) => {
        Object.assign(
          e,
          requiredMissing(LIST_SPEC[k], row, `${k}.${n}.`)
        )
      })
    })

    if (!form.contacts.length && !form.school.phone && !form.school.email) {
      e.contacts = 'Add a contact phone/email or at least one contact person.'
    }

    setErrors(e)

    const first = Object.keys(e)[0]

    if (first) {
      setSec(SECTIONS.find(([k]) => first.startsWith(k))?.[0] || 'school')
    }

    return !first
  }

  const payload = () => ({
    school: cleanValues(form.school),
    ...Object.fromEntries(
      Object.keys(LIST_SPEC).map((k) => [
        k,
        form[k].map(cleanValues)
      ])
    )
  })

  const save = async (submit) => {
    if (!validate()) {
      toast.error('Please complete the required fields.')
      return
    }

    setBusy(submit ? 'submit' : 'draft')

    try {
      const withPhoto = !!photo

      let r = id
        ? await api(`/requests/${id}/`, {
            method: 'PATCH',
            body: {
              payload: payload(),
              submit: submit && !withPhoto
            }
          })
        : await api('/requests/', {
            method: 'POST',
            body: {
              request_type: 'NEW_SCHOOL',
              action: 'CREATE',
              payload: payload(),
              submit: submit && !withPhoto
            }
          })

      if (withPhoto) {
        r = await uploadPhoto(r.id, photo)

        if (submit) {
          r = await api(`/requests/${r.id}/submit/`, {
            method: 'POST'
          })
        }
      }

      toast.success(
        submit
          ? `${r.reference} submitted for approval.`
          : `${r.reference} saved as draft.`
      )

      if (modal) {
        onSaved?.(r)
        onClose?.()
      } else {
        nav(`/approvals/${r.id}`)
      }
    } catch (e) {
      const fe = fieldErrors(e)
      setErrors(fe)

      const first = Object.keys(fe)[0] || ''
      const hit = SECTIONS.find(([k]) => first.startsWith(k))

      if (hit) setSec(hit[0])

      toast.error(errorText(e))
    } finally {
      setBusy('')
    }
  }

  // Editing a single-record change request
  if (single) {
    const saveSingle = async (submit) => {
      setBusy(submit ? 'submit' : 'draft')

      try {
        let r = await api(`/requests/${id}/`, {
          method: 'PATCH',
          body: {
            payload: cleanValues(single),
            submit: submit && !photo
          }
        })

        if (photo) {
          r = await uploadPhoto(r.id, photo)

          if (submit) {
            r = await api(`/requests/${r.id}/submit/`, {
              method: 'POST'
            })
          }
        }

        toast.success(
          submit ? 'Submitted for approval.' : 'Draft updated.'
        )

        nav(`/approvals/${r.id}`)
      } catch (e) {
        setErrors(fieldErrors(e))
        toast.error(errorText(e))
      } finally {
        setBusy('')
      }
    }

    return (
      <div className="max-w-4xl">
        <Link
          to={`/approvals/${id}`}
          className="mb-3 inline-flex items-center gap-1 text-sm text-slate-500"
        >
          <ArrowLeft className="h-4 w-4" />
          {req.reference}
        </Link>

        <PageHeader
          title={`Edit request ${req.reference}`}
          subtitle={req.title}
        />

        {req.status === 'RETURNED' && <ReturnNote req={req} />}

        <Card>
          {req.action === 'DELETE' ? (
            <p className="text-sm">
              This is a removal request — nothing to edit. You can resubmit it.
            </p>
          ) : (
            <EntityFields
              spec={TYPE_SPEC[req.request_type]}
              values={single}
              onChange={setSingle}
              errors={errors}
              lockRegion={!!user.region}
            />
          )}

          {req.request_type === 'SCHOOL_UPDATE' && (
            <div className="mt-5">
              <PhotoPicker
                file={photo}
                current={req.photo}
                onChange={setPhoto}
              />
            </div>
          )}

          <div className="mt-6 flex justify-end gap-2">
            <Button
              variant="soft"
              loading={busy === 'draft'}
              onClick={() => saveSingle(false)}
            >
              {t('saveDraft')}
            </Button>

            <Button
              loading={busy === 'submit'}
              onClick={() => saveSingle(true)}
            >
              {t('submit')}
            </Button>
          </div>
        </Card>
      </div>
    )
  }

  const counts = Object.fromEntries(
    Object.keys(LIST_SPEC).map((k) => [k, form[k].length])
  )

  return (
    <div
      className={
        modal
          ? 'fixed inset-0 z-[100] overflow-y-auto bg-slate-950/60 p-3 sm:p-6'
          : ''
      }
    >
      <div
        className={
          modal
            ? 'relative mx-auto my-4 max-w-7xl rounded-2xl bg-slate-50 p-4 shadow-2xl sm:my-8 sm:p-6'
            : ''
        }
      >
        {modal && (
          <div className="mb-6 flex items-center justify-between border-b border-slate-200 pb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">
                Register New School
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Complete all school registration details.
              </p>
            </div>

            <button
              type="button"
              onClick={onClose}
              className="rounded-full p-2 text-slate-500 transition hover:bg-red-50 hover:text-red-600"
              aria-label="Close registration form"
            >
              <X className="h-6 w-6" />
            </button>
          </div>
        )}

        <h1 className="page-title mb-8">
          {id
            ? `Edit registration ${req.reference}`
            : 'School Registration & Approval Workflow'}
        </h1>

        {req?.status === 'RETURNED' && <ReturnNote req={req} />}

        <div className="grid gap-7 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="card flex flex-col rounded-[28px] px-6 py-8 lg:px-10">
            <h2 className="px-2 text-[22px] font-semibold text-slate-900">
              Register a new school
            </h2>

            <div className="mt-6 flex flex-wrap gap-2">
              {SECTIONS.map(([k, l]) => {
                const bad = Object.keys(errors).some((e) => e.startsWith(k))

                return (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setSec(k)}
                    className={`rounded-full px-3.5 py-1.5 text-[13px] font-medium ${
                      sec === k
                        ? 'bg-navy-800 text-white'
                        : bad
                          ? 'bg-red-50 text-red-700'
                          : 'bg-brand-50 text-brand-700 hover:bg-brand-100'
                    }`}
                  >
                    {l}
                    {k !== 'school' && ` (${counts[k]})`}
                    {bad && ' !'}
                  </button>
                )
              })}
            </div>

            <div className="mt-8 flex-1">
              {sec === 'school' && (
                <>
                  <h3 className="mb-6 text-[23px] font-bold text-ink">
                    School profile
                  </h3>

                  <EntityFields
                    spec="school"
                    values={form.school}
                    prefix="school."
                    errors={errors}
                    lockRegion={!!user.region}
                    showCode
                    onChange={(v) => setForm({ ...form, school: v })}
                  />

                  <div className="mt-5">
                    <PhotoPicker
                      file={photo}
                      current={req?.photo}
                      onChange={setPhoto}
                    />
                  </div>
                </>
              )}

              {LIST_SPEC[sec] && (
                <div className="space-y-4">
                  <h3 className="text-[23px] font-bold text-ink">
                    {SECTIONS.find(([k]) => k === sec)[1]}
                  </h3>

                  {errors[sec] && (
                    <p className="text-sm text-red-600">
                      {errors[sec]}
                    </p>
                  )}

                  {form[sec].length === 0 && (
                    <p className="rounded-xl border border-dashed border-brand-200 p-6 text-center text-sm text-slate-500">
                      Nothing added yet
                      {sec === 'contacts'
                        ? ''
                        : ' — optional, can also be added later through a change request'}.
                    </p>
                  )}

                  {form[sec].map((row, n) => (
                    <div
                      key={n}
                      className="rounded-2xl border border-line p-4"
                    >
                      <div className="mb-3 flex items-center justify-between">
                        <p className="text-sm font-semibold text-ink">
                          {SECTIONS.find(([k]) => k === sec)[1]} {n + 1}
                        </p>

                        <Button
                          size="sm"
                          variant="ghost"
                          icon={Trash2}
                          className="text-red-600"
                          onClick={() =>
                            setList(
                              sec,
                              form[sec].filter((_, j) => j !== n)
                            )
                          }
                        >
                          {t('remove')}
                        </Button>
                      </div>

                      <EntityFields
                        spec={LIST_SPEC[sec]}
                        values={row}
                        prefix={`${sec}.${n}.`}
                        errors={errors}
                        onChange={(v) =>
                          setList(
                            sec,
                            form[sec].map((x, j) => (j === n ? v : x))
                          )
                        }
                      />
                    </div>
                  ))}

                  <Button
                    variant="soft"
                    icon={Plus}
                    onClick={() =>
                      setList(sec, [
                        ...form[sec],
                        {
                          ...DEFAULTS[LIST_SPEC[sec]],
                          ...(sec === 'buildings'
                            ? {
                                name: `Block ${String.fromCharCode(
                                  65 + form.buildings.length
                                )}`
                              }
                            : {})
                        }
                      ])
                    }
                  >
                    {t('add')}
                  </Button>
                </div>
              )}
            </div>

            <div className="mt-10 flex flex-wrap items-center justify-between gap-3">
              <span className="text-[15px] text-pending">
                Initial status: {req?.status || 'DRAFT'}
              </span>

              <div className="flex flex-wrap gap-3">
                {sec !== 'enrollments' && (
                  <Button
                    variant="soft"
                    onClick={() =>
                      setSec(
                        SECTIONS[
                          SECTIONS.findIndex(([k]) => k === sec) + 1
                        ][0]
                      )
                    }
                  >
                    Next section <Check className="h-4 w-4" />
                  </Button>
                )}

                <Button
                  variant="soft"
                  loading={busy === 'draft'}
                  onClick={() => save(false)}
                >
                  {t('saveDraft')}
                </Button>

                <Button
                  size="lg"
                  className="h-[58px] px-12 !text-[22px] font-semibold"
                  loading={busy === 'submit'}
                  onClick={() => validate() && setConfirm(true)}
                >
                  {t('submit')}
                </Button>
              </div>
            </div>
          </div>

          <WorkflowCard status={req?.status} dup={dup} />
        </div>

        <ConfirmDialog
          open={confirm}
          title="Submit for approval?"
          message={`Submit "${s.name}" for verification and Ministry approval? You cannot edit it while it is under review.`}
          confirmLabel={t('submit')}
          onConfirm={() => {
            setConfirm(false)
            save(true)
          }}
          onClose={() => setConfirm(false)}
        />
      </div>
    </div>
  )
}

function ReturnNote({ req }) {
  const last = [...req.history].reverse().find(
    (h) => h.action === 'RETURNED'
  )

  return (
    <div className="mb-5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
      <Badge value="RETURNED">Returned</Badge>
      {' '}
      <b>{last?.actor_name}</b>: {last?.comment}
    </div>
  )
}


import { useState } from 'react'
import { Eye, EyeOff, Lock } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../context/LangContext'
import { Button } from '../components/ui'

export default function Login() {
  const { login, sessionMsg } = useAuth()
  const { t, lang, setLang } = useLang()

  const [form, setForm] = useState({
    username: '',
    password: ''
  })
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)

  const submit = async (e) => {
    e.preventDefault()

    if (!form.username.trim() || !form.password) {
      setErr({ text: 'Enter your email (or username) and password.' })
      return
    }

    setBusy(true)
    setErr(null)

    try {
      await login(form.username.trim(), form.password)
    } catch (ex) {
      setErr({
        text: ex.message,
        locked: ex.data?.locked
      })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-page p-5">

      <div className="grid w-full max-w-[1330px] gap-16 lg:grid-cols-[628px_628px] lg:justify-center">

        {/* LEFT BRAND PANEL */}
        <div className="login-brand-panel hidden min-h-[940px] flex-col items-center rounded-[28px] bg-[#dce4f2] px-20 pt-52 pb-16 text-center lg:flex">

          <img
            src="/seal.png"
            alt="Ministry of Education seal"
            className="h-[172px] w-[172px] rounded-full bg-white p-1 shadow-sm"
          />

          <p className="font-display mt-4 text-[64px] font-bold leading-none text-brand-600">
            NSD
          </p>

          <h1 className="font-display mt-10 text-[46px] font-bold leading-[1.25] text-ink">
            National Schools
            <br />
            Master Database
          </h1>

          <p className="mt-5 text-[21px] leading-[2] text-slate-500">
            A single trusted workspace for school profiles, infrastructure,
            enrollment and national reporting
          </p>

          <p className="mt-auto text-[20px] text-brand-600">
            Somali National University • Group 6
          </p>
        </div>

        {/* RIGHT LOGIN PANEL */}
        <div className="login-panel card flex min-h-[640px] flex-col items-center rounded-[28px] px-8 py-14 lg:min-h-[940px] lg:px-20 lg:pt-24">

          {/* LANGUAGE */}
          <div className="mb-1 flex w-full justify-end gap-1 text-xs">
            {['en', 'so'].map((l) => (
              <button
                key={l}
                type="button"
                onClick={() => setLang(l)}
                className={`rounded px-2 py-1 font-semibold ${
                  lang === l
                    ? 'bg-navy-800 text-white'
                    : 'text-slate-500'
                }`}
              >
                {l.toUpperCase()}
              </button>
            ))}
          </div>

          <img
            src="/seal.png"
            alt=""
            className="mb-6 h-20 w-20 rounded-full lg:hidden"
          />

          <h2 className="font-display text-[40px] font-bold text-ink">
            {t('welcome')}
          </h2>

          <p className="mt-5 text-[19px] text-slate-500">
            {t('signInContinue')}
          </p>

          {/* LOGIN FORM */}
          <form
            onSubmit={submit}
            className="mt-14 w-full max-w-[438px] space-y-8"
            noValidate
          >

            {sessionMsg && !err && (
              <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
                {sessionMsg}
              </p>
            )}

            {err && (
              <p
                className="flex gap-2 rounded-lg bg-red-50 px-3 py-2.5 text-sm text-red-700"
                role="alert"
              >
                {err.locked && (
                  <Lock className="mt-0.5 h-4 w-4 shrink-0" />
                )}
                {err.text}
              </p>
            )}

            {/* USERNAME */}
            <label className="block">
              <span className="mb-4 block text-[16px] text-slate-900">
                {t('emailAddress')}
              </span>

              <input
                className="input h-[58px] text-[16px]"
                autoComplete="username"
                autoFocus
                placeholder="officer@example.gov.so"
                value={form.username}
                onChange={(e) =>
                  setForm({ ...form, username: e.target.value })
                }
              />
            </label>

            {/* PASSWORD */}
            <label className="block">
              <span className="mb-4 block text-[16px] text-slate-900">
                {t('password')}
              </span>

              <span className="relative block">
                <input
                  className="input h-[58px] pr-11 text-[16px]"
                  type={show ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={form.password}
                  onChange={(e) =>
                    setForm({ ...form, password: e.target.value })
                  }
                />

                <button
                  type="button"
                  onClick={() => setShow(!show)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  aria-label={show ? 'Hide password' : 'Show password'}
                >
                  {show
                    ? <EyeOff className="h-5 w-5" />
                    : <Eye className="h-5 w-5" />
                  }
                </button>
              </span>
            </label>

            {/* SIGN IN BUTTON */}
            <Button
              type="submit"
              size="lg"
              className="!mt-14 h-[58px] w-full !text-[24px] font-semibold"
              loading={busy}
            >
              {t('signInSecurely')}
            </Button>

          </form>

          <p className="mt-24 w-full max-w-[438px] text-[16px] text-brand-600">
            {t('forgot')}
          </p>

          <p className="mt-auto pt-10 text-center text-xs text-slate-400">
            You can sign in with your email or username · accounts lock after 3 failed attempts
            <br />
            {t('academicPrototype')}
          </p>

        </div>
      </div>
    </div>
  )
}

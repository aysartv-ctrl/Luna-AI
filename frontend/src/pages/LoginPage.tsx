import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson, setApiToken } from '../api'

type AuthStatus = {
  auth_required: boolean
  setup_required: boolean
  users_exist: boolean
}

export function LoginPage() {
  const [status, setStatus] = useState<AuthStatus | null>(null)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api<AuthStatus>('/api/auth/status').then(setStatus).catch(() => setStatus(null))
  }, [])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    try {
      const path = status?.setup_required ? '/api/auth/setup' : '/api/auth/login'
      const result = await apiJson<{ token: string }>(path, 'POST', { username, password })
      setApiToken(result.token)
      window.location.href = '/'
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    }
  }

  return (
    <form onSubmit={(event) => void onSubmit(event)} className="mx-auto max-w-md space-y-3 rounded-2xl border border-slate-200 bg-white p-6 dark:border-navy-700 dark:bg-navy-900">
      <h1 className="text-2xl font-semibold">{status?.setup_required ? 'Create owner account' : 'Sign in'}</h1>
      <input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Username" className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700" />
      <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700" />
      {error && <p className="text-sm text-red-500">{error}</p>}
      <button type="submit" className="rounded-xl bg-electric px-4 py-2 text-sm font-medium text-navy-950">Continue</button>
    </form>
  )
}

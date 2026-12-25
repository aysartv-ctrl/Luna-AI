import { useEffect, useState } from 'react'
import { api, getApiToken, setApiToken } from '../api'
import { apiJson } from '../api'
import type { Health, Personality } from '../types'

export function SettingsPage() {
  const [health, setHealth] = useState<Health | null>(null)
  const [token, setToken] = useState(getApiToken())
  const [saved, setSaved] = useState(false)
  const [personality, setPersonality] = useState<Personality | null>(null)

  useEffect(() => {
    api<Health>('/api/health').then(setHealth).catch(() => setHealth(null))
    api<Personality>('/api/personality').then(setPersonality).catch(() => setPersonality(null))
  }, [])

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="font-medium">Runtime</h2>
        <p className="mt-2 text-sm text-slate-500">Version {health?.version ?? 'unknown'}</p>
        <p className="text-sm text-slate-500">Demo Mode: {health?.demo_mode ? 'yes' : 'no'}</p>
        <p className="text-sm text-slate-500">API auth required: {health?.auth_required ? 'yes' : 'no'}</p>
      </section>
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="font-medium">Remote access token</h2>
        <p className="mt-2 text-sm text-slate-500">
          If the server is started with LUNA_API_KEY, paste that token here. It is stored only in this browser.
        </p>
        <input
          type="password"
          value={token}
          onChange={(event) => setToken(event.target.value)}
          className="mt-3 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
          autoComplete="off"
        />
        <button
          type="button"
          className="mt-3 rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950"
          onClick={() => {
            setApiToken(token)
            setSaved(true)
            window.setTimeout(() => setSaved(false), 1200)
          }}
        >
          Save token
        </button>
        {saved && <span className="ml-3 text-sm text-electric">Saved</span>}
      </section>
      {personality && (
        <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <h2 className="font-medium">Engine and retention</h2>
          <label className="block text-sm">
            Fallback providers
            <input
              value={personality.fallback_providers || 'demo'}
              onChange={(event) => setPersonality({ ...personality, fallback_providers: event.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
            />
          </label>
          <label className="block text-sm">
            Context token limit
            <input
              type="number"
              value={personality.context_token_limit || 6000}
              onChange={(event) => setPersonality({ ...personality, context_token_limit: Number(event.target.value) })}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
            />
          </label>
          <label className="block text-sm">
            Memory retention days (0 keeps memories)
            <input
              type="number"
              value={personality.memory_retention_days || 0}
              onChange={(event) => setPersonality({ ...personality, memory_retention_days: Number(event.target.value) })}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
            />
          </label>
          <button
            type="button"
            className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950"
            onClick={async () => {
              await apiJson('/api/personality', 'PUT', {
                fallback_providers: personality.fallback_providers,
                context_token_limit: personality.context_token_limit,
                memory_retention_days: personality.memory_retention_days,
              })
            }}
          >
            Save engine settings
          </button>
        </section>
      )}
    </div>
  )
}

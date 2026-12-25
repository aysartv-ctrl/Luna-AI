import { useEffect, useState } from 'react'
import { api, apiJson } from '../api'
import type { Provider } from '../types'

export function ProvidersPage() {
  const [providers, setProviders] = useState<Provider[]>([])
  const [drafts, setDrafts] = useState<Record<string, { api_key: string; base_url: string; default_model: string }>>({})
  const [message, setMessage] = useState('')

  async function load() {
    const list = await api<Provider[]>('/api/providers')
    setProviders(list)
    const next: typeof drafts = {}
    for (const item of list) {
      next[item.provider] = {
        api_key: '',
        base_url: item.base_url ?? '',
        default_model: item.default_model ?? item.models[0] ?? '',
      }
    }
    setDrafts(next)
  }

  useEffect(() => {
    load().catch((err: unknown) => setMessage(err instanceof Error ? err.message : 'Failed to load providers'))
  }, [])

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <h1 className="text-2xl font-semibold">AI providers</h1>
      <p className="text-sm text-slate-500">
        Keys stay on this machine. Luna never returns a full API key after it is saved. Demo Mode works with no keys.
      </p>
      {message && <p className="text-sm text-electric">{message}</p>}
      {providers.map((item) => (
        <article key={item.provider} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="font-medium">{item.display_name}</h2>
              <p className="text-xs text-slate-500">{item.official_docs}</p>
            </div>
            <span className={`text-xs ${item.configured ? 'text-electric' : 'text-slate-500'}`}>
              {item.provider === 'demo' ? 'Always available' : item.configured ? 'Configured' : 'Not configured'}
            </span>
          </div>
          {item.provider !== 'demo' && (
            <>
              {item.api_key_masked && <p className="text-xs text-slate-500">Saved key: {item.api_key_masked}</p>}
              <input
                type="password"
                autoComplete="off"
                placeholder="API key"
                value={drafts[item.provider]?.api_key ?? ''}
                onChange={(event) =>
                  setDrafts({
                    ...drafts,
                    [item.provider]: { ...drafts[item.provider], api_key: event.target.value },
                  })
                }
                className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
              />
              <input
                placeholder="Base URL (Ollama or OpenAI-compatible)"
                value={drafts[item.provider]?.base_url ?? ''}
                onChange={(event) =>
                  setDrafts({
                    ...drafts,
                    [item.provider]: { ...drafts[item.provider], base_url: event.target.value },
                  })
                }
                className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
              />
              <input
                placeholder="Default model"
                value={drafts[item.provider]?.default_model ?? ''}
                onChange={(event) =>
                  setDrafts({
                    ...drafts,
                    [item.provider]: { ...drafts[item.provider], default_model: event.target.value },
                  })
                }
                className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950"
                  onClick={async () => {
                    const draft = drafts[item.provider]
                    await apiJson(`/api/providers/${item.provider}`, 'PUT', {
                      api_key: draft.api_key || undefined,
                      base_url: draft.base_url,
                      default_model: draft.default_model,
                      enabled: true,
                    })
                    setMessage(`${item.display_name} saved`)
                    await load()
                  }}
                >
                  Save
                </button>
                <button
                  type="button"
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700"
                  onClick={async () => {
                    await apiJson(`/api/providers/${item.provider}`, 'PUT', { clear_api_key: true })
                    await load()
                  }}
                >
                  Clear key
                </button>
                <button
                  type="button"
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700"
                  onClick={async () => {
                    const draft = drafts[item.provider]
                    const result = await apiJson<{ ok: boolean; detail?: string; mode?: string }>('/api/providers/test', 'POST', {
                      provider: item.provider,
                      api_key: draft.api_key || undefined,
                      base_url: draft.base_url || undefined,
                      default_model: draft.default_model,
                    })
                    setMessage(`${item.display_name}: ${result.ok ? 'connection ok' : result.detail || 'connection failed'}${result.mode ? ` (${result.mode})` : ''}`)
                  }}
                >
                  Test Connection
                </button>
              </div>
            </>
          )}
        </article>
      ))}
    </div>
  )
}

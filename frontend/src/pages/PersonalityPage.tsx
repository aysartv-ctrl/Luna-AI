import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson } from '../api'
import type { Personality, Provider } from '../types'

export function PersonalityPage() {
  const [form, setForm] = useState<Personality | null>(null)
  const [providers, setProviders] = useState<Provider[]>([])
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    Promise.all([api<Personality>('/api/personality'), api<Provider[]>('/api/providers')]).then(([personality, list]) => {
      setForm(personality)
      setProviders(list)
    })
  }, [])

  if (!form) return <p>Loading personality…</p>

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!form) return
    const updated = await apiJson<Personality>('/api/personality', 'PUT', form)
    setForm(updated)
    setSaved(true)
    window.setTimeout(() => setSaved(false), 1500)
  }

  const selected = providers.find((item) => item.provider === form.default_provider)

  return (
    <form onSubmit={(event) => void onSubmit(event)} className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Personality</h1>
      <label className="block text-sm">
        Assistant name
        <input
          value={form.assistant_name}
          onChange={(event) => setForm({ ...form, assistant_name: event.target.value })}
          className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
        />
      </label>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="block text-sm">
          Communication style
          <select
            value={form.communication_style}
            onChange={(event) => setForm({ ...form, communication_style: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          >
            <option value="friendly">Friendly</option>
            <option value="concise">Concise</option>
            <option value="formal">Formal</option>
            <option value="coach">Coach</option>
          </select>
        </label>
        <label className="block text-sm">
          Response length
          <select
            value={form.response_length}
            onChange={(event) => setForm({ ...form, response_length: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          >
            <option value="short">Short</option>
            <option value="balanced">Balanced</option>
            <option value="long">Long</option>
          </select>
        </label>
        <label className="block text-sm">
          Personality
          <input
            value={form.personality}
            onChange={(event) => setForm({ ...form, personality: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          />
        </label>
        <label className="block text-sm">
          Preferred language
          <input
            value={form.preferred_language}
            onChange={(event) => setForm({ ...form, preferred_language: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          />
        </label>
        <label className="block text-sm">
          Default provider
          <select
            value={form.default_provider}
            onChange={(event) => setForm({ ...form, default_provider: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          >
            {providers.map((item) => (
              <option key={item.provider} value={item.provider}>
                {item.display_name}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          Default model
          <select
            value={form.default_model}
            onChange={(event) => setForm({ ...form, default_model: event.target.value })}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
          >
            {(selected?.models ?? [form.default_model]).map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className="block text-sm">
        System instructions
        <textarea
          value={form.system_instructions}
          onChange={(event) => setForm({ ...form, system_instructions: event.target.value })}
          rows={5}
          className="mt-1 w-full rounded-xl border border-slate-200 bg-transparent p-3 dark:border-navy-700"
        />
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={form.memory_enabled}
          onChange={(event) => setForm({ ...form, memory_enabled: event.target.checked })}
        />
        Retrieve memories during chat
      </label>
      <label className="block text-sm">
        Memories injected per turn
        <input
          type="number"
          min={0}
          max={20}
          value={form.memory_max_inject}
          onChange={(event) => setForm({ ...form, memory_max_inject: Number(event.target.value) })}
          className="mt-1 w-32 rounded-xl border border-slate-200 bg-transparent px-3 py-2 dark:border-navy-700"
        />
      </label>
      <button type="submit" className="rounded-xl bg-electric px-4 py-2 text-sm font-medium text-navy-950">
        Save personality
      </button>
      {saved && <span className="ml-3 text-sm text-electric">Saved</span>}
    </form>
  )
}

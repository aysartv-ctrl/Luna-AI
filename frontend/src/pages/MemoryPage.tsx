import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson, downloadUrl } from '../api'
import type { Memory, Personality } from '../types'

export function MemoryPage() {
  const [memories, setMemories] = useState<Memory[]>([])
  const [content, setContent] = useState('')
  const [tags, setTags] = useState('')
  const [personality, setPersonality] = useState<Personality | null>(null)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [searched, setSearched] = useState(false)

  async function load() {
    const [items, settings] = await Promise.all([api<Memory[]>('/api/memories'), api<Personality>('/api/personality')])
    setMemories(items)
    setPersonality(settings)
  }

  useEffect(() => {
    load().catch((err: unknown) => setError(err instanceof Error ? err.message : 'Failed to load memories'))
  }, [])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    await apiJson('/api/memories', 'POST', { content, tags })
    setContent('')
    setTags('')
    await load()
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Memory</h1>
        <p className="text-sm text-slate-500">Saved memories stay on this machine in SQLite. You can edit, disable, or delete them at any time.</p>
      </div>
      {error && <p className="text-sm text-red-500">{error}</p>}
      {personality && (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={personality.memory_enabled}
            onChange={async (event) => {
              await apiJson('/api/personality', 'PUT', { memory_enabled: event.target.checked })
              await load()
            }}
          />
          Use memories during conversations
        </label>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700" onClick={() => downloadUrl('/api/memories/export', 'luna-memories.json')}>
          Export JSON
        </button>
        <label className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700">
          Import JSON
          <input
            type="file"
            accept="application/json"
            className="hidden"
            onChange={async (event) => {
              const file = event.target.files?.[0]
              if (!file) return
              const payload = JSON.parse(await file.text()) as { memories?: unknown }
              await apiJson('/api/memories/import', 'POST', payload)
              await load()
            }}
          />
        </label>
      </div>
      <div className="flex gap-2">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search memories"
          aria-label="Search memories"
          className="flex-1 rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
        />
        <button
          type="button"
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700"
          onClick={async () => {
            if (!query.trim()) {
              setSearched(false)
              await load()
              return
            }
            setMemories(await api<Memory[]>(`/api/memories/search?q=${encodeURIComponent(query)}`))
            setSearched(true)
          }}
        >
          Search
        </button>
      </div>
      {searched && memories.length === 0 && <p className="text-sm text-slate-500">No memories matched that search.</p>}
      <form onSubmit={(event) => void onSubmit(event)} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value)}
          required
          placeholder="Add a memory"
          className="w-full rounded-xl border border-slate-200 bg-transparent p-3 text-sm dark:border-navy-700"
        />
        <input
          value={tags}
          onChange={(event) => setTags(event.target.value)}
          placeholder="Tags"
          className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
        />
        <button type="submit" className="rounded-xl bg-electric px-4 py-2 text-sm font-medium text-navy-950">
          Save memory
        </button>
      </form>
      <div className="space-y-3">
        {memories.map((memory) => (
          <article key={memory.id} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
            <p className="whitespace-pre-wrap text-sm">{memory.content}</p>
            <p className="mt-2 text-xs text-slate-500">{memory.category || 'general'} · {memory.tags || 'No tags'} · {memory.enabled ? 'Enabled' : 'Disabled'}</p>
            <div className="mt-3 flex gap-2">
              <button
                type="button"
                className="text-sm text-electric"
                onClick={async () => {
                  const next = window.prompt('Edit memory', memory.content)
                  if (!next) return
                  await apiJson(`/api/memories/${memory.id}`, 'PATCH', { content: next })
                  await load()
                }}
              >
                Edit
              </button>
              <button
                type="button"
                className="text-sm"
                onClick={async () => {
                  await apiJson(`/api/memories/${memory.id}`, 'PATCH', { enabled: !memory.enabled })
                  await load()
                }}
              >
                {memory.enabled ? 'Disable' : 'Enable'}
              </button>
              <button
                type="button"
                className="text-sm text-red-500"
                onClick={async () => {
                  if (!window.confirm('Delete this memory? This cannot be undone.')) return
                  await api(`/api/memories/${memory.id}`, { method: 'DELETE' })
                  await load()
                }}
              >
                Delete
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}

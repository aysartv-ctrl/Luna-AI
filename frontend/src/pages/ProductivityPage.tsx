import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson } from '../api'
import type { DailyPlan, KnowledgeEntry, Note, Project, Reminder, Todo } from '../types'

export function ProductivityPage() {
  const [todos, setTodos] = useState<Todo[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [notes, setNotes] = useState<Note[]>([])
  const [plans, setPlans] = useState<DailyPlan[]>([])
  const [reminders, setReminders] = useState<Reminder[]>([])
  const [knowledge, setKnowledge] = useState<KnowledgeEntry[]>([])
  const [noteQuery, setNoteQuery] = useState('')
  const [knowledgeQuery, setKnowledgeQuery] = useState('')

  async function load() {
    const [nextTodos, nextProjects, nextNotes, nextPlans, nextReminders, nextKnowledge] = await Promise.all([
      api<Todo[]>('/api/productivity/todos'),
      api<Project[]>('/api/productivity/projects'),
      api<Note[]>(`/api/productivity/notes${noteQuery ? `?q=${encodeURIComponent(noteQuery)}` : ''}`),
      api<DailyPlan[]>('/api/productivity/plans'),
      api<Reminder[]>('/api/productivity/reminders'),
      api<KnowledgeEntry[]>(`/api/productivity/knowledge${knowledgeQuery ? `?q=${encodeURIComponent(knowledgeQuery)}` : ''}`),
    ])
    setTodos(nextTodos)
    setProjects(nextProjects)
    setNotes(nextNotes)
    setPlans(nextPlans)
    setReminders(nextReminders)
    setKnowledge(nextKnowledge)
  }

  useEffect(() => {
    void load()
  }, [])

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Productivity</h1>
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">To-do list</h2>
        <form
          className="mb-3 flex gap-2"
          onSubmit={async (event: FormEvent<HTMLFormElement>) => {
            event.preventDefault()
            const form = event.currentTarget
            const title = String(new FormData(form).get('title') || '')
            await apiJson('/api/productivity/todos', 'POST', { title })
            form.reset()
            await load()
          }}
        >
          <input name="title" required placeholder="New task" className="flex-1 rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Add</button>
        </form>
        <ul className="space-y-2 text-sm">
          {todos.map((todo) => (
            <li key={todo.id} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={todo.done}
                onChange={async () => {
                  await apiJson(`/api/productivity/todos/${todo.id}`, 'PATCH', { ...todo, done: !todo.done })
                  await load()
                }}
              />
              <span className={todo.done ? 'line-through opacity-60' : ''}>{todo.title}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <CardForm
          title="Projects"
          placeholder="Project name"
          onAdd={async (value) => {
            await apiJson('/api/productivity/projects', 'POST', { name: value })
            await load()
          }}
          items={projects.map((item) => `${item.name} · ${item.status}`)}
        />
        <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <h2 className="mb-3 font-medium">Notes</h2>
          <input
            value={noteQuery}
            onChange={(event) => setNoteQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') void load()
            }}
            placeholder="Search notes"
            className="mb-2 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
          />
          <CardForm
            title=""
            placeholder="Note title"
            extraPlaceholder="Note content"
            onAdd={async (value, extra) => {
              await apiJson('/api/productivity/notes', 'POST', { title: value, content: extra })
              await load()
            }}
            items={notes.map((item) => `${item.title}: ${item.content}`)}
          />
        </section>
        <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <h2 className="mb-3 font-medium">Daily planning</h2>
          <form
            className="space-y-2"
            onSubmit={async (event: FormEvent<HTMLFormElement>) => {
              event.preventDefault()
              const data = new FormData(event.currentTarget)
              await apiJson('/api/productivity/plans', 'POST', {
                plan_date: data.get('plan_date'),
                focus: data.get('focus'),
                items: String(data.get('items') || '')
                  .split(',')
                  .map((item) => item.trim())
                  .filter(Boolean),
              })
              await load()
            }}
          >
            <input name="plan_date" type="date" required className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
            <input name="focus" placeholder="Focus" className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
            <input name="items" placeholder="Items, comma separated" className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
            <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Save plan</button>
          </form>
          <ul className="mt-3 space-y-1 text-sm">
            {plans.map((plan) => (
              <li key={plan.id}>{plan.plan_date}: {plan.focus} ({plan.items.join(', ')})</li>
            ))}
          </ul>
        </section>
        <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <h2 className="mb-3 font-medium">Reminders</h2>
          <form
            className="space-y-2"
            onSubmit={async (event: FormEvent<HTMLFormElement>) => {
              event.preventDefault()
              const form = event.currentTarget
              const data = new FormData(form)
              await apiJson('/api/productivity/reminders', 'POST', {
                title: data.get('title'),
                remind_at: data.get('remind_at'),
              })
              form.reset()
              await load()
            }}
          >
            <input name="title" required placeholder="Reminder" className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
            <input name="remind_at" type="datetime-local" required className="w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
            <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Add reminder</button>
          </form>
          <ul className="mt-3 space-y-1 text-sm">
            {reminders.map((item) => (
              <li key={item.id}>{item.title} · {item.remind_at} {item.done ? '(done)' : ''}</li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">Knowledge storage</h2>
        <input
          value={knowledgeQuery}
          onChange={(event) => setKnowledgeQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') void load()
          }}
          placeholder="Search knowledge"
          className="mb-2 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
        />
        <CardForm
          title=""
          placeholder="Title"
          extraPlaceholder="Content"
          onAdd={async (value, extra) => {
            await apiJson('/api/productivity/knowledge', 'POST', { title: value, content: extra })
            await load()
          }}
          items={knowledge.map((item) => `${item.title}: ${item.content}`)}
        />
      </section>
    </div>
  )
}

function CardForm({
  title,
  placeholder,
  extraPlaceholder,
  items,
  onAdd,
}: {
  title: string
  placeholder: string
  extraPlaceholder?: string
  items: string[]
  onAdd: (value: string, extra: string) => Promise<void>
}) {
  return (
    <section className={title ? 'rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900' : ''}>
      {title && <h2 className="mb-3 font-medium">{title}</h2>}
      <form
        className="mb-3 flex flex-wrap gap-2"
        onSubmit={(event) => {
          event.preventDefault()
          const form = event.currentTarget
          const data = new FormData(form)
          void onAdd(String(data.get('value') || ''), String(data.get('extra') || '')).then(() => form.reset())
        }}
      >
        <input name="value" required placeholder={placeholder} className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
        {extraPlaceholder && (
          <input name="extra" placeholder={extraPlaceholder} className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
        )}
        <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Add</button>
      </form>
      <ul className="space-y-1 text-sm">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  )
}

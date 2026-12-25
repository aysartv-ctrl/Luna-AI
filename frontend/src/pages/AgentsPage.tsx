import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson } from '../api'
import type { AgentLog, AgentPermission, AgentTask } from '../types'

const TYPES = ['research', 'coding', 'planning', 'business_analysis', 'task_execution', 'data_analysis', 'debugging', 'quality_assurance']

export function AgentsPage() {
  const [tasks, setTasks] = useState<AgentTask[]>([])
  const [permissions, setPermissions] = useState<AgentPermission[]>([])
  const [logs, setLogs] = useState<AgentLog[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [steps, setSteps] = useState<Array<{ id: number; tool_name: string; status: string; output_text: string }>>([])

  async function load() {
    const [nextTasks, nextPermissions] = await Promise.all([
      api<AgentTask[]>('/api/agents/tasks'),
      api<AgentPermission[]>('/api/agents/permissions'),
    ])
    setTasks(nextTasks)
    setPermissions(nextPermissions)
  }

  useEffect(() => {
    void load()
  }, [])

  async function openLogs(taskId: number) {
    setSelected(taskId)
    setLogs(await api<AgentLog[]>(`/api/agents/tasks/${taskId}/logs`))
    setSteps(await api(`/api/agents/tasks/${taskId}/steps`))
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Controlled agents</h1>
        <p className="text-sm text-slate-500">
          Agents run real multi-step local tools against memory, business data, and the workspace. Sensitive or destructive work waits for explicit human approval.
        </p>
        <button
          type="button"
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700"
          onClick={async () => {
            await apiJson('/api/agents/recover', 'POST')
            await load()
          }}
        >
          Recover interrupted sessions
        </button>
      </div>

      <form
        className="grid gap-2 rounded-2xl border border-slate-200 bg-white p-4 md:grid-cols-2 dark:border-navy-700 dark:bg-navy-900"
        onSubmit={async (event: FormEvent<HTMLFormElement>) => {
          event.preventDefault()
          const form = event.currentTarget
          const data = new FormData(form)
          await apiJson('/api/agents/tasks', 'POST', {
            agent_type: data.get('agent_type'),
            title: data.get('title'),
            instructions: data.get('instructions'),
            sensitive: data.get('sensitive') === 'on',
            destructive: data.get('destructive') === 'on',
          })
          form.reset()
          await load()
        }}
      >
        <select name="agent_type" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700">
          {TYPES.map((item) => (
            <option key={item} value={item}>{item}</option>
          ))}
        </select>
        <input name="title" required placeholder="Task title" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
        <textarea name="instructions" required placeholder="Instructions" className="md:col-span-2 rounded-xl border border-slate-200 bg-transparent p-3 text-sm dark:border-navy-700" />
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="sensitive" /> Sensitive</label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="destructive" /> Destructive</label>
        <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Queue task</button>
      </form>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="space-y-3">
          {tasks.map((task) => (
            <article key={task.id} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-medium">{task.title}</h2>
                <span className="text-xs text-electric">{task.status}</span>
              </div>
              <p className="mt-1 text-xs text-slate-500">{task.agent_type} · {task.progress}%</p>
              <p className="mt-2 text-sm">{task.instructions}</p>
              {task.result && <pre className="mt-2 whitespace-pre-wrap text-xs">{task.result}</pre>}
              <div className="mt-3 flex flex-wrap gap-2 text-sm">
                {(task.status === 'pending_approval' || task.status === 'awaiting_approval') && (
                  <>
                    <button type="button" className="text-electric" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/approve`, 'POST', { approved: true }); await load() }}>Approve</button>
                    <button type="button" className="text-red-500" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/approve`, 'POST', { approved: false }); await load() }}>Reject</button>
                  </>
                )}
                <button type="button" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/run`, 'POST'); await load(); await openLogs(task.id) }}>Run</button>
                <button type="button" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/pause`, 'POST'); await load() }}>Pause</button>
                <button type="button" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/resume`, 'POST'); await load(); await openLogs(task.id) }}>Resume</button>
                <button type="button" onClick={async () => { await apiJson(`/api/agents/tasks/${task.id}/cancel`, 'POST'); await load() }}>Cancel</button>
                <button type="button" onClick={() => void openLogs(task.id)}>Logs</button>
              </div>
            </article>
          ))}
        </section>
        <section className="space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
            <h2 className="mb-3 font-medium">Permissions</h2>
            {permissions.map((item) => (
              <div key={item.agent_type} className="mb-3 text-sm">
                <p className="font-medium">{item.agent_type}</p>
                <label className="mr-3"><input type="checkbox" checked={item.can_write} onChange={async (event) => { await apiJson(`/api/agents/permissions/${item.agent_type}`, 'PATCH', { can_write: event.target.checked }); await load() }} /> write</label>
                <label className="mr-3"><input type="checkbox" checked={item.can_delete} onChange={async (event) => { await apiJson(`/api/agents/permissions/${item.agent_type}`, 'PATCH', { can_delete: event.target.checked }); await load() }} /> delete</label>
                <label><input type="checkbox" checked={item.require_approval_for_sensitive} onChange={async (event) => { await apiJson(`/api/agents/permissions/${item.agent_type}`, 'PATCH', { require_approval_for_sensitive: event.target.checked }); await load() }} /> approval gate</label>
              </div>
            ))}
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
            <h2 className="mb-3 font-medium">Execution logs {selected ? `#${selected}` : ''}</h2>
            <ul className="space-y-1 text-xs">
              {logs.map((log) => (
                <li key={log.id}>[{log.level}] {log.message}</li>
              ))}
            </ul>
            <h3 className="mt-4 font-medium">Steps</h3>
            <ul className="mt-2 space-y-2 text-xs">
              {steps.map((step) => (
                <li key={step.id}>
                  {step.tool_name} · {step.status}
                  <pre className="whitespace-pre-wrap">{step.output_text}</pre>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>
    </div>
  )
}

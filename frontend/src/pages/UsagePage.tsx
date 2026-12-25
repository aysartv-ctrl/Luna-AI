import { useEffect, useState } from 'react'
import { api } from '../api'

type UsageSummary = {
  requests: number
  prompt_tokens: number
  completion_tokens: number
  estimated_cost_usd: number
  by_provider: Record<string, { requests: number; prompt_tokens: number; completion_tokens: number; estimated_cost_usd: number }>
}

type UsageRecord = {
  id: number
  provider: string
  model: string
  prompt_tokens: number
  completion_tokens: number
  estimated_cost_usd: number
  fallback_from: string | null
}

export function UsagePage() {
  const [summary, setSummary] = useState<UsageSummary | null>(null)
  const [records, setRecords] = useState<UsageRecord[]>([])

  useEffect(() => {
    Promise.all([api<UsageSummary>('/api/usage'), api<UsageRecord[]>('/api/usage/records')]).then(([nextSummary, nextRecords]) => {
      setSummary(nextSummary)
      setRecords(nextRecords)
    })
  }, [])

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">API usage and cost</h1>
      <p className="text-sm text-slate-500">Token counts are estimated locally from request and response text. Costs are estimates, not invoices from a provider.</p>
      {summary && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ['Requests', summary.requests],
            ['Prompt tokens', summary.prompt_tokens],
            ['Completion tokens', summary.completion_tokens],
            ['Estimated USD', summary.estimated_cost_usd.toFixed(4)],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="text-xl font-semibold">{value}</p>
            </div>
          ))}
        </div>
      )}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">Recent requests</h2>
        <ul className="space-y-2 text-sm">
          {records.map((record) => (
            <li key={record.id}>
              {record.provider} / {record.model}: {record.prompt_tokens}+{record.completion_tokens} tokens, ${record.estimated_cost_usd.toFixed(4)}
              {record.fallback_from ? ` (fallback from ${record.fallback_from})` : ''}
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

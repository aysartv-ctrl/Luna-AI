import { useEffect, useState, type FormEvent } from 'react'
import { api, apiJson, downloadUrl } from '../api'
import type { Personality } from '../types'
import type { BusinessNote, BusinessTask, Customer, Debt, FinancialSummary, InventoryItem, Transaction } from '../types'

export function BusinessPage() {
  const [summary, setSummary] = useState<FinancialSummary | null>(null)
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [debts, setDebts] = useState<Debt[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [inventory, setInventory] = useState<InventoryItem[]>([])
  const [tasks, setTasks] = useState<BusinessTask[]>([])
  const [notes, setNotes] = useState<BusinessNote[]>([])
  const [currency, setCurrency] = useState('USD')
  const [suppliers, setSuppliers] = useState<Array<{ id: number; name: string; balance: number }>>([])
  const [sales, setSales] = useState<Array<{ id: number; item_name: string; total: number; currency: string }>>([])
  const [invoices, setInvoices] = useState<Array<{ id: number; number: string; total: number; currency: string; status?: string }>>([])
  const [pnl, setPnl] = useState<{ gross_profit: number; sales_total: number; currency: string } | null>(null)
  const [aging, setAging] = useState<{ buckets: Record<string, number>; unapplied_credits: number; total_receivables: number } | null>(null)

  async function load() {
    const [nextSummary, nextTransactions, nextDebts, nextCustomers, nextInventory, nextTasks, nextNotes] = await Promise.all([
      api<FinancialSummary>('/api/business/summary'),
      api<Transaction[]>('/api/business/transactions'),
      api<Debt[]>('/api/business/debts'),
      api<Customer[]>('/api/business/customers'),
      api<InventoryItem[]>('/api/business/inventory'),
      api<BusinessTask[]>('/api/business/tasks'),
      api<BusinessNote[]>('/api/business/notes'),
    ])
    setSummary(nextSummary)
    setTransactions(nextTransactions)
    setDebts(nextDebts)
    setCustomers(nextCustomers)
    setInventory(nextInventory)
    setTasks(nextTasks)
    setNotes(nextNotes)
    const [nextSuppliers, nextSales, nextInvoices, nextPnl, personality] = await Promise.all([
      api<Array<{ id: number; name: string; balance: number }>>('/api/business/suppliers'),
      api<Array<{ id: number; item_name: string; total: number; currency: string }>>('/api/business/sales'),
      api<Array<{ id: number; number: string; total: number; currency: string; status?: string }>>('/api/business/invoices'),
      api<{ gross_profit: number; sales_total: number; currency: string }>('/api/business/pnl'),
      api<Personality>('/api/personality'),
    ])
    setSuppliers(nextSuppliers)
    setSales(nextSales)
    setInvoices(nextInvoices)
    setPnl(nextPnl)
    setCurrency(personality.currency || 'USD')
    setAging(await api<{ buckets: Record<string, number>; unapplied_credits: number; total_receivables: number }>('/api/business/receivables-aging'))
  }

  useEffect(() => {
    void load()
  }, [])

  async function addTransaction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    await apiJson('/api/business/transactions', 'POST', {
      kind: data.get('kind'),
      amount: Number(data.get('amount')),
      category: data.get('category'),
      description: data.get('description'),
    })
    form.reset()
    await load()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Business</h1>
        <div className="flex flex-wrap gap-2">
          <select
            value={currency}
            onChange={async (event) => {
              const next = event.target.value
              setCurrency(next)
              await apiJson('/api/personality', 'PUT', { currency: next })
              await load()
            }}
            className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
            aria-label="Currency"
          >
            <option value="USD">USD</option>
            <option value="XCD">XCD</option>
          </select>
          <button type="button" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950" onClick={() => downloadUrl('/api/business/export.csv', 'luna-business.csv')}>
            Export CSV
          </button>
          <button type="button" className="rounded-xl border border-slate-200 px-3 py-2 text-sm dark:border-navy-700" onClick={() => downloadUrl('/api/business/export.pdf', 'luna-pnl.pdf')}>
            Export PDF
          </button>
        </div>
      </div>
      {pnl && (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <p className="text-sm text-slate-500">Profit and loss ({pnl.currency === 'XCD' ? 'EC$' : 'US$'} · peg 1 USD = 2.70 XCD)</p>
          <p className="text-xl font-semibold">{pnl.gross_profit.toFixed(2)} · sales {pnl.sales_total.toFixed(2)}</p>
        </div>
      )}
      {summary && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ['Income', summary.income],
            ['Expenses', summary.expenses],
            ['Net', summary.net],
            ['Receivables', summary.customer_receivables],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="text-xl font-semibold">{Number(value).toFixed(2)}</p>
            </div>
          ))}
        </div>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">Income and expenses</h2>
        <form onSubmit={(event) => void addTransaction(event)} className="mb-4 grid gap-2 md:grid-cols-5">
          <select name="kind" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700">
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
          <input name="amount" type="number" step="0.01" required placeholder="Amount" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="category" placeholder="Category" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="description" placeholder="Description" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Add</button>
        </form>
        <ul className="space-y-2 text-sm">
          {transactions.map((item) => (
            <li key={item.id} className="flex justify-between gap-3">
              <span>{item.kind} · {item.category} · {item.description}</span>
              <span>{item.amount.toFixed(2)}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <SimpleForm
          title="Debts"
          fields={['name', 'amount']}
          onSubmit={async (data) => {
            await apiJson('/api/business/debts', 'POST', { name: data.get('name'), amount: Number(data.get('amount')), direction: 'owed_by_me' })
            await load()
          }}
          items={debts.map((item) => `${item.name}: ${item.amount} (${item.direction})`)}
        />
        <SimpleForm
          title="Customers"
          fields={['name', 'balance']}
          onSubmit={async (data) => {
            await apiJson('/api/business/customers', 'POST', { name: data.get('name'), balance: Number(data.get('balance') || 0) })
            await load()
          }}
          items={customers.map((item) => `${item.name}: ${item.balance}`)}
        />
        <SimpleForm
          title="Inventory"
          fields={['name', 'quantity', 'unit_cost']}
          onSubmit={async (data) => {
            await apiJson('/api/business/inventory', 'POST', {
              name: data.get('name'),
              quantity: Number(data.get('quantity') || 0),
              unit_cost: Number(data.get('unit_cost') || 0),
            })
            await load()
          }}
          items={inventory.map((item) => `${item.name}: ${item.quantity} in stock`)}
        />
        <SimpleForm
          title="Business tasks"
          fields={['title']}
          onSubmit={async (data) => {
            await apiJson('/api/business/tasks', 'POST', { title: data.get('title') })
            await load()
          }}
          items={tasks.map((item) => item.title)}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <SimpleForm
          title="Suppliers"
          fields={['name', 'balance']}
          onSubmit={async (data) => {
            await apiJson('/api/business/suppliers', 'POST', { name: data.get('name'), balance: Number(data.get('balance') || 0), currency })
            await load()
          }}
          items={suppliers.map((item) => `${item.name}: ${item.balance}`)}
        />
        <SimpleForm
          title="Sales"
          fields={['item_name', 'quantity', 'unit_price']}
          onSubmit={async (data) => {
            await apiJson('/api/business/sales', 'POST', {
              item_name: data.get('item_name'),
              quantity: Number(data.get('quantity') || 1),
              unit_price: Number(data.get('unit_price') || 0),
              currency,
            })
            await load()
          }}
          items={sales.map((item) => `${item.item_name}: ${item.total} ${item.currency}`)}
        />
      </div>
      {aging && (
        <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
          <h2 className="mb-3 font-medium">Receivables aging</h2>
          <div className="grid gap-2 sm:grid-cols-5 text-sm">
            {Object.entries(aging.buckets).map(([bucket, amount]) => (
              <div key={bucket} className="rounded-xl border border-slate-200 p-3 dark:border-navy-700">
                <p className="text-xs text-slate-500">{bucket}</p>
                <p className="font-semibold">{amount.toFixed(2)}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-sm text-slate-500">Total receivables {aging.total_receivables.toFixed(2)} · unapplied credits {aging.unapplied_credits.toFixed(2)}</p>
        </section>
      )}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">Split-tender payment</h2>
        <form
          className="mb-3 flex flex-wrap gap-2"
          onSubmit={async (event) => {
            event.preventDefault()
            const form = event.currentTarget
            const data = new FormData(form)
            await apiJson('/api/business/payments', 'POST', {
              invoice_id: Number(data.get('invoice_id')),
              matching: 'explicit',
              currency,
              tenders: [
                { method: 'cash', amount: Number(data.get('cash') || 0) },
                { method: 'card', amount: Number(data.get('card') || 0) },
              ].filter((item) => item.amount > 0),
            })
            form.reset()
            await load()
          }}
        >
          <input name="invoice_id" required placeholder="Invoice ID" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="cash" placeholder="Cash" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="card" placeholder="Card" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Record payment</button>
        </form>
      </section>
      <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
        <h2 className="mb-3 font-medium">Invoices</h2>
        <form
          className="mb-3 flex flex-wrap gap-2"
          onSubmit={async (event) => {
            event.preventDefault()
            const form = event.currentTarget
            const data = new FormData(form)
            const created = await apiJson<{ id: number }>('/api/business/invoices', 'POST', {
              customer_name: data.get('customer_name'),
              currency,
              lines: [{ description: data.get('description'), quantity: Number(data.get('quantity') || 1), unit_price: Number(data.get('unit_price') || 0) }],
            })
            form.reset()
            await load()
            downloadUrl(`/api/business/invoices/${created.id}/pdf`, 'invoice.pdf')
          }}
        >
          <input name="customer_name" required placeholder="Customer" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="description" required placeholder="Line item" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="quantity" placeholder="Qty" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <input name="unit_price" placeholder="Price" className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700" />
          <button type="submit" className="rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950">Create invoice</button>
        </form>
        <ul className="space-y-1 text-sm">
          {invoices.map((item) => (
            <li key={item.id} className="flex justify-between gap-2">
              <span>{item.number}: {item.total} {item.currency} · {item.status ?? 'draft'}</span>
              <button type="button" className="text-electric" onClick={() => downloadUrl(`/api/business/invoices/${item.id}/pdf`, `${item.number}.pdf`)}>PDF</button>
            </li>
          ))}
        </ul>
      </section>
      <SimpleForm
        title="Business notes"
        fields={['title', 'content']}
        onSubmit={async (data) => {
          await apiJson('/api/business/notes', 'POST', { title: data.get('title'), content: data.get('content') })
          await load()
        }}
        items={notes.map((item) => `${item.title}: ${item.content}`)}
      />
    </div>
  )
}

function SimpleForm({
  title,
  fields,
  items,
  onSubmit,
}: {
  title: string
  fields: string[]
  items: string[]
  onSubmit: (data: FormData) => Promise<void>
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-navy-700 dark:bg-navy-900">
      <h2 className="mb-3 font-medium">{title}</h2>
      <form
        className="mb-3 flex flex-wrap gap-2"
        onSubmit={(event) => {
          event.preventDefault()
          const form = event.currentTarget
          void onSubmit(new FormData(form)).then(() => form.reset())
        }}
      >
        {fields.map((field) => (
          <input
            key={field}
            name={field}
            required={field === 'name' || field === 'title'}
            placeholder={field}
            className="rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
          />
        ))}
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

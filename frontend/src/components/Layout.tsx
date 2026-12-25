import { useEffect, useMemo, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import {
  Bot,
  Brain,
  Briefcase,
  CheckSquare,
  Menu,
  MessageSquare,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  FolderOpen,
  Gauge,
  Settings,
  Sparkles,
  Sun,
  X,
} from 'lucide-react'
import { api } from '../api'
import type { Health, Reminder } from '../types'

const NAV = [
  { to: '/', label: 'Chat', icon: MessageSquare },
  { to: '/memory', label: 'Memory', icon: Brain },
  { to: '/personality', label: 'Personality', icon: Sparkles },
  { to: '/providers', label: 'Providers', icon: Bot },
  { to: '/business', label: 'Business', icon: Briefcase },
  { to: '/productivity', label: 'Productivity', icon: CheckSquare },
  { to: '/agents', label: 'Agents', icon: Bot },
  { to: '/files', label: 'Files', icon: FolderOpen },
  { to: '/usage', label: 'Usage', icon: Gauge },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function Layout() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [dark, setDark] = useState(() => localStorage.getItem('luna.theme') !== 'light')
  const [health, setHealth] = useState<Health | null>(null)
  const [dueReminders, setDueReminders] = useState<Reminder[]>([])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('luna.theme', dark ? 'dark' : 'light')
  }, [dark])

  useEffect(() => {
    api<Health>('/api/health')
      .then((next) => {
        setHealth(next)
        if (next.auth_required && !localStorage.getItem('luna.apiToken') && window.location.pathname !== '/login') {
          window.location.href = '/login'
        }
      })
      .catch(() => setHealth(null))
  }, [])

  useEffect(() => {
    const load = () => {
      api<Reminder[]>('/api/productivity/reminders')
        .then((items) => {
          const now = Date.now()
          setDueReminders(items.filter((item) => !item.done && Date.parse(item.remind_at) <= now))
        })
        .catch(() => undefined)
    }
    load()
    const timer = window.setInterval(load, 30000)
    return () => window.clearInterval(timer)
  }, [])

  const sidebarClass = useMemo(
    () =>
      `flex h-full flex-col self-stretch border-r border-slate-200 bg-white/90 backdrop-blur dark:border-navy-700 dark:bg-navy-900/95 ${
        collapsed ? 'w-[76px]' : 'w-64'
      }`,
    [collapsed],
  )

  const nav = (
    <nav className="flex flex-1 flex-col gap-1 p-3" aria-label="Main">
      {NAV.map((item) => {
        const Icon = item.icon
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition ${
                isActive
                  ? 'bg-electric/15 text-electric'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-navy-800'
              }`
            }
          >
            <Icon size={18} aria-hidden />
            {!collapsed && <span>{item.label}</span>}
          </NavLink>
        )
      })}
    </nav>
  )

  return (
    <div className="flex h-screen items-stretch overflow-hidden bg-slate-100 text-slate-900 transition-colors dark:bg-navy-950 dark:text-slate-100">
      <aside className={`hidden md:flex ${sidebarClass}`}>
        <div className="flex items-center justify-between px-4 py-4">
          {!collapsed && (
            <div>
              <p className="text-lg font-semibold tracking-tight">Luna AI</p>
              <p className="text-xs text-slate-500">Local-first assistant</p>
            </div>
          )}
          <button
            type="button"
            className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-navy-800"
            onClick={() => setCollapsed((value) => !value)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
        </div>
        {nav}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button className="absolute inset-0 bg-black/50" aria-label="Close menu" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-50 flex h-full w-72 flex-col bg-white dark:bg-navy-900">
            <div className="flex items-center justify-between px-4 py-4">
              <p className="text-lg font-semibold">Luna AI</p>
              <button type="button" onClick={() => setMobileOpen(false)} aria-label="Close navigation">
                <X size={18} />
              </button>
            </div>
            {nav}
          </aside>
        </div>
      )}

      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white/80 px-4 py-3 backdrop-blur dark:border-navy-700 dark:bg-navy-900/80">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg p-2 hover:bg-slate-100 md:hidden dark:hover:bg-navy-800"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <div>
              <p className="font-medium">Luna AI</p>
              <p className="text-xs text-slate-500">
                {health?.demo_mode ? 'Demo Mode available — simulated replies are labeled' : 'Live provider configured'}
              </p>
            </div>
          </div>
          <button
            type="button"
            className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-navy-800"
            onClick={() => setDark((value) => !value)}
            aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {dark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </header>

        {health?.demo_mode && (
          <div className="border-b border-electric/30 bg-electric/10 px-4 py-2 text-sm text-electric">
            Demo Mode is active until a real provider key is configured. Simulated responses are labeled and are not real
            model output.
          </div>
        )}

        {dueReminders.length > 0 && (
          <div className="border-b border-amber-400/40 bg-amber-400/10 px-4 py-2 text-sm">
            Reminder{dueReminders.length > 1 ? 's' : ''}: {dueReminders.map((item) => item.title).join(', ')}
          </div>
        )}

        <main className="min-h-0 min-w-0 flex-1 overflow-auto p-3 md:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export type Health = {
  status: string
  app: string
  version: string
  demo_mode: boolean
  auth_required: boolean
}

export type Folder = {
  id: number
  name: string
}

export type ConversationSummary = {
  id: number
  title: string
  provider: string
  model: string
  created_at: string
  updated_at: string
}

export type Message = {
  id: number
  conversation_id: number
  role: 'user' | 'assistant' | string
  content: string
  provider: string | null
  model: string | null
  is_demo: boolean
  attachments_json: string
  created_at: string
  edited_at: string | null
}

export type Conversation = ConversationSummary & {
  messages: Message[]
}

export type Memory = {
  id: number
  content: string
  tags: string
  source: string
  category?: string
  enabled: boolean
  created_at: string
  updated_at: string
}

export type Personality = {
  id: number
  assistant_name: string
  communication_style: string
  response_length: string
  personality: string
  system_instructions: string
  preferred_language: string
  default_provider: string
  default_model: string
  memory_enabled: boolean
  memory_auto_save: boolean
  memory_max_inject: number
  fallback_providers?: string
  context_token_limit?: number
  memory_retention_days?: number
  currency?: string
  daily_spend_limit_usd?: number
  monthly_spend_limit_usd?: number
}

export type Provider = {
  provider: string
  display_name: string
  enabled: boolean
  configured: boolean
  api_key_masked: string | null
  base_url: string | null
  default_model: string | null
  models: string[]
  official_docs: string
}

export type Attachment = {
  id: number
  original_name: string
  content_type: string
  size_bytes: number
  extension: string
  created_at: string
}

export type Transaction = {
  id: number
  kind: 'income' | 'expense'
  amount: number
  category: string
  description: string
  occurred_on: string
}

export type Debt = {
  id: number
  name: string
  amount: number
  direction: 'owed_by_me' | 'owed_to_me'
  due_date: string | null
  status: string
  notes: string
}

export type Customer = {
  id: number
  name: string
  email: string
  phone: string
  balance: number
  notes: string
}

export type InventoryItem = {
  id: number
  name: string
  sku: string
  quantity: number
  unit_cost: number
  unit_price: number
  reorder_level: number
}

export type BusinessTask = {
  id: number
  title: string
  status: string
  priority: string
  due_date: string | null
  notes: string
}

export type BusinessNote = {
  id: number
  title: string
  content: string
}

export type FinancialSummary = {
  income: number
  expenses: number
  net: number
  open_debts_owed_by_me: number
  open_debts_owed_to_me: number
  customer_receivables: number
  inventory_value: number
  low_stock_count: number
}

export type Todo = {
  id: number
  title: string
  done: boolean
  priority: string
  due_date: string | null
  project_id: number | null
}

export type Project = {
  id: number
  name: string
  description: string
  status: string
}

export type Note = {
  id: number
  title: string
  content: string
  tags: string
}

export type DailyPlan = {
  id: number
  plan_date: string
  focus: string
  items: string[]
  notes: string
}

export type Reminder = {
  id: number
  title: string
  remind_at: string
  done: boolean
  notes: string
}

export type KnowledgeEntry = {
  id: number
  title: string
  content: string
  tags: string
}

export type AgentPermission = {
  id: number
  agent_type: string
  can_read: boolean
  can_write: boolean
  can_delete: boolean
  can_network: boolean
  can_execute: boolean
  require_approval_for_sensitive: boolean
}

export type AgentTask = {
  id: number
  agent_type: string
  title: string
  instructions: string
  status: string
  progress: number
  result: string
  sensitive: boolean
  requires_approval: boolean
  approved: boolean
}

export type AgentLog = {
  id: number
  task_id: number
  level: string
  message: string
  created_at: string
}

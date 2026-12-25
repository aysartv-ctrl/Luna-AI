import { useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Download, Paperclip, Pencil, RefreshCw, Search, Trash2 } from 'lucide-react'
import { api, apiJson, downloadUrl, streamChat, uploadFile } from '../api'
import { MarkdownView } from '../components/MarkdownView'
import type { Attachment, Conversation, ConversationSummary, Folder, Message, Personality, Provider } from '../types'

export function ChatPage() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [conversation, setConversation] = useState<Conversation | null>(null)
  const [query, setQuery] = useState('')
  const [draft, setDraft] = useState('')
  const [streaming, setStreaming] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [providers, setProviders] = useState<Provider[]>([])
  const [provider, setProvider] = useState('demo')
  const [model, setModel] = useState('luna-demo')
  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [editingId, setEditingId] = useState<number | null>(null)
  const [demoNotice, setDemoNotice] = useState(true)
  const [replyMode, setReplyMode] = useState<'demo' | 'live'>('demo')
  const [historyOpen, setHistoryOpen] = useState(true)
  const latestAssistantRef = useRef<HTMLElement | null>(null)
  const [folders, setFolders] = useState<Folder[]>([])
  const [folderId, setFolderId] = useState<number | ''>('')

  const selectedProvider = useMemo(
    () => providers.find((item) => item.provider === provider),
    [providers, provider],
  )

  async function refreshList(search = query, nextFolder: number | '' = folderId) {
    const params = new URLSearchParams()
    if (search) params.set('q', search)
    if (nextFolder !== '') params.set('folder_id', String(nextFolder))
    const queryString = params.toString()
    setConversations(await api<ConversationSummary[]>(`/api/conversations${queryString ? `?${queryString}` : ''}`))
  }

  async function openConversation(id: number) {
    const data = await api<Conversation>(`/api/conversations/${id}`)
    setActiveId(id)
    setConversation(data)
    setProvider(data.provider)
    setModel(data.model)
    setHistoryOpen(false)
  }

  useEffect(() => {
    Promise.all([
      refreshList(''),
      api<Provider[]>('/api/providers'),
      api<Personality>('/api/personality'),
      api<Folder[]>('/api/conversations/folders'),
    ])
      .then(([, providerList, personality, folderList]) => {
        setProviders(providerList)
        setProvider(personality.default_provider)
        setModel(personality.default_model)
        setFolders(folderList)
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Failed to load chat'))
  }, [])

  async function send(options?: { regenerate?: boolean; editMessageId?: number; text?: string }) {
    const text = (options?.text ?? draft).trim()
    if (!text && !options?.regenerate) return
    setBusy(true)
    setError('')
    setStreaming('')
    let conversationId = activeId
    try {
      await streamChat(
        {
          message: text || 'regenerate',
          conversation_id: activeId,
          provider,
          model,
          attachment_ids: attachments.map((item) => item.id),
          edit_message_id: options?.editMessageId ?? editingId,
          regenerate: Boolean(options?.regenerate),
        },
        {
          onMeta: (meta) => {
            conversationId = Number(meta.conversation_id)
            setActiveId(conversationId)
            setDemoNotice(Boolean(meta.demo) || meta.mode === 'demo')
            setReplyMode(meta.mode === 'live' ? 'live' : 'demo')
          },
          onToken: (token) => setStreaming((current) => current + token),
          onError: (detail) => setError(detail),
        },
      )
      setDraft('')
      setEditingId(null)
      setAttachments([])
      await refreshList()
      if (conversationId) await openConversation(conversationId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Chat failed')
    } finally {
      setStreaming('')
      setBusy(false)
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    await send()
  }

  async function renameConversation() {
    if (!conversation) return
    const title = window.prompt('Rename conversation', conversation.title)
    if (!title) return
    await apiJson(`/api/conversations/${conversation.id}`, 'PATCH', { title })
    await refreshList()
    await openConversation(conversation.id)
  }

  async function deleteConversation() {
    if (!conversation) return
    if (!window.confirm('Delete this conversation?')) return
    await api(`/api/conversations/${conversation.id}`, { method: 'DELETE' })
    setConversation(null)
    setActiveId(null)
    await refreshList()
  }

  async function onAttach(fileList: FileList | null) {
    if (!fileList?.length) return
    try {
      const uploaded: Attachment[] = []
      for (const file of Array.from(fileList)) {
        uploaded.push((await uploadFile(file)) as Attachment)
      }
      setAttachments((current) => [...current, ...uploaded])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    }
  }

  const messages: Message[] = conversation?.messages ?? []

  useEffect(() => {
    latestAssistantRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [messages, streaming])

  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void send()
    }
  }

  return (
    <div className={`grid h-full min-h-0 gap-3 lg:grid-cols-[280px_1fr] lg:grid-rows-1 lg:gap-4 ${historyOpen ? 'grid-rows-[auto_minmax(0,1fr)]' : 'grid-rows-[minmax(0,1fr)]'}`}>
      <section className={`flex min-h-0 flex-col rounded-2xl border border-slate-200 bg-white p-3 dark:border-navy-700 dark:bg-navy-900 ${historyOpen ? 'max-h-52 lg:max-h-none' : 'hidden lg:flex'}`}>
        <div className="mb-3 flex items-center gap-2">
          <Search size={16} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') void refreshList(query)
            }}
            placeholder="Search conversations"
            className="w-full rounded-lg border border-slate-200 bg-transparent px-2 py-1 text-sm dark:border-navy-700"
            aria-label="Search conversations"
          />
        </div>
        <div className="mb-3 flex gap-2">
          <select
            value={folderId}
            onChange={(event) => {
              const next = event.target.value ? Number(event.target.value) : ''
              setFolderId(next)
              void refreshList(query, next)
            }}
            className="w-full rounded-lg border border-slate-200 bg-transparent px-2 py-1 text-sm dark:border-navy-700"
            aria-label="Conversation folder"
          >
            <option value="">All folders</option>
            {folders.map((folder) => (
              <option key={folder.id} value={folder.id}>{folder.name}</option>
            ))}
          </select>
          <button
            type="button"
            className="rounded-lg border border-slate-200 px-2 text-xs dark:border-navy-700"
            onClick={async () => {
              const name = window.prompt('Folder name')
              if (!name) return
              await apiJson('/api/conversations/folders', 'POST', { name })
              setFolders(await api<Folder[]>('/api/conversations/folders'))
            }}
          >
            New
          </button>
        </div>
        <button
          type="button"
          className="mb-3 rounded-xl bg-electric px-3 py-2 text-sm font-medium text-navy-950"
          onClick={() => {
            setActiveId(null)
            setConversation(null)
            setStreaming('')
            setHistoryOpen(true)
          }}
        >
          New chat
        </button>
        <div className="min-h-0 flex-1 space-y-1 overflow-auto">
          {conversations.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => void openConversation(item.id)}
              className={`w-full rounded-xl px-3 py-2 text-left text-sm ${
                item.id === activeId ? 'bg-electric/15 text-electric' : 'hover:bg-slate-100 dark:hover:bg-navy-800'
              }`}
            >
              <span className="block truncate font-medium">{item.title}</span>
              <span className="text-xs text-slate-500">{item.provider}</span>
            </button>
          ))}
        </div>
      </section>

      <section className="flex min-h-0 min-w-0 flex-col rounded-2xl border border-slate-200 bg-white dark:border-navy-700 dark:bg-navy-900">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-3 dark:border-navy-700">
          <div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                className="rounded-lg border border-slate-200 px-2 py-1 text-xs lg:hidden dark:border-navy-700"
                onClick={() => setHistoryOpen((value) => !value)}
              >
                {historyOpen ? 'Hide history' : 'History'}
              </button>
              <h1 className="font-semibold">{conversation?.title ?? 'New conversation'}</h1>
            </div>
            <p className="text-xs text-slate-500">
              {provider} / {model}
              {' '}
              <span className={`rounded-full px-2 py-0.5 text-[11px] ${replyMode === 'live' && provider !== 'demo' ? 'bg-emerald-500/15 text-emerald-600' : 'bg-amber-500/15 text-amber-700'}`}>
                {replyMode === 'live' && provider !== 'demo' && !demoNotice ? 'Live AI' : 'Demo / Simulated'}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              value={provider}
              onChange={(event) => {
                const next = event.target.value
                setProvider(next)
                const match = providers.find((item) => item.provider === next)
                setModel(match?.default_model || match?.models[0] || 'luna-demo')
              }}
              className="rounded-lg border border-slate-200 bg-transparent px-2 py-1 text-sm dark:border-navy-700"
              aria-label="AI provider"
            >
              {providers.map((item) => (
                <option key={item.provider} value={item.provider}>
                  {item.display_name}
                  {item.provider !== 'demo' && !item.configured ? ' (not configured)' : ''}
                </option>
              ))}
            </select>
            <select
              value={model}
              onChange={(event) => setModel(event.target.value)}
              className="rounded-lg border border-slate-200 bg-transparent px-2 py-1 text-sm dark:border-navy-700"
              aria-label="Model"
            >
              {(selectedProvider?.models ?? [model]).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
            {conversation && (
              <>
                <button type="button" className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-navy-800" onClick={() => void renameConversation()} aria-label="Rename conversation">
                  <Pencil size={16} />
                </button>
                <button
                  type="button"
                  className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-navy-800"
                  onClick={() => downloadUrl(`/api/conversations/${conversation.id}/export?format=markdown`, `${conversation.title}.md`)}
                  aria-label="Export Markdown"
                >
                  <Download size={16} />
                </button>
                <button
                  type="button"
                  className="rounded-lg px-2 py-1 text-xs hover:bg-slate-100 dark:hover:bg-navy-800"
                  onClick={() => downloadUrl(`/api/conversations/${conversation.id}/export?format=json`, `${conversation.title}.json`)}
                >
                  JSON
                </button>
                <button type="button" className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-navy-800" onClick={() => void deleteConversation()} aria-label="Delete conversation">
                  <Trash2 size={16} />
                </button>
              </>
            )}
          </div>
        </div>

        <div className="min-h-0 flex-1 space-y-4 overflow-auto p-4">
          {messages.map((message, index) => (
            <article
              key={message.id}
              ref={message.role === 'assistant' && index === messages.length - 1 ? latestAssistantRef : undefined}
              className={`max-w-3xl rounded-2xl px-4 py-3 ${
                message.role === 'user'
                  ? 'ml-auto bg-electric/15'
                  : 'bg-slate-100 dark:bg-navy-800'
              }`}
            >
              <div className="mb-1 flex items-center justify-between gap-2 text-xs text-slate-500">
                <span>
                  {message.role === 'user' ? 'You' : message.is_demo ? 'Luna · Demo / Simulated' : 'Luna · Live AI'}
                </span>
                {message.role === 'user' && (
                  <button
                    type="button"
                    className="hover:text-electric"
                    onClick={() => {
                      setEditingId(message.id)
                      setDraft(message.content)
                    }}
                  >
                    Edit
                  </button>
                )}
              </div>
              {message.role === 'assistant' ? <MarkdownView content={message.content} /> : <p className="whitespace-pre-wrap text-sm">{message.content}</p>}
            </article>
          ))}
          {streaming && (
            <article ref={latestAssistantRef} className="max-w-3xl rounded-2xl bg-slate-100 px-4 py-3 dark:bg-navy-800">
              <p className="mb-1 text-xs text-slate-500">{replyMode === 'live' && provider !== 'demo' ? 'Luna · Live AI' : 'Luna · Demo / Simulated'}</p>
              <MarkdownView content={streaming} />
            </article>
          )}
        </div>

        <form onSubmit={(event) => void onSubmit(event)} className="border-t border-slate-200 p-4 dark:border-navy-700">
          {error && <p className="mb-2 text-sm text-red-500">{error}</p>}
          {attachments.length > 0 && (
            <div className="mb-2 flex flex-wrap gap-2 text-xs text-slate-500">
              {attachments.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="rounded-full border border-slate-200 px-2 py-1 dark:border-navy-700"
                  onClick={() => setAttachments((current) => current.filter((entry) => entry.id !== item.id))}
                >
                  {item.original_name} ×
                </button>
              ))}
            </div>
          )}
          {editingId && <p className="mb-2 text-xs text-electric">Editing a previous message. Sending will regenerate later replies.</p>}
          <div className="flex flex-wrap items-end gap-2">
            <label className="cursor-pointer rounded-xl border border-slate-200 p-2 dark:border-navy-700" aria-label="Attach file">
              <Paperclip size={16} />
              <input
                type="file"
                className="hidden"
                accept=".txt,.md,.csv,.json,.pdf,.png,.jpg,.jpeg,.gif,.webp"
                multiple
                onChange={(event) => void onAttach(event.target.files)}
              />
            </label>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={onComposerKeyDown}
              rows={2}
              placeholder="Message Luna. Try /help in Demo Mode."
              className="min-h-[52px] min-w-0 flex-1 basis-[12rem] resize-y rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm dark:border-navy-700"
            />
            <button
              type="button"
              disabled={busy || !conversation}
              onClick={() => void send({ regenerate: true, text: conversation?.messages.filter((item) => item.role === 'user').at(-1)?.content })}
              className="shrink-0 rounded-xl border border-slate-200 p-2 disabled:opacity-40 dark:border-navy-700"
              aria-label="Regenerate response"
            >
              <RefreshCw size={16} />
            </button>
            <button type="submit" disabled={busy} className="shrink-0 rounded-xl bg-electric px-4 py-2 text-sm font-medium text-navy-950 disabled:opacity-50">
              {busy ? 'Sending…' : 'Send'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

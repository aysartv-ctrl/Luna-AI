const TOKEN_KEY = 'luna.apiToken'

export function getApiToken(): string {
  return localStorage.getItem(TOKEN_KEY) ?? ''
}

export function setApiToken(token: string): void {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

function headers(extra?: HeadersInit): Headers {
  const result = new Headers(extra)
  const token = getApiToken()
  if (token) result.set('Authorization', `Bearer ${token}`)
  return result
}

async function parseError(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: string }
    return data.detail || response.statusText
  } catch {
    return response.statusText
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: headers(init.headers),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  if (response.status === 204) return undefined as T
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return (await response.json()) as T
  }
  return (await response.text()) as T
}

export async function apiJson<T>(path: string, method: string, body?: unknown): Promise<T> {
  return api<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

export async function uploadFile(file: File) {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch('/api/files', {
    method: 'POST',
    headers: headers(),
    body: form,
  })
  if (!response.ok) throw new Error(await parseError(response))
  return response.json()
}

export type StreamHandlers = {
  onMeta?: (data: Record<string, unknown>) => void
  onToken?: (text: string) => void
  onDone?: (data: Record<string, unknown>) => void
  onError?: (detail: string) => void
}

export async function streamChat(body: unknown, handlers: StreamHandlers): Promise<void> {
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: headers({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(body),
  })
  if (!response.ok || !response.body) {
    throw new Error(await parseError(response))
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let eventName = 'message'

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n')
    buffer = parts.pop() ?? ''
    for (const line of parts) {
      if (line.startsWith('event:')) {
        eventName = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        const payload = JSON.parse(line.slice(5).trim()) as Record<string, unknown>
        if (eventName === 'meta') handlers.onMeta?.(payload)
        if (eventName === 'token') handlers.onToken?.(String(payload.text ?? ''))
        if (eventName === 'done') handlers.onDone?.(payload)
        if (eventName === 'error') handlers.onError?.(String(payload.detail ?? 'Stream failed'))
      }
    }
  }
}

export function downloadUrl(path: string, filename: string): void {
  fetch(path, { headers: headers() })
    .then(async (response) => {
      if (!response.ok) throw new Error(await parseError(response))
      return response.blob()
    })
    .then((blob) => {
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      link.click()
      URL.revokeObjectURL(url)
    })
    .catch((error: unknown) => {
      window.alert(error instanceof Error ? error.message : 'Download failed')
    })
}

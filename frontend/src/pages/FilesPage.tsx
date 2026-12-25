import { useEffect, useState } from 'react'
import { api, uploadFile } from '../api'
import type { Attachment } from '../types'

export function FilesPage() {
  const [files, setFiles] = useState<Attachment[]>([])
  const [error, setError] = useState('')

  async function load() {
    setFiles(await api<Attachment[]>('/api/files'))
  }

  useEffect(() => {
    load().catch((err: unknown) => setError(err instanceof Error ? err.message : 'Failed to load files'))
  }, [])

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Files</h1>
      <p className="text-sm text-slate-500">Uploads are validated by type, size, and content. Secret files are never accepted.</p>
      {error && <p className="text-sm text-red-500">{error}</p>}
      <input
        type="file"
        accept=".txt,.md,.csv,.json,.pdf,.png,.jpg,.jpeg,.gif,.webp"
        onChange={async (event) => {
          const file = event.target.files?.[0]
          if (!file) return
          try {
            await uploadFile(file)
            await load()
          } catch (err) {
            setError(err instanceof Error ? err.message : 'Upload failed')
          }
        }}
      />
      <ul className="space-y-2">
        {files.map((file) => (
          <li key={file.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-navy-700 dark:bg-navy-900">
            <span>{file.original_name} · {file.size_bytes} bytes</span>
            <button
              type="button"
              className="text-red-500"
              onClick={async () => {
                await api(`/api/files/${file.id}`, { method: 'DELETE' })
                await load()
              }}
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

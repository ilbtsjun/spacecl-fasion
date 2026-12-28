import { http } from '@/api/http'

export async function streamChat(
  sessionId: string,
  content: string,
  onEvent: (name: string, data: any) => void,
  signal?: AbortSignal
) {
  const { data } = await http.post<ReadableStream<BufferSource>>(
    `/chat/sessions/${sessionId}/messages`,
    { content },
    {
      adapter: 'fetch',
      responseType: 'stream',
      timeout: 90000,
      signal,
    }
  )

  const reader = data.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''

  try {
    while (!signal?.aborted) {
      const { value, done } = await reader.read()
      if (done || signal?.aborted) break

      buffer += value
      const events = buffer.split('\n\n')
      buffer = events.pop() ?? ''

      for (const event of events) {
        if (signal?.aborted) break

        const [name = '', body = ''] = event.split('\ndata: ')
        if (!body) continue

        onEvent(name.replace('event: ', ''), JSON.parse(body))
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
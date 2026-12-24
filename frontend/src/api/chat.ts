import { http } from '@/api/http'

export async function streamChat(
  sessionId: string,
  content: string,
  onEvent: (name: string, data: any) => void
) {
  const { data } = await http.post<ReadableStream<BufferSource>>(
    `/chat/sessions/${sessionId}/messages`,
    { content },
    { adapter: 'fetch', responseType: 'stream', timeout: 90000 }
  )

  const reader = data.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break

    buffer += value
    const events = buffer.split('\n\n')
    buffer = events.pop() ?? ''

    for (const event of events) {
      const [name = '', body = ''] = event.split('\ndata: ')
      onEvent(name.replace('event: ', ''), JSON.parse(body))
    }
  }
}

const BASE = import.meta.env.VITE_API_BASE || (import.meta.env.PROD ? '' : '/api')

export async function streamChat({ sessionId, message, signal, onDelta }) {
  const response = await fetch(`${BASE}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
    signal,
  })
  if (!response.ok) {
    let detail = ''
    try { detail = (await response.json()).detail } catch { detail = await response.text() }
    throw new Error(detail || `请求失败（${response.status}）`)
  }
  if (!response.body) throw new Error('服务器没有返回流式内容')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    onDelta(decoder.decode(value, { stream: true }))
  }
  const tail = decoder.decode()
  if (tail) onDelta(tail)
}

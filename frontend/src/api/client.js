const BASE = import.meta.env.VITE_API_BASE || (import.meta.env.PROD ? '' : '/api')

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
  })
  if (!response.ok) {
    let detail = ''
    try {
      detail = (await response.json()).detail
    } catch {
      detail = await response.text()
    }
    const error = new Error(detail || `请求失败（${response.status}）`)
    error.status = response.status
    throw error
  }
  return response.status === 204 ? null : response.json()
}

export const api = {
  listSessions: () => request('/sessions'),
  listMessages: (id, keyword = '') => {
    const query = keyword ? `?keyword=${encodeURIComponent(keyword)}` : ''
    return request(`/sessions/${encodeURIComponent(id)}/messages${query}`)
  },
  createSession: (id) => request(`/sessions/${encodeURIComponent(id)}`, { method: 'POST' }),
  deleteSession: (id) => request(`/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  chat: (sessionId, message) => request('/chat', {
    method: 'POST',
    body: JSON.stringify({ session_id: sessionId, message }),
  }),
  agent: (sessionId, message, signal) => request('/agent', {
    method: 'POST',
    signal,
    body: JSON.stringify({ session_id: sessionId, message }),
  }),
}

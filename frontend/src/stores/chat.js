import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { api } from '../api/client'
import { streamChat } from '../api/stream'

export const useChatStore = defineStore('chat', () => {
  const sessions = ref([])
  const activeId = ref('')
  const messages = ref([])
  const loading = ref(false)
  const error = ref('')
  const steps = ref([])
  const sources = ref([])
  let activeController = null

  const activeSession = computed(() => sessions.value.find((item) => item.id === activeId.value))

  async function loadSessions() {
    const data = await api.listSessions()
    sessions.value = (data.sessions || []).map((id) => ({ id }))
  }

  async function loadMessages(id) {
    activeId.value = id
    messages.value = []
    steps.value = []
    sources.value = []
    loading.value = true
    error.value = ''
    try {
      const data = await api.listMessages(id)
      messages.value = data.messages || []
    } catch (exception) {
      if (exception.status !== 404) error.value = exception.message
    } finally {
      loading.value = false
    }
  }

  function createLocalSession(id = crypto.randomUUID()) {
    if (!sessions.value.some((item) => item.id === id)) sessions.value.unshift({ id })
    activeId.value = id
    messages.value = []
    steps.value = []
    sources.value = []
    return id
  }

  async function removeSession(id) {
    await api.deleteSession(id)
    sessions.value = sessions.value.filter((item) => item.id !== id)
    if (activeId.value === id) {
      activeId.value = sessions.value[0]?.id || ''
      messages.value = []
    }
  }

  async function send(text, useAgent = false) {
    const content = text.trim()
    if (!content || loading.value) return
    const id = activeId.value || createLocalSession()
    if (!sessions.value.some((item) => item.id === id)) createLocalSession(id)

    messages.value.push({ role: 'user', content })
    const assistant = { role: 'assistant', content: '' }
    messages.value.push(assistant)
    loading.value = true
    error.value = ''
    steps.value = []
    sources.value = []
    activeController = new AbortController()
    try {
      if (useAgent) {
        const data = await api.agent(id, content, activeController.signal)
        assistant.content = data.reply || ''
        steps.value = data.steps || []
        sources.value = data.sources || []
      } else {
        await streamChat({
          sessionId: id,
          message: content,
          signal: activeController.signal,
          onDelta: (delta) => { assistant.content += delta },
        })
      }
    } catch (exception) {
      messages.value.pop()
      error.value = exception.name === 'AbortError' ? '已停止生成' : exception.message
    } finally {
      loading.value = false
      activeController = null
    }
  }

  function stop() {
    activeController?.abort()
  }

  return {
    sessions, activeId, messages, loading, error, steps, sources, activeSession,
    loadSessions, loadMessages, createLocalSession, removeSession, send, stop,
  }
})

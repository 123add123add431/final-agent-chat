import { setActivePinia, createPinia } from 'pinia'
import { useChatStore } from './chat'

const mocks = vi.hoisted(() => ({
  listSessions: vi.fn(),
  listMessages: vi.fn(),
  deleteSession: vi.fn(),
  chat: vi.fn(),
  agent: vi.fn(),
  streamChat: vi.fn(),
}))

vi.mock('../api/client', () => ({
  api: {
    listSessions: mocks.listSessions,
    listMessages: mocks.listMessages,
    deleteSession: mocks.deleteSession,
    chat: mocks.chat,
    agent: mocks.agent,
  },
}))

vi.mock('../api/stream', () => ({
  streamChat: mocks.streamChat,
}))

describe('chat store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    mocks.listSessions.mockResolvedValue({ sessions: ['old-session'] })
    mocks.listMessages.mockResolvedValue({ session_id: 'old-session', messages: [] })
    mocks.deleteSession.mockResolvedValue(null)
    mocks.agent.mockResolvedValue({
      reply: '联网回答',
      steps: [{ type: 'search', query: 'Vue 3', count: 2 }],
      sources: [{ title: 'Vue', url: 'https://vuejs.org' }],
    })
  })

  it('loads and manages sessions', async () => {
    const store = useChatStore()
    await store.loadSessions()
    expect(store.sessions).toEqual([{ id: 'old-session' }])

    store.createLocalSession('new-session')
    expect(store.activeId).toBe('new-session')
    await store.removeSession('new-session')
    expect(mocks.deleteSession).toHaveBeenCalledWith('new-session')
    expect(store.sessions).toEqual([{ id: 'old-session' }])
  })

  it('sends normal chat and appends streaming deltas', async () => {
    mocks.streamChat.mockImplementation(async ({ onDelta }) => {
      onDelta('第一段')
      onDelta('第二段')
    })
    const store = useChatStore()
    store.createLocalSession('stream-session')

    await store.send('你好', false)

    expect(mocks.streamChat).toHaveBeenCalledWith(expect.objectContaining({
      sessionId: 'stream-session',
      message: '你好',
    }))
    expect(store.messages).toEqual([
      { role: 'user', content: '你好' },
      { role: 'assistant', content: '第一段第二段' },
    ])
    expect(store.loading).toBe(false)
  })

  it('uses Agent mode and stores steps and sources', async () => {
    const store = useChatStore()
    store.createLocalSession('agent-session')

    await store.send('Vue 最新版本', true)

    expect(mocks.agent).toHaveBeenCalledWith('agent-session', 'Vue 最新版本', expect.any(AbortSignal))
    expect(store.messages[1].content).toBe('联网回答')
    expect(store.steps[0].query).toBe('Vue 3')
    expect(store.sources[0].url).toBe('https://vuejs.org')
  })

  it('removes the empty assistant message after a failed send', async () => {
    mocks.streamChat.mockRejectedValue(new Error('网络断开'))
    const store = useChatStore()
    store.createLocalSession('error-session')

    await store.send('测试', false)

    expect(store.messages).toEqual([{ role: 'user', content: '测试' }])
    expect(store.error).toBe('网络断开')
  })
})

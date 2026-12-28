<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'

const route = useRoute()
const router = useRouter()
const chat = useChatStore()
const draft = ref('')
const useAgent = ref(false)
const messageList = ref(null)

function scrollToBottom() {
  nextTick(() => {
    if (messageList.value) messageList.value.scrollTop = messageList.value.scrollHeight
  })
}

async function selectSession(id) {
  await router.push({ name: 'chat', params: { sessionId: id } })
}

async function newSession() {
  const id = chat.createLocalSession()
  await router.push({ name: 'chat', params: { sessionId: id } })
}

async function send() {
  const text = draft.value
  draft.value = ''
  await chat.send(text, useAgent.value)
  scrollToBottom()
}

async function syncRoute() {
  const id = route.params.sessionId
  if (id) {
    if (!chat.sessions.some((item) => item.id === id)) chat.sessions.unshift({ id })
    await chat.loadMessages(id)
  } else if (!chat.activeId) {
    await newSession()
  }
}

onMounted(syncRoute)
watch(() => route.params.sessionId, syncRoute)
watch(() => chat.messages.length, scrollToBottom)
</script>

<template>
  <section class="chat-layout">
    <aside class="panel session-panel">
      <div class="panel-heading"><h2>会话</h2><button class="icon-button" title="新建会话" @click="newSession">＋</button></div>
      <button class="new-session" @click="newSession">新建会话</button>
      <div v-if="!chat.sessions.length" class="muted empty-small">还没有会话</div>
      <button
        v-for="session in chat.sessions"
        :key="session.id"
        class="session-item"
        :class="{ active: session.id === chat.activeId }"
        @click="selectSession(session.id)"
      >
        {{ session.id.slice(0, 12) }}
      </button>
    </aside>

    <section class="panel chat-panel">
      <div class="chat-heading"><div><h1>智能对话</h1><p class="muted">{{ useAgent ? 'Agent 模式 · 将按需搜索' : '普通聊天模式' }}</p></div><label class="switch"><input v-model="useAgent" type="checkbox"><span>Agent</span></label></div>
      <div ref="messageList" class="message-list">
        <div v-if="!chat.messages.length && !chat.loading" class="welcome"><strong>你好，我是 Agent Chat。</strong><span>输入问题开始对话，开启 Agent 可使用搜索工具。</span></div>
        <div v-for="(message, index) in chat.messages" :key="`${index}-${message.role}`" class="message" :class="message.role">
          <div class="message-role">{{ message.role === 'user' ? '你' : '助手' }}</div>
          <div class="bubble">{{ message.content || (chat.loading && message.role === 'assistant' ? '正在思考…' : '') }}</div>
        </div>
        <div v-if="chat.steps.length" class="agent-info">
          <div v-for="(step, index) in chat.steps" :key="index">已搜索：{{ step.query }}（{{ step.count }} 条）</div>
          <a v-for="source in chat.sources" :key="source.url" :href="source.url" target="_blank" rel="noopener">{{ source.title || source.url }}</a>
        </div>
      </div>
      <p v-if="chat.error" class="error-text">{{ chat.error }}</p>
      <form class="composer" @submit.prevent="send">
        <textarea v-model="draft" :disabled="chat.loading" rows="2" placeholder="输入消息，按 Ctrl+Enter 发送" @keydown.ctrl.enter.prevent="send" />
        <button v-if="chat.loading" class="stop-button" type="button" @click="chat.stop">停止</button>
        <button v-else class="primary-button" type="submit" :disabled="!draft.trim()">发送</button>
      </form>
    </section>
  </section>
</template>

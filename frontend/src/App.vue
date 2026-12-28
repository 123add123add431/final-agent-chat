<script setup>
import { onMounted } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { useChatStore } from './stores/chat'

const chat = useChatStore()

onMounted(async () => {
  try {
    await chat.loadSessions()
  } catch (exception) {
    chat.error = exception.message
  }
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <RouterLink class="brand" to="/chat">Agent Chat</RouterLink>
      <nav>
        <RouterLink to="/chat">聊天</RouterLink>
        <RouterLink to="/sessions">会话管理</RouterLink>
      </nav>
    </header>
    <main class="page-wrap"><RouterView /></main>
  </div>
</template>

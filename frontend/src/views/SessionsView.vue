<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'

const router = useRouter()
const chat = useChatStore()

onMounted(() => chat.loadSessions())

async function openSession(id) {
  await router.push({ name: 'chat', params: { sessionId: id } })
}

async function remove(id) {
  if (window.confirm('确定删除这个会话吗？')) await chat.removeSession(id)
}
</script>

<template>
  <section class="panel sessions-page">
    <h1>会话管理</h1>
    <p class="muted">历史会话保存在后端 SQLite 数据库中，服务重启后仍然可读取。</p>
    <div v-if="!chat.sessions.length" class="empty-state">暂无会话</div>
    <div v-for="session in chat.sessions" :key="session.id" class="session-row">
      <button class="link-button" @click="openSession(session.id)">{{ session.id }}</button>
      <button class="danger-button" @click="remove(session.id)">删除</button>
    </div>
  </section>
</template>

import { expect, test } from '@playwright/test'

async function mockBackend(page) {
  await page.route('**/api/sessions', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({ json: { sessions: ['existing-session'] } })
    } else {
      await route.continue()
    }
  })
  await page.route('**/api/sessions/existing-session/messages**', async (route) => {
    await route.fulfill({ json: { session_id: 'existing-session', messages: [] } })
  })
  await page.route('**/api/chat/stream', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/plain; charset=utf-8',
      body: '第一段第二段',
    })
  })
  await page.route('**/api/agent', async (route) => {
    await route.fulfill({
      json: {
        session_id: 'existing-session',
        reply: '这是 Agent 的回答',
        steps: [{ type: 'search', query: 'Vue 3 最新信息', count: 2 }],
        sources: [{ title: 'Vue 官方文档', url: 'https://vuejs.org' }],
      },
    })
  })
}

test('普通聊天显示流式回复', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/chat/existing-session')

  await expect(page.getByRole('heading', { name: '智能对话' })).toBeVisible()
  await page.locator('textarea').fill('你好')
  await page.getByRole('button', { name: '发送' }).click()

  await expect(page.locator('.bubble').last()).toHaveText('第一段第二段')
})

test('Agent 模式显示回答、搜索步骤和来源', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/chat/existing-session')

  await page.getByText('Agent', { exact: true }).click()
  await page.locator('textarea').fill('Vue 3 最新信息')
  await page.getByRole('button', { name: '发送' }).click()

  await expect(page.locator('.bubble').last()).toHaveText('这是 Agent 的回答')
  await expect(page.getByText('已搜索：Vue 3 最新信息（2 条）')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Vue 官方文档' })).toHaveAttribute('href', 'https://vuejs.org')
})

test('会话管理可以打开并删除会话', async ({ page }) => {
  await mockBackend(page)
  await page.route('**/api/sessions/existing-session', async (route) => {
    if (route.request().method() === 'DELETE') await route.fulfill({ status: 204 })
    else await route.continue()
  })
  page.on('dialog', (dialog) => dialog.accept())
  await page.goto('/sessions')

  await expect(page.getByRole('button', { name: 'existing-session' })).toBeVisible()
  await page.getByRole('button', { name: '删除' }).click()
  await expect(page.getByText('暂无会话')).toBeVisible()
})

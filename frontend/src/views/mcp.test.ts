import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { Api } from '../api/api'
import { demoApi } from '../api/demo'
import { clearData, put } from '../lib/data'
import McpView from './McpView.vue'

beforeEach(() => { clearData() })

async function open(edit: Partial<Api> = {}) {
  const api = { ...demoApi(0), ...edit }
  api.on('mcp', (mcp) => put(api, 'mcp', mcp))
  const page = mount(McpView, { global: { provide: { [apiKey as symbol]: api } } })
  const toggle = (name: string) => page.findAll('label.switch').find((label) => label.text().startsWith(name))!.get<HTMLInputElement>('input')
  await vi.waitFor(() => expect(page.find('label.switch').exists()).toBe(true))
  return { page, toggle }
}
const settle = async () => { await new Promise((done) => setTimeout(done, 20)); await flushPromises() }

test('starts off, and each level has its own switch', async () => {
  const { page, toggle } = await open()
  expect(page.text()).toContain('Off. No agent can connect.')
  await toggle('MCP connections').setValue(true)
  await settle()
  expect(page.text()).toContain('Agents may use 2 of 6 tools')
  expect(toggle('Switch one plug').element.disabled).toBe(true)
  await toggle('Switch power').setValue(true)
  await settle()
  expect([toggle('Switch one plug').element.disabled, toggle('Switch one plug').element.checked, toggle('Switch all plugs').element.checked]).toEqual([false, true, false])
  await toggle('Switch one plug').setValue(false)
  await settle()
  expect(page.text()).toContain('Agents may use 2 of 6 tools')
})

test('a refused change moves the switch back', async () => {
  const { toggle } = await open({ setMcp: async () => { throw new Error('No') } })
  await toggle('MCP connections').setValue(true)
  await settle()
  expect(toggle('MCP connections').element.checked).toBe(false)
})

import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { Api, Plug } from '../api/api'
import { demoApi } from '../api/demo'
import type { DemoCase } from '../api/demo'
import { clearData, put } from '../lib/data'
import PlugCard from '../plugs/PlugCard.vue'
import { createAppRouter } from '../router'
import { createMemoryHistory } from 'vue-router'
import DevicesView from './DevicesView.vue'

// jsdom has none of these, and the app wraps them while it loads.
vi.hoisted(() => {
  globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} }
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true }
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false }
  HTMLElement.prototype.animate ??= (() => ({ finished: Promise.resolve(), cancel() {} })) as never
})
beforeEach(() => { clearData() })
afterEach(() => { document.body.innerHTML = '' })

async function open(sample: DemoCase, edit: Partial<Api> = {}) {
  const api = { ...demoApi(0, sample), ...edit }
  api.on('state', (state) => put(api, 'state', state))
  const router = createAppRouter(api, createMemoryHistory())
  const page = mount(DevicesView, { attachTo: document.body, global: { plugins: [router], provide: { [apiKey as symbol]: api } } })
  await vi.waitFor(() => expect(page.find('.skeleton').exists()).toBe(false))
  await flushPromises()
  return { api, page }
}
const buttons = (page: { findAll: (name: string) => { text(): string }[] }) => page.findAll('button').map((button) => button.text())

test('without a login the page shows the reason and a button, and opens no dialog by itself', async () => {
  const { page } = await open('signed-out')
  expect(page.text()).toContain('Plugs not connected')
  expect(buttons(page)).toContain('Connect plugs')
  expect(document.querySelector('dialog[open]')).toBeNull()
  expect(page.findAll('input[role=switch]').every((input) => input.attributes('disabled') !== undefined)).toBe(true)
  await page.findAll('button').find((button) => button.text() === 'Connect plugs')!.trigger('click')
  await flushPromises()
  expect(document.querySelector('dialog[open]')?.textContent).toContain('Windows Credential Manager')
})

test('signed in without plugs offers a scan', async () => {
  const { page } = await open('empty')
  expect(page.text()).toContain('No plug found')
  expect(buttons(page)).toContain('Scan')
  expect(page.text()).not.toContain('Plugs not connected')
})

test('plugs that do not answer stay visible, with a hint', async () => {
  const { page } = await open('offline')
  expect(page.findAll('.plug-card')).toHaveLength(4)
  expect(page.text()).toContain('No plug answers')
})

test('turning everything off asks first', async () => {
  const setAllPower = vi.fn(async () => {})
  const { page } = await open('plugs', { setAllPower })
  await page.findAll('button').find((button) => button.text() === 'Turn all off')!.trigger('click')
  await flushPromises()
  expect(setAllPower).not.toHaveBeenCalled()
  expect(document.querySelector('dialog[open]')?.textContent).toContain('loses power')
})

const plug: Plug = { ip: '1', name: 'Desk', model: 'P110', online: true, on: true, watts: 34.8, pending: false, todayWh: 420, timer: null, color: 0 }
function card(next: Partial<Plug> = {}, setPower = vi.fn(async () => {})) {
  const api = { ...demoApi(0), setPower }
  const page = mount(PlugCard, { props: { plug: { ...plug, ...next }, connected: true }, global: { plugins: [createAppRouter(api, createMemoryHistory())], provide: { [apiKey as symbol]: api } } })
  return { page, setPower, toggle: page.get<HTMLInputElement>('input[role=switch]') }
}

test('a card shows pending, offline and timer', () => {
  expect(card({ pending: true, on: false }).page.text()).toContain('Turning off…')
  expect(card({ pending: true }).toggle.element.disabled).toBe(true)
  const offline = card({ online: false, watts: null })
  expect([offline.page.text().includes('Offline'), offline.toggle.element.disabled]).toEqual([true, true])
  expect(card({ timer: { at: 1_800_000_000, on: false } }).page.text()).toMatch(/Turns off at \d/)
})

test('the switch asks for the change and stays until the app confirms it', async () => {
  const { page, setPower, toggle } = card()
  await toggle.setValue(false)
  expect(setPower).toHaveBeenCalledWith('1', false)
  expect(toggle.element.checked).toBe(true)
  await page.setProps({ plug: { ...plug, on: false, pending: true } })
  expect(toggle.element.checked).toBe(false)
})

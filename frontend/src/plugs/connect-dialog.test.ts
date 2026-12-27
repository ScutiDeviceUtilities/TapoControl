import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import { demoApi } from '../api/demo'
import { clearData, put } from '../lib/data'
import ConnectPlugsDialog from './ConnectPlugsDialog.vue'

// jsdom has none of these, and the app wraps them while it loads.
vi.hoisted(() => {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true }
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false }
  HTMLElement.prototype.animate ??= (() => ({ finished: Promise.resolve(), cancel() {} })) as never
})
beforeEach(() => { clearData() })

async function start() {
  const api = demoApi(0, 'signed-out')
  api.signIn = vi.fn(api.signIn)
  api.on('state', (state) => put(api, 'state', state))
  put(api, 'state', await api.getState())
  const page = mount(ConnectPlugsDialog, { attachTo: document.body, props: { open: false }, global: { provide: { [apiKey as symbol]: api } } })
  await page.setProps({ open: true })
  await flushPromises()
  const submit = async (email: string, password: string) => {
    await page.get('input[type=email]').setValue(email)
    await page.get('input[type=password]').setValue(password)
    await page.get('form').trigger('submit')
  }
  return { api, page, submit }
}

test('empty fields are named and nothing is sent', async () => {
  const { api, page, submit } = await start()
  await submit('', '')
  expect(page.findAll('.field-error').map((line) => line.text())).toEqual(['Enter the email of your Tapo account.', 'Enter your Tapo password.', ''])
  expect(api.signIn).not.toHaveBeenCalled()
  page.unmount()
})

test('a refused login keeps the dialog open with the reason, a good one closes it', async () => {
  const { page, submit } = await start()
  await submit('me@example.com', 'wrong')
  await vi.waitFor(() => expect(page.get('[role=alert]').text()).toContain('Login failed'))
  expect(page.emitted('update:open')).toBeUndefined()
  await vi.waitFor(() => expect(page.get('button[type=submit]').attributes('data-pressing')).toBeUndefined(), 4000)
  await submit('me@example.com', 'right')
  await vi.waitFor(() => expect(page.emitted('update:open')).toEqual([[false]]), 4000)
  page.unmount()
})

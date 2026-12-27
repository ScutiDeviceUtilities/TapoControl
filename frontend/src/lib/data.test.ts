import { flushPromises, mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import { createWebHashHistory } from 'vue-router'
import { expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { Api, AppState, Plug } from '../api/api'
import { demoApi } from '../api/demo'
import { createAppRouter } from '../router'
import { change, clearData, dataOf, prefetch, refresh, useData } from './data'
import { trackIntent } from './intent'

const plug = (ip: string, on = false) => ({ ip, on }) as Plug
const stateOf = (...plugs: Plug[]) => ({ plugs }) as AppState
const turnOn = (ip: string) => ({ plugs }: AppState) => stateOf(...plugs.map((one) => one.ip === ip ? { ...one, on: true } : one))
function later<T>() {
  const calls: { resolve: (value: T) => void; reject: (error: Error) => void }[] = []
  return { calls, run: vi.fn(() => new Promise<T>((resolve, reject) => { calls.push({ resolve, reject }) })) }
}
function start() {
  const list = later<AppState>()
  const api: Api = { ...demoApi(0), getState: list.run }
  const on = () => dataOf(api, 'state').value?.plugs.filter((one) => one.on).map(({ ip }) => ip)
  return { api, list, on }
}
const Page = defineComponent(() => {
  const { data } = useData('state')
  return () => h('p', data.value ? data.value.plugs.map(({ ip }) => ip).join() : 'loading')
})
const open = (api: Api) => mount(Page, { global: { provide: { [apiKey as symbol]: api } } })

test('a change shows at once, and goes back alone when the server refuses it', async () => {
  const { api, list, on } = start()
  prefetch(api, 'state')
  list.calls[0].resolve(stateOf(plug('a'), plug('b')))
  await flushPromises()
  const saves = later<void>()
  const first = change(api, 'state', turnOn('a'), saves.run)
  const second = change(api, 'state', turnOn('b'), saves.run)
  expect(on()).toEqual(['a', 'b'])
  saves.calls[0].reject(new Error('No'))
  await expect(first).rejects.toThrow('No')
  expect(on()).toEqual(['b'])
  saves.calls[1].resolve()
  await second
  expect(on()).toEqual(['b'])
})

test('an answer from before a change does not undo it', async () => {
  const { api, list, on } = start()
  prefetch(api, 'state')
  list.calls[0].resolve(stateOf(plug('a')))
  await flushPromises()
  void refresh(api, 'state')
  await change(api, 'state', turnOn('a'), async () => {})
  list.calls[1].resolve(stateOf(plug('a')))
  await flushPromises()
  expect(on()).toEqual(['a'])
  list.calls[2].resolve(stateOf(plug('a', true)))
  await flushPromises()
  expect(on()).toEqual(['a'])
})

test('a page that opens again shows the last data and loads behind it; sign-out forgets it', async () => {
  const { api, list } = start()
  prefetch(api, 'state')
  const page = open(api)
  expect(list.run).toHaveBeenCalledTimes(1)
  list.calls[0].resolve(stateOf(plug('a')))
  await flushPromises()
  expect(page.text()).toBe('a')
  page.unmount()
  const again = open(api)
  expect(again.text()).toBe('a')
  list.calls[1].resolve(stateOf(plug('b')))
  await flushPromises()
  expect(again.text()).toBe('b')
  clearData()
  expect(open(api).text()).toBe('loading')
})

test('hovering a link loads the data of its page once', () => {
  const { api } = start()
  const settings = vi.spyOn(api, 'getSettings')
  trackIntent(createAppRouter(api, createWebHashHistory()), api)
  document.body.innerHTML = '<a href="#/settings"><b>Settings</b></a><a href="#/energy">Energy</a>'
  const hover = (selector: string) => document.querySelector(selector)!.dispatchEvent(new Event('pointerover', { bubbles: true }))
  hover('a:last-child')
  expect(settings).not.toHaveBeenCalled()
  hover('b')
  hover('b')
  expect(settings).toHaveBeenCalledTimes(1)
})

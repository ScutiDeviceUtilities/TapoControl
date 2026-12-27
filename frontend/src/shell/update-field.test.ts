import { mount } from '@vue/test-utils'
import { beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { Api } from '../api/api'
import { demoApi } from '../api/demo'
import { clearData } from '../lib/data'
import UpdateField from './UpdateField.vue'

beforeEach(() => { clearData() })

async function check(edit: Partial<Api>) {
  const field = mount(UpdateField, { global: { provide: { [apiKey as symbol]: { ...demoApi(0), ...edit } } }, attachTo: document.body })
  await field.get('button').trigger('click')
  return field
}

test('a newer version offers the download page', async () => {
  const openRelease = vi.fn(async () => {})
  const field = await check({ checkUpdate: async () => ({ latest: '9.0.0', newer: true }), openRelease })
  await vi.waitFor(() => expect(field.text()).toContain('Version 9.0.0 is available.'))
  await field.findAll('button')[1]!.trigger('click')
  expect(openRelease).toHaveBeenCalledOnce()
})

test('the newest version offers nothing', async () => {
  const field = await check({ checkUpdate: async () => ({ latest: '0.1.1', newer: false }) })
  await vi.waitFor(() => expect(field.text()).toContain('You have the newest version.'))
  expect(field.findAll('button')).toHaveLength(1)
})

test('a failed check says why', async () => {
  const field = await check({ checkUpdate: async () => { throw new Error('No') } })
  await vi.waitFor(() => expect(field.get('[role=alert]').text()).not.toBe(''))
})

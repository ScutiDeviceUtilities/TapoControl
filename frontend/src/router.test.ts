import { expect, test } from 'vitest'
import { createMemoryHistory } from 'vue-router'
import { demoApi } from './api/demo'
import { NAV } from './app.config'
import { createAppRouter, failed } from './router'

function start() {
  const api = demoApi(0)
  const router = createAppRouter(api, createMemoryHistory())
  const go = async (path: string) => {
    await router.push(path)
    return router.currentRoute.value.fullPath
  }
  return { api, router, go }
}

test('every navigation item has a page', () => {
  const { router } = start()
  for (const { to } of NAV) expect(router.resolve(to).name, to).not.toBe('not-found')
})

test('an app that does not answer shows an error, and a new try opens the page', async () => {
  const { api, router, go } = start()
  const { getState } = api
  api.getState = async () => { throw new Error('The app took too long to answer.') }
  await go('/settings')
  expect(failed.value).toEqual({ to: '/settings', message: 'The app took too long to answer.' })
  api.getState = getState
  await router.replace({ path: failed.value!.to, force: true })
  expect(router.currentRoute.value.path).toBe('/settings')
  expect(failed.value).toBeUndefined()
})

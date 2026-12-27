import { shallowRef } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import type { Router, RouterHistory } from 'vue-router'
import type { Api } from './api/api'
import { APP } from './app.config'
import { refresh } from './lib/data'
import { errorText } from './lib/format'
import { routes } from './routes'

export const failed = shallowRef<{ to: string; message: string }>()

// Hash addresses need no server rules.
export function createAppRouter(api: Api, history: RouterHistory = createWebHashHistory()): Router {
  const router = createRouter({ history, routes })
  let ready = false

  router.beforeEach(async (to) => {
    if (ready) return true
    try {
      await refresh(api, 'state')
      return ready = true
    } catch (caught) {
      failed.value = { to: to.fullPath, message: errorText(caught) }
      document.documentElement.classList.remove('hydrating')
      return false
    }
  })
  router.afterEach((to, _from, failure) => {
    document.documentElement.classList.remove('hydrating')
    if (failure) return
    failed.value = undefined
    document.title = `${to.meta.title} · ${APP.name}`
  })
  // Also a page file that did not load, when a page is imported lazily.
  router.onError((_error, to) => {
    document.documentElement.classList.remove('hydrating')
    failed.value = { to: to.fullPath, message: 'This page could not be loaded.' }
  })
  return router
}

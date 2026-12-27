import type { Router } from 'vue-router'
import type { Api } from '../api/api'
import { prefetch } from './data'

export function trackIntent(router: Router, api: Api) {
  const onIntent = ({ target }: Event) => {
    const address = target instanceof Element && target.closest('a[href^="#/"]')?.getAttribute('href')
    if (address) router.resolve(address.slice(1)).meta.data?.forEach((name) => prefetch(api, name))
  }
  for (const type of ['pointerover', 'pointerdown', 'focusin']) document.addEventListener(type, onIntent, { passive: true })
}

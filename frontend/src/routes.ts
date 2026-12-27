import type { RouteRecordRaw } from 'vue-router'
import { HOME } from './app.config'
import type { DataName } from './lib/data'
import DevicesView from './views/DevicesView.vue'
import EnergyView from './views/EnergyView.vue'
import McpView from './views/McpView.vue'
import MoreView from './views/MoreView.vue'
import NotFoundView from './views/NotFoundView.vue'
import OverviewView from './views/OverviewView.vue'
import SettingsView from './views/SettingsView.vue'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    data?: DataName[]
  }
}

export const routes: RouteRecordRaw[] = [
  { path: '/', redirect: HOME },
  { path: '/overview', component: OverviewView, meta: { title: 'Overview' } },
  { path: '/devices', component: DevicesView, meta: { title: 'Devices' } },
  { path: '/energy', component: EnergyView, meta: { title: 'Energy' } },
  { path: '/mcp', component: McpView, meta: { title: 'MCP', data: ['mcp'] } },
  { path: '/settings', component: SettingsView, meta: { title: 'Settings', data: ['settings', 'version'] } },
  { path: '/more', component: MoreView, meta: { title: 'More' } },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView, meta: { title: 'Page not found' } },
]

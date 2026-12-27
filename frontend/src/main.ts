import { createApp } from 'vue'
import '@fontsource-variable/inter'
import './styles/index.css'
import { apiKey, hostApi } from './api/api'
import { connectHost } from './api/host'
import App from './App.vue'
import { put } from './lib/data'
import { trackIntent } from './lib/intent'
import { createAppRouter } from './router'
import { trackKeyboard } from './ui/keyboard'
import { trackPlaceholders } from './ui/placeholders'
import { trackPressFocus } from './ui/press-focus'
import { trackSheetDrag } from './ui/sheet-drag'
import { trackTheme } from './ui/theme'

const host = await connectHost()
const api = host ? hostApi(host) : (await import('./api/demo')).demoApi()
api.on('state', (state) => put(api, 'state', state))
api.on('mcp', (mcp) => put(api, 'mcp', mcp))
const router = createAppRouter(api)

trackTheme()
trackPressFocus()
trackPlaceholders()
trackKeyboard()
trackSheetDrag()
trackIntent(router, api)
createApp(App).provide(apiKey, api).use(router).mount('#app')

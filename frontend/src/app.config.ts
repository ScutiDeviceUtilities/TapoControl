/** `key` prefixes what the app saves in the browser. */
export const APP = { name: 'TapoControl', key: 'tapo' }

export const HOME = '/devices'

/** Narrow windows show the first four in the bottom bar, the others on the More page. */
export const NAV = [
  { to: '/overview', label: 'Overview', icon: 'dashboard' },
  { to: '/devices', label: 'Devices', icon: 'plug' },
  { to: '/energy', label: 'Energy', icon: 'analysis' },
  { to: '/settings', label: 'Settings', icon: 'gear' },
  { to: '/mcp', label: 'MCP', icon: 'blocks' },
]

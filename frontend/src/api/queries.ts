import type { Api } from './api'

export const QUERIES = {
  state: (api: Api) => api.getState(),
  settings: (api: Api) => api.getSettings(),
  mcp: (api: Api) => api.getMcp(),
}

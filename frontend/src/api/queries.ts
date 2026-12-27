import type { Api } from './api'

export const QUERIES = {
  state: (api: Api) => api.getState(),
  settings: (api: Api) => api.getSettings(),
  version: (api: Api) => api.getVersion(),
  mcp: (api: Api) => api.getMcp(),
}

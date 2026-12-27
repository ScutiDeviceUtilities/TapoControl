<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import type { Mcp, McpClient } from '../api/api'
import { change, useData } from '../lib/data'
import { errorText } from '../lib/format'
import ConfirmDialog from '../ui/ConfirmDialog.vue'
import RetryButton from '../ui/RetryButton.vue'
import { toast } from '../ui/toast'
import { press } from '../ui/usePress'

const CLIENTS: { id: McpClient; label: string }[] = [{ id: 'claude', label: 'Copy for Claude Code' }, { id: 'codex', label: 'Copy for Codex' }, { id: 'json', label: 'Copy JSON' }]

const api = useApi()
const { data, error, restart } = useData('mcp')
const renewing = ref(false)

const status = computed(() => {
  const now = data.value
  if (!now?.enabled) return 'Off. No agent can connect.'
  if (now.error) return ''
  if (!now.running) return 'Starting…'
  const on = now.categories.filter((category) => category.on).flatMap(({ tools }) => tools.filter((tool) => tool.on)).length
  return `On. Agents may use ${on} of ${now.categories.flatMap(({ tools }) => tools).length} tools.`
})

/** The switch moves at once and goes back when the app refuses. */
async function swap(event: Event, update: (mcp: Mcp, on: boolean) => Mcp, save: (on: boolean) => Promise<void>) {
  const on = (event.target as HTMLInputElement).checked
  try { await change(api, 'mcp', (mcp) => update(mcp, on), () => save(on)) } catch (caught) { toast(errorText(caught), 'error') }
}
const swapAll = (event: Event) => swap(event, (mcp, on) => ({ ...mcp, enabled: on }), api.setMcp)
const swapCategory = (event: Event, id: string) => swap(event, (mcp, on) => ({ ...mcp, categories: mcp.categories.map((one) => one.id === id ? { ...one, on } : one) }), (on) => api.setMcpCategory(id, on))
const swapTool = (event: Event, name: string) => swap(event, (mcp, on) => ({ ...mcp, categories: mcp.categories.map((one) => ({ ...one, tools: one.tools.map((tool) => tool.name === name ? { ...tool, on } : tool) })) }), (on) => api.setMcpTool(name, on))

async function copy(event: Event, client: McpClient) {
  const result = await press(event.currentTarget as HTMLElement, () => api.copyMcp(client), { done: 'Copied' })
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">MCP connections</h2>
    <p v-if="error" class="error" role="alert">{{ error }} <RetryButton :retry="restart" /></p>
    <template v-if="data">
      <section class="panel">
        <label class="switch"><span>MCP connections<span class="hint">AI agents on this computer can use the tools that are on below.</span></span><input type="checkbox" role="switch" :checked="data.enabled" @change="swapAll"></label>
        <p class="muted line" role="status">{{ status }}</p>
        <p v-if="data.enabled && data.error" class="error line" role="alert">{{ data.error }}</p>
      </section>
      <section class="panel">
        <div class="head">
          <div><h3>Connect an agent</h3><p class="muted line address">{{ data.url }}</p></div>
          <div class="row">
            <button v-for="client in CLIENTS" :key="client.id" class="secondary" type="button" @click="copy($event, client.id)">{{ client.label }}</button>
            <button class="secondary" type="button" @click="renewing = true">New key</button>
          </div>
        </div>
        <p class="hint line">Claude Code: run the copied command in a terminal. Codex: add the copied lines to config.toml. The copied text holds the secret key.</p>
      </section>
      <div class="grid wide">
        <section v-for="category in data.categories" :key="category.id" class="panel" :aria-label="category.title">
          <label class="switch category"><span>{{ category.title }}<span class="hint">{{ category.hint }}</span></span><input type="checkbox" role="switch" :checked="category.on" @change="swapCategory($event, category.id)"></label>
          <label v-for="tool in category.tools" :key="tool.name" class="switch"><span>{{ tool.title }}<span class="hint">{{ tool.name }}</span></span><input type="checkbox" role="switch" :checked="tool.on" :disabled="!category.on" @change="swapTool($event, tool.name)"></label>
        </section>
      </div>
    </template>
    <div v-else-if="!error" class="grid wide" aria-hidden="true"><div v-for="n in 4" :key="n" class="skeleton room" /></div>
    <p class="sr-only" role="status">{{ data || error ? '' : 'Loading MCP connections…' }}</p>
    <ConfirmDialog v-model:open="renewing" title="Make a new key?" action="Make new key" :work="api.newMcpKey">
      Every agent that is connected now loses access until you copy the new text to it.
    </ConfirmDialog>
  </div>
</template>

<style scoped>
.line { margin: 0; }
.address { overflow-wrap: anywhere; }
.category { font-size: 15px; }
.room { min-height: 220px; }
</style>

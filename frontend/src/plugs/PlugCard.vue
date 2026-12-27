<script setup lang="ts">
import { computed } from 'vue'
import { useApi } from '../api/api'
import type { Plug } from '../api/api'
import { errorText } from '../lib/format'
import { clock, energy, plugColor, watts } from '../lib/units'
import RowActions from '../ui/RowActions.vue'
import { toast } from '../ui/toast'

const props = defineProps<{ plug: Plug; connected: boolean }>()
const emit = defineEmits<{ rename: []; timer: [] }>()
const api = useApi()

const status = computed(() => {
  const { pending, online, on } = props.plug
  if (pending) return on ? 'Turning on…' : 'Turning off…'
  return !online ? 'Offline' : on ? 'On' : 'Off'
})
const actions = computed(() => [
  { id: 'timer', label: 'Timer', icon: 'clock', run: () => emit('timer'), disabled: !props.connected || !props.plug.online },
  { id: 'rename', label: 'Rename', icon: 'edit', run: () => emit('rename') },
])

async function swap(event: Event) {
  const input = event.target as HTMLInputElement, wanted = input.checked
  // The switch follows the app, also when nothing changes there.
  input.checked = props.plug.on
  try { await api.setPower(props.plug.ip, wanted) } catch (caught) { toast(errorText(caught), 'error') }
}
</script>

<template>
  <article class="plug-card" :class="{ offline: !plug.online }" :aria-label="plug.name">
    <header>
      <i :style="{ background: plugColor(plug.color) }" />
      <RouterLink class="row-open" :to="{ path: '/energy', query: { plug: plug.ip } }" :title="`${plug.name}: show energy`">{{ plug.name }}</RouterLink>
      <input type="checkbox" role="switch" :checked="plug.on" :disabled="!connected || !plug.online || plug.pending" :aria-busy="plug.pending" :aria-label="`Power for ${plug.name}`" @change="swap">
    </header>
    <p class="number value">{{ plug.watts === null ? '–' : watts(plug.watts) }}</p>
    <footer>
      <div class="lines">
        <span class="state" :class="{ positive: plug.on && plug.online && !plug.pending }">{{ status }}</span>
        <span class="muted small">{{ energy(plug.todayWh) }} today</span>
        <span class="muted small">{{ plug.timer ? `Turns ${plug.timer.on ? 'on' : 'off'} at ${clock(plug.timer.at)}` : 'No timer' }}</span>
      </div>
      <RowActions :actions="actions" :name="plug.name" />
    </footer>
  </article>
</template>

<style scoped>
.plug-card { position: relative; display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; min-width: 0; padding: var(--gutter); border-radius: var(--radius); background: var(--surface); transition: background-color .12s; }
.plug-card:hover { background: var(--hover); }
.plug-card:has(.row-open:active) { background: var(--pressed-bg); }
header, footer { display: flex; align-items: center; gap: 10px; min-width: 0; }
header > i { flex: none; width: 8px; height: 8px; border-radius: 50%; }
header > .row-open { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 15px; }
header > input, .row-actions { position: relative; z-index: 1; }
header > input { cursor: pointer; }
/* A larger press area than the picture. */
header > input::after { content: ""; position: absolute; inset: -12px; }
header > input:disabled { opacity: .5; cursor: default; }
.value { margin: 0; font-size: 34px; font-weight: 650; line-height: 44px; letter-spacing: -.02em; }
.offline .value { color: var(--muted); }
footer { align-items: flex-end; justify-content: space-between; }
.lines { display: grid; justify-items: start; gap: 2px; min-width: 0; }
.row-actions { margin-inline-end: var(--icon-edge); margin-block-end: -8px; }
</style>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useApi } from '../api/api'
import type { EnergyRange, Total } from '../api/api'
import ChartPanel from '../charts/ChartPanel.vue'
import FigureCard from '../charts/FigureCard.vue'
import { tableOf } from '../charts/series'
import UsageChart from '../charts/UsageChart.vue'
import { useData } from '../lib/data'
import { errorText } from '../lib/format'
import { energy, hoursOn, money, plugColor } from '../lib/units'
import RatePanel from '../plugs/RatePanel.vue'
import { useEnergy, useEnergyLoad } from '../plugs/useEnergy'
import RetryButton from '../ui/RetryButton.vue'
import SelectMenu from '../ui/SelectMenu.vue'
import { toast } from '../ui/toast'
import { press } from '../ui/usePress'

const RANGES = [{ value: 'hours', label: 'Today by hour' }, { value: 'quarter', label: 'This quarter' }, { value: 'year', label: 'Last 12 months' }, { value: 'all', label: 'All time' }]
const COLUMNS = { hour: 24, day: 30, month: 12 }
const FORMS: Record<'day' | 'month', [Intl.DateTimeFormatOptions, Intl.DateTimeFormatOptions]> = {
  day: [{ day: 'numeric', month: 'short' }, { dateStyle: 'medium' }],
  month: [{ month: 'short', year: '2-digit' }, { month: 'long', year: 'numeric' }],
}

const api = useApi()
const route = useRoute()
const router = useRouter()
const { data: state } = useData('state')
const range = ref<EnergyRange>('hours')
/** A plug that is gone counts as all plugs. */
const plug = computed(() => state.value?.plugs.find(({ ip }) => ip === route.query.plug)?.ip)
const plugs = computed(() => [{ value: '', label: 'All plugs' }, ...(state.value?.plugs ?? []).map(({ ip, name }) => ({ value: ip, label: name, group: 'plugs' }))])
const choose = (ip: string) => router.replace({ query: ip ? { plug: ip } : {} })
const { data, error, reload } = useEnergy(() => range.value, () => plug.value)
useEnergyLoad()

const names = computed(() => {
  const { kind, keys } = data.value ?? { kind: 'hour' as const, keys: [] }
  if (kind === 'hour') return { ticks: keys, labels: keys }
  const dates = keys.map((key) => new Date(`${kind === 'day' ? key : `${key}-01`}T00:00`))
  const [ticks, labels] = FORMS[kind].map((form) => dates.map((date) => date.toLocaleDateString(undefined, form)))
  return { ticks, labels }
})
const series = computed(() => (data.value?.lines ?? []).map(({ name, color, wh }) => ({ name, color: plugColor(color), values: wh })))
const table = computed(() => tableOf('Time', names.value.labels, series.value, energy))
const waits = computed(() => !data.value || (data.value.loading && !data.value.known))
const detail = (total?: Total) => !total || total.wh === null ? '' : [
  total.minutes === null ? '' : `On ${hoursOn(total.minutes)}`, total.cost === null ? '' : `costs ${money(total.cost)}`,
].filter(Boolean).join(', ')
watch(() => state.value?.price, (now, before) => { if (before !== undefined && now !== before) void reload() })

async function run(event: Event, work: () => Promise<{ saved: boolean }>, done: string) {
  const result = await press(event.currentTarget as HTMLElement, async () => (await work()).saved, { done })
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
async function save(event: Event) {
  const button = event.currentTarget as HTMLButtonElement
  button.disabled = true  // the file dialog is open for as long as the user wants
  try {
    if ((await api.exportCsv(range.value, plug.value ? [plug.value] : undefined)).saved) toast('Energy history exported.', 'positive')
  } catch (caught) { toast(errorText(caught), 'error') }
  button.disabled = false
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Energy</h2>
    <div class="head">
      <div class="row filters">
        <SelectMenu :value="plug ?? ''" label="Plug" :options="plugs" @update:value="choose" />
        <SelectMenu :value="range" label="Time range" :options="RANGES" @update:value="range = $event as EnergyRange" />
      </div>
      <div class="row">
        <button class="secondary" type="button" :disabled="!data?.known" data-widest="Copied" @click="run($event, () => api.copyCsv(range, plug ? [plug] : undefined), 'Copied')">Copy</button>
        <button class="secondary" type="button" :disabled="!data?.known" @click="save">Export CSV</button>
      </div>
    </div>
    <p v-if="error || data?.error" class="error" role="alert">{{ error || data?.error }} <RetryButton :retry="async () => { await api.loadEnergy(); return reload() }" /></p>
    <div class="grid figures">
      <FigureCard label="Today" :value="energy(data?.today.wh ?? null)" :loading="waits && data?.today.wh == null" :detail="detail(data?.today)" />
      <FigureCard label="This month" :value="energy(data?.month.wh ?? null)" :loading="waits && data?.month.wh == null" :detail="detail(data?.month)" />
    </div>
    <ChartPanel title="Energy used" icon="analysis" :note="data?.note || undefined" :legend="series.length > 1 ? series : undefined" :loading="waits" :empty="!data?.known" :table="table">
      <UsageChart v-if="data" label="Energy used" :series="series" :ticks="names.ticks" :labels="names.labels" :known="data.known" :size="COLUMNS[data.kind]" :format="energy" />
    </ChartPanel>
    <div class="grid wide">
      <section class="panel">
        <h3>History</h3>
        <p v-if="data?.usage">{{ data.usage }}</p>
        <p class="muted">{{ data?.stored || 'Asking the plugs…' }}</p>
        <p v-if="data && data.reporting < data.plugs" class="muted">{{ data.reporting }} of {{ data.plugs }} plugs have sent their totals.</p>
      </section>
      <RatePanel />
    </div>
  </div>
</template>

<style scoped>
.figures { grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); }
.figures :deep(.figure-graph) { display: none; }
.filters { flex: 1 1 280px; }
.panel > p { margin: 0; }
</style>

<script setup lang="ts">
import { computed } from 'vue'
import FigureCard from '../charts/FigureCard.vue'
import MiniTrend from '../charts/MiniTrend.vue'
import { sum } from '../charts/series'
import { useData } from '../lib/data'
import { energy, money, plugColor, watts } from '../lib/units'
import ConnectNotice from '../plugs/ConnectNotice.vue'
import PowerPanel from '../plugs/PowerPanel.vue'
import UsagePerPlugPanel from '../plugs/UsagePerPlugPanel.vue'
import { useEnergy, useEnergyLoad } from '../plugs/useEnergy'
import { usePower } from '../plugs/usePower'
import type { EnergyView, Total } from '../api/api'

const { data: state } = useData('state')
const { data: power } = usePower(() => 0)
const { data: hours } = useEnergy(() => 'hours')
const { data: days } = useEnergy(() => 'quarter')
useEnergyLoad()

const plugs = computed(() => state.value?.plugs ?? [])
const online = computed(() => plugs.value.filter((plug) => plug.online).length)
const live = computed(() => power.value?.lines[0]?.points.map(([, value]) => value) ?? [])
const totals = (view?: EnergyView) => view ? view.keys.slice(0, view.known).map((_, index) => sum(view.lines.map(({ wh }) => wh[index] ?? null))) : []
const thisMonth = computed(() => totals(days.value).slice(-new Date().getDate()))
const cost = (total?: Total) => !total || total.wh === null ? '' : total.cost === null ? 'Set a rate on Energy to see the cost' : `Costs ${money(total.cost)}`
const waits = (total?: Total) => !hours.value || (hours.value.loading && total?.wh === null)
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Overview</h2>
    <ConnectNotice :state="state" />
    <p v-if="state?.signedIn && state.message" class="muted message" role="status">{{ state.message }}</p>
    <div class="grid figures">
      <FigureCard label="Power now" :value="online ? watts(state!.watts) : undefined" :loading="!state" :detail="online ? 'All plugs together' : 'No plug answers'">
        <MiniTrend v-if="live.length > 1" label="Power in the last 10 minutes" :values="live" kind="area" />
      </FigureCard>
      <FigureCard label="Today" :value="energy(hours?.today.wh ?? null)" :loading="waits(hours?.today)" :detail="cost(hours?.today)">
        <MiniTrend v-if="hours?.known" label="Energy per hour today" :values="totals(hours)" kind="columns" />
      </FigureCard>
      <FigureCard label="This month" :value="energy(hours?.month.wh ?? null)" :loading="waits(hours?.month)" :detail="cost(hours?.month)">
        <MiniTrend v-if="days?.known" label="Energy per day this month" :values="thisMonth" kind="columns" />
      </FigureCard>
      <FigureCard label="Plugs online" :value="`${online} of ${plugs.length}`" :loading="!state" :detail="plugs.length && online === plugs.length ? 'All plugs answer' : `${plugs.length - online} offline`" />
    </div>
    <PowerPanel />
    <div class="grid wide">
      <UsagePerPlugPanel :plugs="plugs" />
      <section class="panel">
        <div class="head"><h3>Plugs</h3><RouterLink to="/devices">Manage</RouterLink></div>
        <ul v-if="plugs.length" class="list-group">
          <li v-for="plug in plugs" :key="plug.ip">
            <RouterLink :to="{ path: '/energy', query: { plug: plug.ip } }">
              <i class="dot" :style="{ background: plugColor(plug.color) }" />
              <span class="grow name">{{ plug.name }}</span>
              <span class="muted">{{ !plug.online ? 'Offline' : plug.on ? watts(plug.watts) : 'Off' }}</span>
            </RouterLink>
          </li>
        </ul>
        <p v-else class="muted">No plugs yet.</p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.message, .panel > p { margin: 0; }
.figures { grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); }
@media (max-width: 1023px) { .figures { grid-template-columns: repeat(auto-fit, minmax(max(220px, 40%), 1fr)); } }
/* Four in a row on a normal window, each on one line. */
.figures :deep(.figure-value) { font-size: 32px; }
.dot { flex: none; width: 8px; height: 8px; border-radius: 50%; }
.name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>

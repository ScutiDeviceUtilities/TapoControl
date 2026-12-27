<script setup lang="ts">
import { computed } from 'vue'
import type { Plug } from '../api/api'
import BarList from '../charts/BarList.vue'
import { part } from '../lib/figures'
import { energy, plugColor } from '../lib/units'

const props = defineProps<{ plugs: Plug[] }>()
const known = computed(() => props.plugs.filter((plug) => plug.todayWh !== null))
const total = computed(() => known.value.reduce((sum, plug) => sum + plug.todayWh!, 0))
const bars = computed(() => [...known.value].sort((a, b) => b.todayWh! - a.todayWh!).map(({ name, todayWh, color }) => ({
  name, icon: 'plug', value: todayWh!, text: energy(todayWh), note: `${part(todayWh!, total.value)} of today`, color: plugColor(color),
})))
</script>

<template>
  <section class="panel">
    <h3>Usage per plug today</h3>
    <BarList v-if="bars.length" :bars="bars" measure="Energy today" />
    <p v-else class="muted">No energy readings yet.</p>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Hours } from '../api/api'
import ChartPanel from '../charts/ChartPanel.vue'
import LineToggles from '../charts/LineToggles.vue'
import PowerChart from '../charts/PowerChart.vue'
import { plugColor, watts } from '../lib/units'
import RetryButton from '../ui/RetryButton.vue'
import SelectMenu from '../ui/SelectMenu.vue'
import { usePower } from './usePower'

const RANGES = [{ value: '0', label: 'Last 10 minutes' }, { value: '1', label: 'Last hour' }, { value: '24', label: 'Last 24 hours' }]
const range = ref('0')
const hidden = ref<string[]>([])
const { data, error, reload } = usePower(() => Number(range.value) as Hours)
const lines = computed(() => (data.value?.lines ?? []).map((line) => ({ ...line, color: plugColor(line.color) })))
const shown = computed(() => lines.value.filter(({ id }) => !hidden.value.includes(id)))
</script>

<template>
  <ChartPanel title="Power" icon="pulse" :note="data?.note || undefined" :loading="!data && !error" :empty="!lines.some(({ points }) => points.length)">
    <template #actions><SelectMenu v-model:value="range" label="Time range" :options="RANGES" /></template>
    <div class="power">
      <LineToggles v-model:hidden="hidden" :lines="lines" />
      <PowerChart v-if="data" label="Power in watts" :lines="shown" :span="data.span" :interval="data.interval" :format="watts" />
    </div>
  </ChartPanel>
  <p v-if="error" class="error" role="alert">{{ error }} <RetryButton :retry="reload" /></p>
</template>

<style scoped>
.power { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; align-content: start; }
</style>

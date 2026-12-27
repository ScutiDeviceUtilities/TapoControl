<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import TabList from '../ui/TabList.vue'
import ChartPanel from './ChartPanel.vue'
import { tableOf } from './series'
import type { StatTab } from './series'
import TimeChart from './TimeChart.vue'

const props = defineProps<{ title: string; icon?: string; note?: string; tabs: StatTab[]; ticks: string[]; labels: string[]; loading?: boolean }>()
const id = useId()
const at = ref('0')
const tab = computed(() => props.tabs[Number(at.value)] ?? props.tabs[0])
</script>

<template>
  <ChartPanel class="stats" :panel="tabs.length > 1 ? { id, 'aria-labelledby': `${id}-${at}` } : undefined" :title="title" :icon="icon" :note="note" :loading="loading" :empty="tab.empty" :legend="tab.series.length > 1 ? tab.series : undefined" :line="tab.kind === 'lines'"
    :table="tableOf('Time', labels, tab.series, tab.format)">
    <template #actions>
      <TabList v-if="tabs.length > 1" v-model="at" :label="`${title}: shown number`" :panel="id" :tabs="tabs.map(({ label }, index) => ({ id: String(index), label }))" />
    </template>
    <template #aside>
      <dl class="stat-tiles">
        <div v-for="tile in tab.tiles" :key="tile.label">
          <dt>{{ tile.label }}</dt>
          <template v-if="loading">
            <dd><span class="skeleton-value" /></dd>
            <dd class="stat-detail"><span class="skeleton-value wide" /></dd>
            <dd v-if="tile.share !== undefined" class="stat-bar" />
          </template>
          <template v-else>
            <dd>{{ tile.value }} <span v-if="tile.change" class="stat-change" title="Compared with the same length of time before">{{ tile.change }}</span></dd>
            <dd class="stat-detail">{{ tile.detail }}</dd>
            <dd v-if="tile.share !== undefined" class="stat-bar" aria-hidden="true"><i :style="{ width: `${tile.share * 100}%`, background: tile.color }" /></dd>
          </template>
        </div>
      </dl>
    </template>
    <TimeChart :label="`${tab.label} over time`" :kind="tab.kind" :series="tab.series" :ticks="ticks" :labels="labels" :format="tab.format" :top="tab.top" />
  </ChartPanel>
</template>

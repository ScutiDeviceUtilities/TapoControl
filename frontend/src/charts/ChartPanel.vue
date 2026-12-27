<script setup lang="ts">
import { ref } from 'vue'
import { useLastHeight } from '../lib/last-size'
import DataTable from '../ui/DataTable.vue'
import Icon from '../ui/Icon.vue'
import type { ChartTable, Series } from './series'

const props = defineProps<{ title: string; icon?: string; note?: string; legend?: Series[]; line?: boolean; loading?: boolean; empty?: boolean; table?: ChartTable; panel?: { id: string; 'aria-labelledby': string } }>()
const asTable = ref(false)
const { element, room } = useLastHeight(`chart.${props.title}`, () => !props.loading)
const columns = (table: ChartTable) => table.head.map((label, at) => ({ id: `c${at}`, label, width: at ? 110 : 130, text: (row: ChartTable['rows'][number]) => row[at] }))
</script>

<template>
  <section ref="element" class="chart-panel" :style="room" :aria-label="title" :aria-busy="loading || undefined">
    <header>
      <Icon v-if="icon" :name="icon" />
      <div class="chart-title"><h3>{{ title }}</h3><p v-if="note" class="muted small">{{ note }}</p></div>
      <slot name="actions" />
      <button v-if="table" class="icon-button" type="button" :disabled="loading || empty" :aria-label="`${asTable ? 'Show chart' : 'Show table'}: ${title}`"
        :title="asTable ? 'Show chart' : 'Show table'" @click="asTable = !asTable"><Icon :name="asTable ? 'analysis' : 'table'" /></button>
    </header>
    <div class="chart-main" v-bind="panel && { ...panel, role: 'tabpanel' }">
      <slot name="aside" />
      <div class="chart-column">
        <ul v-if="legend" class="chart-legend small" :class="{ line }"><li v-for="item in legend" :key="item.name"><i :style="{ background: item.color }" />{{ item.name }}</li></ul>
        <div class="chart-body">
          <div v-if="loading" class="skeleton" />
          <p v-else-if="empty" class="chart-empty muted">Nothing recorded in this time</p>
          <DataTable v-else-if="asTable && table" class="chart-table" :label="`Table: ${title}`" :columns="columns(table)" :rows="table.rows" :row-key="(_row, index) => index" />
          <slot v-else />
        </div>
      </div>
    </div>
  </section>
</template>

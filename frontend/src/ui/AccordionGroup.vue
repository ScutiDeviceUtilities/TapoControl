<script setup lang="ts">
import { useId } from 'vue'

/** The text of each row is the slot named after its id. */
defineProps<{ label: string; rows: { id: string; title: string; open?: boolean }[]; single?: boolean }>()
const group = useId()
</script>

<template>
  <div class="accordions" role="group" :aria-label="label">
    <details v-for="row in rows" :key="row.id" :name="single ? group : undefined" :open="row.open"><summary>{{ row.title }}</summary><div><slot :name="row.id" /></div></details>
  </div>
</template>

<style scoped>
.accordions { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; }
</style>

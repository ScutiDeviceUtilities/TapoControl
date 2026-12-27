<script setup lang="ts">
/** Chips that show or hide a line. `hidden` holds the ids that are off. */
defineProps<{ lines: { id: string; name: string; color: string }[] }>()
const hidden = defineModel<string[]>('hidden', { required: true })
const swap = (id: string) => { hidden.value = hidden.value.includes(id) ? hidden.value.filter((item) => item !== id) : [...hidden.value, id] }
</script>

<template>
  <div class="chips" role="group" aria-label="Lines in the chart">
    <button v-for="line in lines" :key="line.id" class="chip line-chip" type="button" :aria-pressed="!hidden.includes(line.id)" :title="line.name" @click="swap(line.id)">
      <i :style="{ background: line.color }" /><span>{{ line.name }}</span>
    </button>
  </div>
</template>

<style scoped>
.line-chip { display: inline-flex; align-items: center; gap: 8px; max-width: min(100%, 220px); }
.line-chip[aria-pressed=true] { color: var(--text); background: var(--pressed-bg); }
.line-chip span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.line-chip i { flex: none; width: 8px; height: 8px; border-radius: 50%; }
.line-chip[aria-pressed=false] i { opacity: .35; }
</style>

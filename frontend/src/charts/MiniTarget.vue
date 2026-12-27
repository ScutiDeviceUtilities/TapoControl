<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ label: string; value: number; target: number; color?: string }>(), { color: 'var(--chart-1)' })
const top = computed(() => Math.max(props.value, props.target) * 1.1 || 1)
const at = (value: number) => `${Math.max(0, value) / top.value * 100}%`
</script>

<template>
  <div class="mini-target" role="img" :aria-label="label">
    <div class="track"><i :style="{ width: at(value), background: color }" /></div>
    <span class="mark" :style="{ left: at(target) }" />
  </div>
</template>

<style scoped>
.mini-target { position: relative; width: 100%; padding-block: 7px; }
.track { height: 14px; border-radius: var(--radius); background: var(--free); overflow: hidden; }
.track i { display: block; height: 100%; transition: width .25s ease; }
.mark { position: absolute; inset-block: 0; width: 7px; border-inline: 2px solid var(--surface); background: var(--text); transform: translateX(-50%); }
</style>

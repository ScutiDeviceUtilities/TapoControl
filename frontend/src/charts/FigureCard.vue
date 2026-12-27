<script setup lang="ts">
withDefaults(defineProps<{ label: string; value?: string; detail?: string; change?: string; graph?: 'below' | 'beside'; loading?: boolean }>(), { graph: 'below' })
</script>

<template>
  <section class="panel figure-card" :class="graph" :aria-label="label" :aria-busy="loading || undefined">
    <div class="figure-text">
      <p class="muted">{{ label }}</p>
      <p class="figure-value number"><span v-if="loading" class="skeleton-value" /><template v-else>{{ value ?? 'No data' }}</template><span v-if="change && !loading" class="stat-change">{{ change }}</span></p>
      <p v-if="detail" class="muted small">{{ detail }}</p>
    </div>
    <div class="figure-graph"><div v-if="loading" class="skeleton" /><slot v-else /></div>
  </section>
</template>

<style scoped>
.figure-card { display: flex; gap: 16px; min-width: 0; padding: var(--gutter); }
.figure-card.below { flex-direction: column; }
.figure-card.beside { align-items: center; }
.figure-text { flex: none; min-width: 0; }
.figure-text p { margin: 0; }
.figure-value { min-height: 56px; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; font-size: 44px; font-weight: 650; line-height: 56px; letter-spacing: -.02em; }
.figure-graph { display: grid; grid-template-columns: minmax(0, 1fr); flex: 1; align-items: end; min-width: 0; min-height: 64px; }
.beside .figure-graph { align-items: center; justify-items: end; min-height: 96px; }
@media (max-width: 767px) { .figure-card { gap: 8px; } .figure-value { min-height: 40px; font-size: 34px; line-height: 40px; } .figure-graph { min-height: 48px; } .beside .figure-graph { min-height: 80px; } }
.figure-graph > .skeleton { align-self: stretch; width: 100%; background: var(--hover); }
</style>

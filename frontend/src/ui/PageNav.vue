<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ total: number; size: number; /** `total` is only expected. */ loading?: boolean }>()
const page = defineModel<number>('page', { required: true })
const last = computed(() => Math.max(0, Math.ceil(props.total / props.size) - 1))
</script>

<template>
  <nav v-if="last" class="pager" aria-label="Pages">
    <button class="secondary" type="button" :disabled="loading || page === 0" @click="page--">Previous</button>
    <span class="muted small number" role="status"><span v-if="loading" class="skeleton-value wide" /><template v-else>{{ page * size + 1 }}–{{ Math.min((page + 1) * size, total) }} of {{ total }}</template></span>
    <button class="secondary" type="button" :disabled="loading || page === last" @click="page++">Next</button>
  </nav>
</template>

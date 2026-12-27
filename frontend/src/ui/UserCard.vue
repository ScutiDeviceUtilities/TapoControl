<script setup lang="ts">
import UserAvatar from './UserAvatar.vue'

defineProps<{ /** Without it the card is a skeleton. */ name?: string; detail?: string; src?: string }>()
</script>

<template>
  <div class="user-card">
    <UserAvatar :name="name ?? ''" :src="src" size="large" />
    <template v-if="name !== undefined">
      <h3>{{ name }}</h3>
      <p v-if="detail" class="muted">{{ detail }}</p>
      <slot />
    </template>
    <template v-else><h3><span class="skeleton-value wide" /></h3><p><span class="skeleton-value wide" /></p><p><span class="skeleton-value wide" /></p></template>
  </div>
</template>

<style scoped>
.user-card { display: grid; justify-items: center; gap: 4px; padding-block: 8px; text-align: center; overflow-wrap: anywhere; }
.avatar { margin-block-end: 8px; }
h3 { font-size: 20px; }
</style>

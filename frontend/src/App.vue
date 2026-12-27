<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { failed } from './router'
import AppShell from './shell/AppShell.vue'
import ConnectError from './ui/ConnectError.vue'
import ToastHost from './ui/ToastHost.vue'

const route = useRoute()
const router = useRouter()

async function retry() {
  const { path, query, hash } = router.resolve(failed.value!.to)
  await router.replace({ path, query, hash, force: true })
  return !failed.value
}
</script>

<template>
  <ConnectError v-if="failed" :message="failed.message" :retry="retry" />
  <AppShell v-else-if="route.matched.length">
    <RouterView />
  </AppShell>
  <ToastHost />
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useApi } from '../api/api'
import type { Update } from '../api/api'
import { useData } from '../lib/data'
import { errorText } from '../lib/format'
import { press } from '../ui/usePress'

const api = useApi()
const { data: version } = useData('version')
const found = ref<Update>()
const problem = ref('')
const checkButton = ref<HTMLButtonElement>()
const openButton = ref<HTMLButtonElement>()

async function check() {
  problem.value = ''
  const result = await press(checkButton.value!, () => api.checkUpdate(), { lazy: true, loading: 'Checking', done: 'Checked' })
  if (result?.ok) found.value = result.value as Update
  else if (result) problem.value = errorText(result.error)
}
async function open() {
  problem.value = ''
  const result = await press(openButton.value!, () => api.openRelease(), { done: 'Opened' })
  if (result && !result.ok) problem.value = errorText(result.error)
}
</script>

<template>
  <div class="field">
    <span class="label">Version</span>
    <div class="head">
      <span>{{ version }}</span>
      <button ref="checkButton" class="secondary" type="button" @click="check">Check for updates</button>
    </div>
    <p class="hint" role="status">{{ !found ? 'Asks GitHub only when you press the button.' : found.newer ? `Version ${found.latest} is available.` : 'You have the newest version.' }}</p>
    <button v-if="found?.newer" ref="openButton" class="secondary open" type="button" @click="open">Open download page</button>
    <p v-if="problem" class="field-error" role="alert">{{ problem }}</p>
  </div>
</template>

<style scoped>
.open { justify-self: start; }
</style>

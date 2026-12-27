<script setup lang="ts">
import { ref, watch } from 'vue'
import { useApi } from '../api/api'
import type { Plug } from '../api/api'
import { errorText } from '../lib/format'
import { clock } from '../lib/units'
import AppDialog from '../ui/AppDialog.vue'
import { press } from '../ui/usePress'

const CHOICES = [
  { label: 'Turn off in 15 minutes', minutes: 15, on: false },
  { label: 'Turn off in 30 minutes', minutes: 30, on: false },
  { label: 'Turn off in 1 hour', minutes: 60, on: false },
  { label: 'Turn off in 2 hours', minutes: 120, on: false },
  { label: 'Turn on in 30 minutes', minutes: 30, on: true },
  { label: 'Turn on in 1 hour', minutes: 60, on: true },
]
const props = defineProps<{ plug?: Plug }>()
const open = defineModel<boolean>('open', { required: true })
const api = useApi()
const error = ref('')
const busy = ref(false)
watch(open, () => { error.value = '' })

async function run(event: Event, work: () => Promise<void>, done: string) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  const result = await press(event.currentTarget as HTMLElement, work, { lazy: true, done })
  busy.value = false
  if (result?.ok) open.value = false
  else if (result) error.value = errorText(result.error)
}
</script>

<template>
  <AppDialog v-model:open="open" :title="`Timer for ${plug?.name ?? 'plug'}`">
    <p class="muted">{{ plug?.timer ? `Turns ${plug.timer.on ? 'on' : 'off'} at ${clock(plug.timer.at)}. A new timer replaces it.` : 'The plug keeps the timer itself, also when this app is closed.' }}</p>
    <ul class="list-group">
      <li v-for="(choice, index) in CHOICES" :key="choice.label">
        <button type="button" :autofocus="!index" @click="run($event, () => api.setTimer(plug!.ip, choice.minutes, choice.on), 'Timer sent')">{{ choice.label }}</button>
      </li>
    </ul>
    <p class="field-error" role="alert">{{ error }}</p>
    <div class="dialog-actions">
      <button v-if="plug?.timer" class="error" type="button" :data-widest="'Cancel timer...'" @click="run($event, () => api.clearTimer(plug!.ip), 'Sent')">Cancel timer</button>
      <button class="secondary" type="button" data-close @click="open = false">Close</button>
    </div>
  </AppDialog>
</template>

<style scoped>
.list-group { margin-block-start: 12px; }
</style>

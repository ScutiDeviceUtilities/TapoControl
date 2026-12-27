<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import { useData } from '../lib/data'
import { errorText } from '../lib/format'
import { useLastCount } from '../lib/last-size'
import ConnectNotice from '../plugs/ConnectNotice.vue'
import PlugCard from '../plugs/PlugCard.vue'
import PlugTimerDialog from '../plugs/PlugTimerDialog.vue'
import PowerPanel from '../plugs/PowerPanel.vue'
import RenamePlugDialog from '../plugs/RenamePlugDialog.vue'
import ConfirmDialog from '../ui/ConfirmDialog.vue'
import { toast } from '../ui/toast'
import { press } from '../ui/usePress'

const api = useApi()
const { data: state } = useData('state')
const plugs = computed(() => state.value?.plugs ?? [])
const empty = computed(() => !!state.value?.signedIn && !state.value.scanning && !state.value.signingIn && !plugs.value.length)
const placeholders = useLastCount('plugs', () => plugs.value.length || undefined)
const count = computed(() => {
  const online = plugs.value.filter((plug) => plug.online), on = online.filter((plug) => plug.on).length
  return `${on} on · ${online.length - on} off · ${plugs.value.length - online.length} offline`
})
const status = computed(() => {
  const now = state.value
  if (!now?.signedIn) return ''
  if (now.scanning) return 'Looking for plugs…'
  if (now.signingIn) return 'Checking the login…'
  return now.message || (!plugs.value.length ? '' : plugs.value.some((plug) => plug.online) ? count.value : 'No plug answers. Check that they are on and in the same network.')
})

const chosen = ref('')
const plug = computed(() => plugs.value.find(({ ip }) => ip === chosen.value))
const dialog = ref<'rename' | 'timer' | 'off'>()
const shows = (name: typeof dialog.value) => ({ open: dialog.value === name, 'onUpdate:open': (open: boolean) => { dialog.value = open ? name : undefined } })
function open(name: 'rename' | 'timer', ip: string) {
  chosen.value = ip
  dialog.value = name
}

async function run(event: Event, work: () => Promise<void>, done: string) {
  const result = await press(event.currentTarget as HTMLElement, work, { done })
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Devices</h2>
    <ConnectNotice :state="state" />
    <div v-if="state?.signedIn !== false && !empty" class="head">
      <p class="status muted" role="status">{{ status }}</p>
      <div class="row">
        <button class="secondary" type="button" :disabled="!state || state.scanning" @click="run($event, api.scan, 'Started')">Scan</button>
        <button class="secondary" type="button" :disabled="!plugs.length" @click="dialog = 'off'">Turn all off</button>
        <button class="primary" type="button" :disabled="!plugs.length" @click="run($event, () => api.setAllPower(true), 'Sent')">Turn all on</button>
      </div>
    </div>
    <div v-if="plugs.length" class="grid">
      <PlugCard v-for="item in plugs" :key="item.ip" :plug="item" :connected="state!.signedIn" @rename="open('rename', item.ip)" @timer="open('timer', item.ip)" />
    </div>
    <div v-else-if="!state || state.scanning || state.signingIn" class="grid" aria-hidden="true">
      <div v-for="n in placeholders" :key="n" class="skeleton card-room" />
    </div>
    <section v-else-if="empty" class="panel empty">
      <h3>No plug found</h3>
      <p v-if="state.message && state.message !== 'No P110 plug found'" role="status">{{ state.message }}</p>
      <p class="muted">Plug in a Tapo P110 in the same network as this computer, then scan.</p>
      <button class="primary" type="button" @click="run($event, api.scan, 'Started')">Scan</button>
    </section>
    <PowerPanel v-if="plugs.length" />
    <RenamePlugDialog v-bind="shows('rename')" :plug="plug" />
    <PlugTimerDialog v-bind="shows('timer')" :plug="plug" />
    <ConfirmDialog v-bind="shows('off')" title="Turn all plugs off?" action="Turn all off" :work="() => api.setAllPower(false)">
      Everything connected to your plugs loses power.
    </ConfirmDialog>
  </div>
</template>

<style scoped>
.status { flex: 1 1 220px; min-height: 1lh; margin: 0; }
.card-room { min-height: 190px; }
.empty { justify-items: center; padding-block: 48px; text-align: center; }
.empty p { margin: 0; }
</style>

<script setup lang="ts">
import { reactive, ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import type { Settings } from '../api/api'
import { change, useData } from '../lib/data'
import { errorText } from '../lib/format'
import ConnectPlugsDialog from '../plugs/ConnectPlugsDialog.vue'
import UpdateField from '../shell/UpdateField.vue'
import { focusError } from '../ui/focus-error'
import RetryButton from '../ui/RetryButton.vue'
import SelectMenu from '../ui/SelectMenu.vue'
import { theme } from '../ui/theme'
import type { Theme } from '../ui/theme'
import { press } from '../ui/usePress'

const THEMES = [{ value: 'system', label: 'System' }, { value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]
const MOST = 100_000

const api = useApi()
const id = useId()
const { data, error, restart } = useData('settings')
const { data: state } = useData('state')
const login = ref(false)
const page = ref<HTMLFormElement>()
const form = reactive<Settings>({ autostart: false, alertWatts: 0, alertMinutes: 0, alertOffline: false })
const errors = reactive({ alertWatts: '', alertMinutes: '', server: '' })
const button = ref<HTMLButtonElement>()
let loaded = ''
// New data never replaces what the user is typing.
watch(data, (saved) => {
  if (!saved || (loaded && JSON.stringify(form) !== loaded)) return
  loaded = JSON.stringify(Object.assign(form, saved))
}, { immediate: true })

const problem = (value: number) => Number.isInteger(value) && value >= 0 && value <= MOST ? '' : 'Enter a whole number from 0 to 100,000.'

async function save() {
  errors.alertWatts = problem(form.alertWatts)
  errors.alertMinutes = problem(form.alertMinutes)
  errors.server = ''
  if (errors.alertWatts || errors.alertMinutes) return focusError(page.value)
  const next = { ...form }
  const result = await press(button.value!, () => change(api, 'settings', () => next, () => api.saveSettings(next)), { lazy: true, loading: 'Saving', done: 'Saved' })
  if (result?.ok) loaded = JSON.stringify(next)
  else if (result) errors.server = errorText(result.error)
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Settings</h2>
    <p v-if="error" class="error" role="alert">{{ data ? 'Refresh failed, showing older settings.' : '' }} {{ error }} <RetryButton :retry="restart" /></p>
    <form v-if="data || !error" ref="page" class="page-form" :class="{ 'loading-form': !data }" :inert="!data" novalidate @submit.prevent="save">
      <div class="grid wide">
        <div class="column">
          <section class="panel">
            <h3>App</h3>
            <label class="switch"><span>Start with Windows<span class="hint">Starts in the tray, without a window.</span></span><input v-model="form.autostart" type="checkbox" role="switch"></label>
            <div class="field">
              <span class="label">Theme</span>
              <SelectMenu :value="theme" label="Theme" :options="THEMES" @update:value="theme = $event as Theme" />
              <p class="hint">Changes at once. System follows Windows.</p>
            </div>
            <UpdateField />
          </section>
          <section class="panel">
            <div class="head">
              <div class="login"><h3>Plug login</h3><p class="muted">{{ state?.email || 'No Tapo login saved' }}</p></div>
              <button class="secondary" type="button" @click="login = true">{{ state?.email ? 'Change' : 'Connect plugs' }}</button>
            </div>
          </section>
        </div>
        <section class="panel">
          <h3>Alerts</h3>
          <div class="field-row">
            <div class="field">
              <label :for="`${id}-watts`">Power above, in watts</label>
              <input :id="`${id}-watts`" v-model.number="form.alertWatts" type="number" min="0" :max="MOST" inputmode="numeric" placeholder="0" :aria-invalid="!!errors.alertWatts" :aria-describedby="`${id}-watts-hint ${id}-watts-error`">
              <p :id="`${id}-watts-hint`" class="hint">0 turns this alert off.</p>
              <p :id="`${id}-watts-error`" class="field-error">{{ errors.alertWatts }}</p>
            </div>
            <div class="field">
              <label :for="`${id}-minutes`">On for longer than, in minutes</label>
              <input :id="`${id}-minutes`" v-model.number="form.alertMinutes" type="number" min="0" :max="MOST" inputmode="numeric" placeholder="0" :aria-invalid="!!errors.alertMinutes" :aria-describedby="`${id}-minutes-hint ${id}-minutes-error`">
              <p :id="`${id}-minutes-hint`" class="hint">0 turns this alert off.</p>
              <p :id="`${id}-minutes-error`" class="field-error">{{ errors.alertMinutes }}</p>
            </div>
          </div>
          <label class="switch"><span>A plug goes offline<span class="hint">Alerts show as Windows notifications.</span></span><input v-model="form.alertOffline" type="checkbox" role="switch"></label>
        </section>
      </div>
      <div class="page-foot">
        <p class="field-error" role="alert">{{ errors.server }}</p>
        <button ref="button" class="primary" type="submit" :data-widest="'Saving...\nFailed'">Save</button>
      </div>
    </form>
    <p class="sr-only" role="status">{{ data || error ? '' : 'Loading settings…' }}</p>
    <ConnectPlugsDialog v-model:open="login" />
  </div>
</template>

<style scoped>
.page-form, .column { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--gap); }
.login p { margin: 0; overflow-wrap: anywhere; }
</style>

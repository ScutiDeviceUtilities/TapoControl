<script setup lang="ts">
import { reactive, ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import { dataOf } from '../lib/data'
import { errorText } from '../lib/format'
import AppDialog from '../ui/AppDialog.vue'
import { focusError } from '../ui/focus-error'
import PasswordField from '../ui/PasswordField.vue'
import { press } from '../ui/usePress'

/** Opens only when the user presses a button for it. */
const open = defineModel<boolean>('open', { required: true })
const api = useApi()
const state = dataOf(api, 'state')
const id = useId()
const email = ref('')
const password = ref('')
const shown = ref(false)
const busy = ref(false)
const errors = reactive({ email: '', password: '', server: '' })
const form = ref<HTMLFormElement>()
const button = ref<HTMLButtonElement>()

watch(open, (now) => {
  password.value = ''
  shown.value = false
  Object.assign(errors, { email: '', password: '', server: '' })
  if (now) email.value = state.value?.email ?? ''
})

/** Resolves when a plug has accepted or refused the login. */
const checked = () => new Promise<void>((resolve) => {
  const stop = watch(() => state.value?.signingIn, (waiting) => {
    if (waiting) return
    resolve()
    queueMicrotask(() => stop())
  }, { immediate: true })
})

async function connect() {
  errors.email = email.value.trim() ? '' : 'Enter the email of your Tapo account.'
  errors.password = password.value ? '' : 'Enter your Tapo password.'
  errors.server = ''
  if (errors.email || errors.password) return focusError(form.value)
  busy.value = true
  const result = await press(button.value!, async () => {
    await api.signIn(email.value.trim(), password.value)
    state.value = await api.getState()
    await checked()
    if (!state.value?.signedIn) throw new Error(state.value?.message || 'Login failed.')
  }, { lazy: true, loading: 'Connecting', done: 'Connected' })
  busy.value = false
  if (result?.ok) open.value = false
  else if (result) errors.server = errorText(result.error)
}
</script>

<template>
  <AppDialog v-model:open="open" title="Connect plugs" :dismissible="!busy">
    <p class="muted">Use the email and password of your Tapo app. The password is kept in Windows Credential Manager.</p>
    <form ref="form" class="connect" novalidate @submit.prevent="connect">
      <div class="field">
        <label :for="`${id}-email`">Email</label>
        <input :id="`${id}-email`" v-model="email" type="email" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="name@example.com" :autofocus="!state?.email" :aria-invalid="!!errors.email" :aria-describedby="`${id}-email-error`">
        <p :id="`${id}-email-error`" class="field-error">{{ errors.email }}</p>
      </div>
      <div class="field">
        <label :for="`${id}-password`">Password</label>
        <PasswordField :id="`${id}-password`" v-model="password" v-model:shown="shown" autocomplete="off" placeholder="Tapo password" :autofocus="!!state?.email" :aria-invalid="!!errors.password" :aria-describedby="`${id}-password-error`" />
        <p :id="`${id}-password-error`" class="field-error">{{ errors.password }}</p>
      </div>
      <p class="field-error" role="alert">{{ errors.server }}</p>
      <div class="dialog-actions">
        <button class="secondary" type="button" data-close :disabled="busy" @click="open = false">Cancel</button>
        <button ref="button" class="primary" type="submit" :data-widest="'Connecting...'">Connect</button>
      </div>
    </form>
  </AppDialog>
</template>

<style scoped>
.connect { margin-block-start: 12px; }
</style>

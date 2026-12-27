<script setup lang="ts">
import { ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import type { Plug } from '../api/api'
import { errorText } from '../lib/format'
import AppDialog from '../ui/AppDialog.vue'
import { press } from '../ui/usePress'

const props = defineProps<{ plug?: Plug }>()
const open = defineModel<boolean>('open', { required: true })
const api = useApi()
const id = useId()
const name = ref('')
const error = ref('')
const button = ref<HTMLButtonElement>()
watch(open, (now) => { if (now) { name.value = props.plug?.name ?? ''; error.value = '' } })

async function save() {
  error.value = ''
  const result = await press(button.value!, () => api.rename(props.plug!.ip, name.value.trim()), { lazy: true, loading: 'Saving', done: 'Saved' })
  if (!result) return
  if (result.ok) open.value = false
  else error.value = errorText(result.error)
}
</script>

<template>
  <AppDialog v-model:open="open" title="Rename plug">
    <form novalidate @submit.prevent="save">
      <div class="field">
        <label :for="id">Name</label>
        <input :id="id" v-model="name" autofocus autocomplete="off" maxlength="64" placeholder="Name from the Tapo app" :aria-invalid="!!error" :aria-describedby="`${id}-hint ${id}-error`">
        <p :id="`${id}-hint`" class="hint">Only changes the name here. Leave it empty to use the name from the Tapo app.</p>
        <p :id="`${id}-error`" class="field-error" role="alert">{{ error }}</p>
      </div>
      <div class="dialog-actions">
        <button class="secondary" type="button" data-close @click="open = false">Cancel</button>
        <button ref="button" class="primary" type="submit" :data-widest="'Saving...\nFailed'">Save</button>
      </div>
    </form>
  </AppDialog>
</template>

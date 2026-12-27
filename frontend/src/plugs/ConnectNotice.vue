<script setup lang="ts">
import { ref } from 'vue'
import type { AppState } from '../api/api'
import ConnectPlugsDialog from './ConnectPlugsDialog.vue'

/** Why the plugs are not connected, beside the button that opens the login.
 * Keep it on the page when they are connected: the dialog stays open while a login is checked. */
defineProps<{ state?: AppState }>()
const dialog = ref(false)
</script>

<template>
  <section v-if="state && !state.signedIn" class="panel notice">
    <div class="head">
      <div>
        <h3>Plugs not connected</h3>
        <p role="status">{{ state.message }}</p>
      </div>
      <button class="primary" type="button" @click="dialog = true">Connect plugs</button>
    </div>
  </section>
  <ConnectPlugsDialog v-model:open="dialog" />
</template>

<style scoped>
.notice p { margin: 0; color: var(--muted); }
</style>

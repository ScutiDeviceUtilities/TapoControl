import { ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

export function useDiscard(changed: () => boolean) {
  const leaving = ref(false)
  let answer: ((leave: boolean) => void) | undefined
  function settle(leave: boolean) {
    leaving.value = false
    answer?.(leave)
    answer = undefined
  }
  onBeforeRouteLeave(() => {
    if (!changed()) return true
    settle(false)
    leaving.value = true
    return new Promise<boolean>((done) => { answer = done })
  })
  return { leaving, settle }
}

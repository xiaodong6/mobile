import { onBeforeUnmount, onMounted, ref } from 'vue'
import { api } from './api'

export function usePoll(path, admin = false) {
  const poll = ref(null)
  const error = ref('')
  const online = ref(false)
  let source
  let revision = 0
  let destroyed = false

  async function refresh() {
    const request = ++revision
    try {
      const snapshot = await api.get(path)
      if (request === revision) {
        poll.value = snapshot
        error.value = ''
      }
    } catch (failure) {
      if (request === revision) error.value = failure.message
    }
  }

  onMounted(async () => {
    await refresh()
    if (destroyed || !poll.value) return
    source = new EventSource('/api' + path + '/events')
    source.addEventListener('ready', () => { online.value = true; refresh() })
    source.addEventListener('round', refresh)
    if (admin) source.addEventListener('votes', refresh)
    source.onerror = () => { online.value = false }
  })
  onBeforeUnmount(() => {
    destroyed = true
    source?.close()
  })
  return { poll, error, online, refresh }
}

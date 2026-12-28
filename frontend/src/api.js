import { ref } from 'vue'

export const kinds = { single: '单选题', multiple: '多选题', text: '简答题' }
export const surveyStates = { draft: '草稿', open: '收集中', closed: '已关闭' }
export const pollStates = { waiting: '等待开票', open: '投票中', closed: '本轮已结束', finished: '已结束' }

function describe(error) {
  if (typeof error === 'string') return error
  if (Array.isArray(error)) {
    const first = error[0]
    const field = first?.loc?.at(-1)
    const labels = { title: '标题', prompt: '题干', options: '选项', questions: '题目', file: '文件' }
    const name = labels[field] || '输入内容'
    const message = first?.msg?.replace(/^Value error, /, '')
    if (!message || /[A-Za-z]{3}/.test(message)) return `请检查${name}是否完整或超出长度限制`
    return message
  }
  return '请求失败，请稍后重试'
}

async function request(path, { method = 'GET', data, download = false } = {}) {
  let response
  try {
    const body = data instanceof FormData ? data : data === undefined ? undefined : JSON.stringify(data)
    const headers = body !== undefined && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}
    response = await fetch('/api' + path, { method, body, headers })
  } catch {
    throw new Error('连接失败，请检查网络后重试')
  }
  if (!response.ok) {
    if (response.status === 401 && path.startsWith('/admin') && !path.startsWith('/admin/auth')) {
      window.dispatchEvent(new Event('survey:expired'))
    }
    const payload = await response.json().catch(() => ({}))
    const error = new Error(describe(payload.detail))
    error.status = response.status
    throw error
  }
  if (download) return response.blob()
  return response.json()
}

export const api = {
  get: path => request(path),
  post: (path, data) => request(path, { method: 'POST', data }),
  put: (path, data) => request(path, { method: 'PUT', data }),
  async download(path, filename, data) {
    const blob = await request(path, { method: data === undefined ? 'GET' : 'POST', data, download: true })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1500)
  },
}

export function useAction() {
  const busy = ref(false)
  const error = ref('')
  const notice = ref('')
  async function run(task) {
    if (busy.value) return
    busy.value = true
    error.value = ''
    notice.value = ''
    try {
      return await task()
    } catch (failure) {
      error.value = failure.message
    } finally {
      busy.value = false
    }
  }
  return { busy, error, notice, run }
}

export function uid() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6] & 15) | 64
  bytes[8] = (bytes[8] & 63) | 128
  const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('')
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-')
}

export function blankQuestion() {
  return { key: uid(), kind: 'single', prompt: '', options: ['', ''], required: true }
}

const formatter = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
})
export const formatDate = value => value ? formatter.format(new Date(value)) : '—'

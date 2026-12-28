<script setup>
import { computed, ref } from 'vue'
import { FileUp, Pencil } from 'lucide-vue-next'
import { api, kinds, uid, useAction } from '../api'
import Modal from './Modal.vue'
import QuestionEditor from './QuestionEditor.vue'

const props = defineProps({
  intoSurvey: Boolean,
  limit: { type: Number, default: 200 },
})
const emit = defineEmits(['close', 'imported'])
const pending = ref([])
const expanded = ref(null)
const saveToBank = ref(false)
const { busy, error, run } = useAction()
const selected = computed(() => pending.value.filter(item => item.checked))

function upload(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  run(async () => {
    pending.value = []
    expanded.value = null
    const data = new FormData()
    data.append('file', file)
    const { items } = await api.post('/admin/question-imports/preview', data)
    pending.value = items.map(item => ({ ...item, key: uid(), checked: true, required: true }))
    expanded.value = pending.value.find(item => item.issues.length)?.key ?? null
  })
}

function validQuestion({ kind, prompt, options }) {
  const values = options.map(option => option.trim())
  return prompt.trim().length > 0 && prompt.trim().length <= 1000 && (kind === 'text' ? !values.length : (
    values.length >= 2 && values.length <= 26 && values.every(value => value && value.length <= 300) &&
    new Set(values).size === values.length
  ))
}

const confirm = () => run(async () => {
  const choices = selected.value
  if (!choices.length || choices.length > props.limit) return
  const bad = choices.find(item => !validQuestion(item))
  if (bad) {
    expanded.value = bad.key
    throw new Error(`请修正第 ${pending.value.indexOf(bad) + 1} 题的题干或选项，或取消勾选。`)
  }
  const questions = choices.map(({ kind, prompt, options, required }) => ({
    kind, prompt: prompt.trim(), options: options.map(option => option.trim()), required,
  }))
  const stored = !props.intoSurvey || saveToBank.value
  if (stored) {
    await api.post('/admin/question-imports/confirm', questions.map(({ kind, prompt, options }) => ({ kind, prompt, options })))
  }
  emit('imported', { questions, stored })
})

const downloadTemplate = () => run(() => api.download('/admin/question-files/template', '问卷题库导入模板.docx'))
</script>

<template>
  <Modal :title="intoSurvey ? '批量导入问卷题目' : '批量导入题目'" wide @close="!busy && emit('close')">
    <div class="import-strip">
      <FileUp :size="24" />
      <div><b>上传 Word 或文字版 PDF</b><p class="muted">使用模板排版。每次最多 200 道题，文件最大 10 MB。</p></div>
      <label class="button primary file-button">选择文件<input type="file" accept=".docx,.pdf" aria-label="选择题库文件" :disabled="busy" @change="upload"></label>
      <button class="button secondary" :disabled="busy" @click="downloadTemplate">下载 Word 模板</button>
    </div>
    <p v-if="error" class="alert error" role="alert">{{ error }}</p>
    <div v-if="pending.length" class="stack import-preview">
      <article v-for="(item, index) in pending" :key="item.key" class="question-block">
        <div class="import-item">
          <label class="check-field import-label">
            <input v-model="item.checked" type="checkbox" :disabled="busy" :aria-label="`导入第 ${index + 1} 题`">
            <span><b>{{ index + 1 }}. {{ item.prompt || '题干待补充' }}</b><small class="row-sub">{{ item.options.join(' · ') }}</small></span>
          </label>
          <span class="tag" :class="item.kind">{{ kinds[item.kind] }}</span>
          <button class="button quiet compact" :aria-expanded="expanded === item.key" :disabled="busy" @click="expanded = expanded === item.key ? null : item.key"><Pencil :size="14" /> {{ expanded === item.key ? '收起' : '校对' }}</button>
        </div>
        <p v-if="item.issues.length" class="alert error">{{ item.issues.join('，') }}</p>
        <fieldset v-if="expanded === item.key" class="import-editor" :disabled="busy">
          <QuestionEditor :item="item" :survey="intoSurvey" @change="item.issues = []" />
        </fieldset>
      </article>
    </div>
    <template #footer>
      <label v-if="intoSurvey && pending.length" class="check-field"><input v-model="saveToBank" type="checkbox" :disabled="busy"> 同时存入题库</label>
      <span v-if="selected.length > limit" class="required" role="status">当前问卷还可添加 {{ limit }} 道题</span>
      <span v-else-if="pending.length" class="muted">已选 {{ selected.length }} 道题</span>
      <button class="button primary" :disabled="busy || !selected.length || selected.length > limit" @click="confirm">{{ busy ? '处理中…' : (intoSurvey ? '加入当前问卷' : '确认入库') }}</button>
    </template>
  </Modal>
</template>

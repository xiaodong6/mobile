<script setup>
import { computed, onMounted, ref } from 'vue'
import { Download, FileUp, LibraryBig, Pencil, Plus, Search } from 'lucide-vue-next'
import { api, blankQuestion, kinds, useAction } from '../api'
import Modal from '../components/Modal.vue'
import QuestionEditor from '../components/QuestionEditor.vue'
import QuestionImport from '../components/QuestionImport.vue'

const items = ref([])
const query = ref('')
const type = ref('')
const selected = ref([])
const editing = ref(null)
const importOpen = ref(false)
const { busy, error, notice, run } = useAction()
const modalError = ref('')
const modalBusy = ref(false)
const filtered = computed(() => items.value.filter(item =>
  (!type.value || item.kind === type.value) && item.prompt.toLowerCase().includes(query.value.trim().toLowerCase()),
))
const all = computed(() => filtered.value.length > 0 && filtered.value.every(item => selected.value.includes(item.id)))
const load = async () => { items.value = await api.get('/admin/question-bank') }
onMounted(() => run(load))

function toggleAll() {
  const visible = new Set(filtered.value.map(item => item.id))
  selected.value = all.value ? selected.value.filter(id => !visible.has(id)) : [...new Set([...selected.value, ...visible])]
}
function edit(item) {
  modalError.value = ''
  editing.value = item ? { ...item, options: [...item.options] } : blankQuestion()
}
async function modalAction(task) {
  if (modalBusy.value) return
  modalBusy.value = true
  modalError.value = ''
  try { await task() } catch (failure) { modalError.value = failure.message } finally { modalBusy.value = false }
}
const save = () => modalAction(async () => {
  const { id, kind, prompt, options } = editing.value
  if (id) await api.put(`/admin/question-bank/${id}`, { kind, prompt, options })
  else await api.post('/admin/question-bank', { kind, prompt, options })
  await load()
  editing.value = null
  notice.value = id ? '题目已更新' : '已新增一道题'
})
function imported({ questions }) {
  importOpen.value = false
  run(async () => {
    notice.value = `已导入 ${questions.length} 道题`
    await load()
  })
}
const exportWord = ids => run(() => api.download('/admin/question-files/export', '问卷题库.docx', ids))
</script>

<template>
  <div class="page-head">
    <div><h1>题库管理</h1><p>整理可复用的题目，或导入 Word 和文字版 PDF。</p></div>
    <div class="row wrap"><button class="button secondary" :disabled="busy" @click="importOpen = true"><FileUp :size="17" /> 批量导入</button><button class="button primary" @click="edit()"><Plus :size="17" /> 新增题目</button></div>
  </div>
  <p v-if="error" class="alert error" role="alert">{{ error }}</p>
  <p v-if="notice" class="alert success" role="status">{{ notice }}</p>
  <section class="panel">
    <div class="toolbar">
      <div class="row wrap"><label class="search"><Search :size="17" /><input v-model="query" aria-label="搜索题干" placeholder="搜索题干"></label>
        <select v-model="type" aria-label="题型筛选"><option value="">全部题型</option><option v-for="(label, id) in kinds" :key="id" :value="id">{{ label }}</option></select></div>
      <div class="row wrap">
        <button class="button quiet compact" :disabled="busy || !selected.length" @click="exportWord(selected)"><Download :size="16" /> 导出选中 <span v-if="selected.length">({{ selected.length }})</span></button>
        <button class="button secondary compact" :disabled="busy || !items.length" @click="exportWord(null)"><Download :size="16" /> 导出全部</button>
      </div>
    </div>
    <div v-if="filtered.length" class="table-scroll"><table><thead><tr>
      <th class="selection"><input type="checkbox" aria-label="全选当前结果" :checked="all" @change="toggleAll"></th><th>题目</th><th>题型</th><th>选项</th><th class="align-right">操作</th>
    </tr></thead><tbody><tr v-for="item in filtered" :key="item.id">
      <td><input v-model="selected" type="checkbox" :value="item.id" :aria-label="`选择 ${item.prompt}`"></td>
      <td><b>{{ item.prompt }}</b></td><td><span :class="['tag', item.kind]">{{ kinds[item.kind] }}</span></td><td>{{ item.options.length || '—' }}</td>
      <td class="align-right"><button class="button quiet compact" @click="edit(item)"><Pencil :size="15" /> 编辑</button></td>
    </tr></tbody></table></div>
    <div v-else class="empty"><LibraryBig :size="31" /><p>{{ busy ? '正在加载…' : (items.length ? '没有符合条件的题目' : '题库暂时为空') }}</p></div>
  </section>

  <Modal v-if="editing" :title="editing.id ? '编辑题目' : '新增题目'" @close="!modalBusy && (editing = null)">
    <form id="bank-edit" @submit.prevent="save"><QuestionEditor :item="editing" /></form>
    <p v-if="modalError" class="alert error" role="alert">{{ modalError }}</p>
    <template #footer><button class="button primary" type="submit" form="bank-edit" :disabled="modalBusy">保存题目</button></template>
  </Modal>

  <QuestionImport v-if="importOpen" @close="importOpen = false" @imported="imported" />
</template>

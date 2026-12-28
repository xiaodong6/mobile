<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowDown, ArrowUp, Plus, Radio } from 'lucide-vue-next'
import { api, formatDate, pollStates, useAction } from '../api'
import Modal from '../components/Modal.vue'

const router = useRouter()
const polls = ref([])
const surveys = ref([])
const open = ref(false)
const surveyId = ref('')
const title = ref('')
const questions = ref([])
const selected = ref([])
const { busy, error, run } = useAction()
const ordered = computed(() => selected.value.map(id => questions.value.find(item => item.id === id)).filter(Boolean))
onMounted(() => run(async () => { polls.value = await api.get('/admin/polls') }))

const start = () => run(async () => {
  surveys.value = (await api.get('/admin/surveys')).filter(survey => survey.status !== 'draft')
  surveyId.value = ''
  title.value = ''
  selected.value = []
  questions.value = []
  open.value = true
})
function loadQuestions() {
  selected.value = []
  questions.value = []
  if (surveyId.value) run(async () => {
    const source = await api.get(`/admin/surveys/${surveyId.value}`)
    questions.value = source.questions.filter(question => question.kind === 'single')
  })
}
function move(index, offset) {
  const target = index + offset
  if (target >= 0 && target < selected.value.length) {
    const [id] = selected.value.splice(index, 1)
    selected.value.splice(target, 0, id)
  }
}
const create = () => run(async () => {
  const data = await api.post('/admin/polls', { title: title.value, survey_id: Number(surveyId.value), question_ids: selected.value })
  await router.push(`/polls/${data.id}`)
})
</script>

<template>
  <div class="page-head"><div><h1>现场投票</h1><p>从已发布问卷选取单选题，创建多轮投票。</p></div>
    <button class="button primary" :disabled="busy" @click="start"><Plus :size="17" /> 创建活动</button></div>
  <p v-if="error && !open" class="alert error" role="alert">{{ error }}</p>
  <section class="panel">
    <div class="panel-heading"><h2>投票活动</h2><span class="muted">{{ polls.length }} 场</span></div>
    <div v-if="polls.length" class="table-scroll"><table><thead><tr><th>活动名称</th><th>状态</th><th>创建时间</th><th class="align-right">操作</th></tr></thead>
      <tbody><tr v-for="item in polls" :key="item.id"><td><RouterLink class="row-title" :to="`/polls/${item.id}`">{{ item.title }}</RouterLink></td>
        <td><span :class="['tag', item.status]">{{ pollStates[item.status] }}</span></td><td>{{ formatDate(item.created_at) }}</td><td class="align-right"><RouterLink class="button quiet compact" :to="`/polls/${item.id}`">打开控制页</RouterLink></td></tr></tbody>
    </table></div>
    <div v-else class="empty"><Radio :size="30" /><p>{{ busy ? '正在加载…' : '还没有投票活动' }}</p></div>
  </section>
  <Modal v-if="open" title="创建投票活动" wide @close="!busy && (open = false)">
    <form id="poll-form" class="stack" @submit.prevent="create">
      <label>活动名称<input v-model="title" maxlength="160" placeholder="输入活动名称" required></label>
      <label>来源问卷<select v-model="surveyId" :disabled="busy" required @change="loadQuestions"><option value="">选择已发布的问卷</option>
        <option v-for="survey in surveys" :key="survey.id" :value="survey.id">{{ survey.title }}</option></select></label>
      <p v-if="!surveys.length" class="alert">请先发布一份包含单选题的问卷。</p>
      <p v-else-if="surveyId && !questions.length && !busy" class="muted">这份问卷没有单选题。</p>
      <div v-if="questions.length" class="pick-list">
        <label v-for="item in questions" :key="item.id" class="pick-row"><input v-model="selected" type="checkbox" :value="item.id"><span>{{ item.prompt }}</span></label>
      </div>
      <div v-if="ordered.length"><h3>投票顺序</h3><ol class="ordered-list"><li v-for="(item, index) in ordered" :key="item.id">
        <span>{{ item.prompt }}</span><div class="row">
          <button class="icon-button" type="button" aria-label="上移轮次" :disabled="index === 0" @click="move(index, -1)"><ArrowUp :size="15" /></button>
          <button class="icon-button" type="button" aria-label="下移轮次" :disabled="index === ordered.length - 1" @click="move(index, 1)"><ArrowDown :size="15" /></button>
        </div>
      </li></ol></div>
      <p v-if="error" class="alert error" role="alert">{{ error }}</p>
    </form>
    <template #footer><button class="button primary" form="poll-form" :disabled="busy || !selected.length">创建活动</button></template>
  </Modal>
</template>

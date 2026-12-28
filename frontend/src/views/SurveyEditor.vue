<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDown, ArrowLeft, ArrowUp, BarChart3, Eye, FileUp, LibraryBig, Plus, QrCode, Trash2 } from 'lucide-vue-next'
import { api, blankQuestion, kinds, surveyStates, uid, useAction } from '../api'
import QuestionEditor from '../components/QuestionEditor.vue'
import QuestionImport from '../components/QuestionImport.vue'
import AnswerFields from '../components/AnswerFields.vue'
import Modal from '../components/Modal.vue'
import Share from '../components/Share.vue'

const route = useRoute()
const router = useRouter()
const surveyId = ref(route.params.id ? Number(route.params.id) : null)
const survey = reactive({ title: '', description: '', status: 'draft', code: '', questions: [] })
const bank = ref([])
const selected = ref([])
const query = ref('')
const bankOpen = ref(false)
const importOpen = ref(false)
const preview = ref(false)
const share = ref(false)
const closeConfirm = ref(false)
const ready = ref(!surveyId.value)
const previewAnswers = reactive({})
const { busy, error, notice, run } = useAction()
const filtered = computed(() => bank.value.filter(item => item.prompt.includes(query.value.trim())))
const visibleSelected = computed(() => filtered.value.length > 0 && filtered.value.every(item => selected.value.includes(item.id)))
const remaining = computed(() => 200 - survey.questions.length)

function fill(data) {
  Object.assign(survey, data)
  if (data.questions) survey.questions = data.questions.map(question => ({ ...question, key: uid() }))
}
onMounted(() => {
  if (surveyId.value) run(async () => {
    fill(await api.get(`/admin/surveys/${surveyId.value}`))
    ready.value = true
  })
})
function move(index, offset) {
  const target = index + offset
  if (target >= 0 && target < survey.questions.length) {
    const [question] = survey.questions.splice(index, 1)
    survey.questions.splice(target, 0, question)
  }
}
const openBank = () => run(async () => {
  bank.value = await api.get('/admin/question-bank')
  selected.value = []
  query.value = ''
  bankOpen.value = true
})
function toggleVisible() {
  const visibleIds = new Set(filtered.value.map(item => item.id))
  selected.value = visibleSelected.value
    ? selected.value.filter(id => !visibleIds.has(id))
    : [...new Set([...selected.value, ...visibleIds])]
}
function addQuestions(items) {
  survey.questions.push(...items.map(({ kind, prompt, options, required = true }) => ({
    key: uid(), kind, prompt, options: [...options], required,
  })))
  notice.value = `已添加 ${items.length} 道题到当前问卷`
}
function addFromBank() {
  const items = bank.value.filter(item => selected.value.includes(item.id))
  if (items.length > remaining.value) return
  addQuestions(items)
  bankOpen.value = false
}
function addFromFile({ questions, stored }) {
  addQuestions(questions)
  if (stored) notice.value += '，并存入题库'
  importOpen.value = false
}
async function save(event) {
  const shouldPublish = event.submitter?.value === 'publish'
  await run(async () => {
    if (shouldPublish && !survey.questions.length) throw new Error('发布前请至少添加一道题')
    const data = { title: survey.title, description: survey.description, questions: survey.questions }
    const result = surveyId.value ? await api.put(`/admin/surveys/${surveyId.value}`, data) : await api.post('/admin/surveys', data)
    const isNew = !surveyId.value
    surveyId.value = result.id
    fill(result)
    if (shouldPublish) {
      fill(await api.post(`/admin/surveys/${surveyId.value}/publish`))
      share.value = true
    } else {
      notice.value = '草稿已保存'
    }
    if (isNew) {
      if (shouldPublish) await router.replace(`/surveys/${surveyId.value}?share=1`)
      else await router.replace(`/surveys/${surveyId.value}`)
    }
  })
}
if (route.query.share === '1') share.value = true
const closeSurvey = () => run(async () => {
  fill(await api.post(`/admin/surveys/${surveyId.value}/close`))
  closeConfirm.value = false
  notice.value = '问卷已关闭'
})
</script>

<template>
  <RouterLink class="back-link" to="/surveys"><ArrowLeft :size="16" /> 问卷管理</RouterLink>
  <div class="page-head"><div><h1>{{ surveyId ? '问卷详情' : '新建问卷' }}</h1><p v-if="ready"><span :class="['tag', survey.status]">{{ surveyStates[survey.status] }}</span></p></div>
    <div v-if="ready" class="row wrap">
      <button class="button secondary" @click="preview = true"><Eye :size="17" /> 手机预览</button>
      <template v-if="survey.status === 'draft'">
        <button class="button secondary" form="survey-form" type="submit" value="save" :disabled="busy">保存草稿</button>
        <button class="button primary" form="survey-form" type="submit" value="publish" :disabled="busy">发布问卷</button>
      </template>
      <template v-else>
        <RouterLink class="button secondary" :to="`/surveys/${surveyId}/results`"><BarChart3 :size="17" /> 查看结果</RouterLink>
        <button class="button primary" @click="share = true"><QrCode :size="17" /> 分享二维码</button>
        <button v-if="survey.status === 'open'" class="button quiet" @click="closeConfirm = true">关闭问卷</button>
      </template>
    </div>
  </div>
  <p v-if="error && !closeConfirm" class="alert error" role="alert">{{ error }}</p>
  <p v-if="notice" class="alert success" role="status">{{ notice }}</p>
  <form v-if="ready && survey.status === 'draft'" id="survey-form" class="editor-layout" @submit.prevent="save">
    <section class="panel padded editor-meta">
      <h2>基本信息</h2>
      <label>问卷标题<input v-model="survey.title" placeholder="输入问卷标题" maxlength="160" required></label>
      <label>问卷说明<textarea v-model="survey.description" placeholder="给填写者的说明（选填）" rows="4" maxlength="3000"></textarea></label>
    </section>
    <section class="stack">
      <div class="panel toolbar"><h2>问卷题目 <span class="muted">· {{ survey.questions.length }}</span></h2>
        <div class="row wrap">
          <button type="button" class="button primary compact" :disabled="busy || !remaining" @click="importOpen = true"><FileUp :size="16" /> 批量导入</button>
          <button type="button" class="button secondary compact" :disabled="busy || !remaining" @click="openBank"><LibraryBig :size="16" /> 从题库选题</button>
          <button type="button" class="button quiet compact" :disabled="busy || !remaining" @click="survey.questions.push(blankQuestion())"><Plus :size="16" /> 添加题目</button>
        </div>
      </div>
      <article v-for="(question, index) in survey.questions" :key="question.key" class="panel padded">
        <div class="question-tools"><b>第 {{ index + 1 }} 题</b><div class="row">
          <button type="button" class="icon-button" aria-label="上移题目" :disabled="index === 0" @click="move(index, -1)"><ArrowUp :size="16" /></button>
          <button type="button" class="icon-button" aria-label="下移题目" :disabled="index === survey.questions.length - 1" @click="move(index, 1)"><ArrowDown :size="16" /></button>
          <button type="button" class="icon-button danger" aria-label="移除题目" @click="survey.questions.splice(index, 1)"><Trash2 :size="16" /></button>
        </div></div>
        <QuestionEditor :item="question" survey />
      </article>
      <div v-if="!survey.questions.length" class="panel empty"><LibraryBig :size="28" /><p>可导入 Word 或文字版 PDF，也可从题库选题。</p></div>
    </section>
  </form>
  <div v-else-if="ready" class="panel padded survey-read">
    <h2>{{ survey.title }}</h2><p v-if="survey.description" class="muted">{{ survey.description }}</p>
    <ol><li v-for="question in survey.questions" :key="question.id"><b>{{ question.prompt }}</b><span class="tag">{{ kinds[question.kind] }}</span>
      <p v-if="question.options.length" class="muted">{{ question.options.join(' · ') }}</p></li></ol>
  </div>
  <Modal v-if="bankOpen" title="从题库选题" @close="bankOpen = false">
    <input v-model="query" placeholder="搜索题干" aria-label="搜索题库题干">
    <div v-if="filtered.length" class="pick-list">
      <label class="pick-row"><input type="checkbox" :checked="visibleSelected" @change="toggleVisible"><b>全选当前结果</b></label>
      <label v-for="item in filtered" :key="item.id" class="pick-row">
        <input v-model="selected" type="checkbox" :value="item.id"><span>{{ item.prompt }}</span><span class="tag">{{ kinds[item.kind] }}</span></label>
    </div>
    <p v-if="!filtered.length" class="muted">没有符合条件的题目。</p>
    <template #footer>
      <span v-if="selected.length > remaining" class="required" role="status">当前问卷还可添加 {{ remaining }} 道题</span>
      <button class="button primary" :disabled="!selected.length || selected.length > remaining" @click="addFromBank">添加 {{ selected.length }} 道题</button>
    </template>
  </Modal>
  <QuestionImport v-if="importOpen" into-survey :limit="remaining" @close="importOpen = false" @imported="addFromFile" />
  <Modal v-if="preview" title="手机预览" @close="preview = false"><div class="phone-preview"><h2>{{ survey.title || '未命名问卷' }}</h2><p class="muted">{{ survey.description }}</p>
    <AnswerFields :questions="survey.questions" :answers="previewAnswers" /><p v-if="!survey.questions.length" class="muted">问卷暂时没有题目。</p></div></Modal>
  <Share v-if="share && survey.code" kind="survey" :code="survey.code" @close="share = false" />
  <Modal v-if="closeConfirm" title="关闭问卷" @close="!busy && (closeConfirm = false)">
    <p>关闭后，手机填写入口将停止接收新答卷。</p><p v-if="error" class="alert error" role="alert">{{ error }}</p>
    <template #footer><button class="button secondary" :disabled="busy" @click="closeConfirm = false">取消</button><button class="button primary" :disabled="busy" @click="closeSurvey">确认关闭</button></template>
  </Modal>
</template>

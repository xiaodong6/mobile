<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Check, ClipboardList, Waves } from 'lucide-vue-next'
import { api, uid, useAction } from '../api'
import AnswerFields from '../components/AnswerFields.vue'

const route = useRoute()
const path = `/public/surveys/${route.params.code}`
const storageKey = 'survey-submission:' + route.params.code
const key = sessionStorage.getItem(storageKey) || uid()
sessionStorage.setItem(storageKey, key)
const survey = ref(null)
const answers = reactive({})
const submitted = ref(false)
const progress = computed(() => Object.values(answers).filter(answer => typeof answer === 'string' ? answer.trim() : answer?.length).length)
const { busy, error, run } = useAction()
onMounted(() => run(async () => { survey.value = await api.get(path) }))
const submit = () => run(async () => {
  const missing = survey.value.questions.findIndex(question => {
    const answer = answers[question.id]
    return question.required && (typeof answer === 'string' ? !answer.trim() : !answer?.length)
  })
  if (missing >= 0) throw new Error(`请完成第 ${missing + 1} 道必答题`)
  await api.post(path + '/submissions', { key, answers })
  sessionStorage.removeItem(storageKey)
  submitted.value = true
  window.scrollTo(0, 0)
})
</script>

<template>
  <main class="mobile-layout">
    <div class="mobile-brand"><span class="brand-icon"><Waves :size="18" /></span> 问卷工作台</div>
    <section v-if="submitted" class="mobile-message panel"><span class="message-icon"><Check :size="30" /></span><h1>答卷已提交</h1><p>感谢你的参与。</p></section>
    <template v-else-if="survey">
      <header class="mobile-hero"><h1>{{ survey.title }}</h1><p v-if="survey.description">{{ survey.description }}</p>
        <div v-if="survey.status === 'open'" class="mobile-progress"><span>已答 {{ progress }} / {{ survey.questions.length }} 题</span><progress :max="survey.questions.length" :value="progress"></progress></div></header>
      <form v-if="survey.status === 'open'" class="mobile-form" @submit.prevent="submit">
        <AnswerFields :questions="survey.questions" :answers="answers" />
        <p v-if="error" class="alert error" role="alert">{{ error }}</p>
        <button class="button primary full mobile-submit" :disabled="busy"><Check :size="18" /> {{ busy ? '提交中…' : '提交答卷' }}</button>
      </form>
      <section v-else class="mobile-message panel"><span class="message-icon"><ClipboardList :size="27" /></span><h2>问卷已结束收集</h2></section>
    </template>
    <p v-else class="alert" :class="{ error }" role="status">{{ error || '正在打开问卷…' }}</p>
  </main>
</template>

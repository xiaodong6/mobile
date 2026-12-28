<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, Inbox, RefreshCw } from 'lucide-vue-next'
import { api, formatDate, kinds, surveyStates, useAction } from '../api'
import BarChart from '../components/BarChart.vue'
import Modal from '../components/Modal.vue'

const route = useRoute()
const result = ref(null)
const detail = ref(null)
const tab = ref('overview')
const { busy, error, run } = useAction()
const refresh = () => run(async () => { result.value = await api.get(`/admin/surveys/${route.params.id}/results`) })
onMounted(refresh)

function answerText(question, submission) {
  const answer = submission.answers[question.id]
  if (answer === undefined) return '未作答'
  return Array.isArray(answer) ? answer.map(index => question.options[index]).join('、') : answer
}
</script>

<template>
  <RouterLink class="back-link" :to="`/surveys/${route.params.id}`"><ArrowLeft :size="16" /> 问卷详情</RouterLink>
  <div class="page-head"><div><h1>{{ result?.survey.title || '调查结果' }}</h1><p>查看答卷分布与提交明细。</p></div>
    <button class="button secondary" :disabled="busy" @click="refresh"><RefreshCw :size="17" /> 刷新结果</button></div>
  <p v-if="error" class="alert error" role="alert">{{ error }}</p>
  <template v-if="result">
    <section class="result-summary panel padded"><div><span class="muted">回收答卷</span><strong>{{ result.total }}</strong></div>
      <span :class="['tag', result.survey.status]">{{ surveyStates[result.survey.status] }}</span></section>
    <nav class="tabs" aria-label="结果视图"><button :class="{ active: tab === 'overview' }" @click="tab = 'overview'">题目统计</button><button :class="{ active: tab === 'responses' }" @click="tab = 'responses'">答卷明细</button></nav>
    <div v-if="tab === 'overview'" class="stack">
      <section v-for="(item, index) in result.statistics" :key="item.id" class="panel padded">
        <div class="question-tools"><h2>{{ index + 1 }}. {{ item.prompt }}</h2><span class="tag">{{ kinds[item.kind] }}</span></div>
        <p class="muted">本题作答 {{ item.answered }} 人</p>
        <template v-if="item.kind !== 'text'">
          <BarChart :data="item.distribution" :label="item.prompt" />
          <ul class="distribution"><li v-for="option in item.distribution" :key="option.label"><b>{{ option.label }}</b><span>{{ option.count }} 人</span><span>{{ option.percentage === null ? '—' : option.percentage + '%' }}</span></li></ul>
        </template>
        <ul v-else-if="item.texts.length" class="text-answers"><li v-for="(answer, answerIndex) in item.texts" :key="answerIndex">{{ answer }}</li></ul>
        <p v-else class="muted">暂无文字回答。</p>
      </section>
    </div>
    <section v-else class="panel">
      <div v-if="result.submissions.length" class="table-scroll"><table><thead><tr><th>答卷编号</th><th>提交时间</th><th class="align-right">操作</th></tr></thead>
        <tbody><tr v-for="item in result.submissions" :key="item.id"><td>#{{ item.id }}</td><td>{{ formatDate(item.created_at) }}</td><td class="align-right"><button class="button quiet compact" @click="detail = item">查看答卷</button></td></tr></tbody></table></div>
      <div v-else class="empty"><Inbox :size="30" /><p>还没有收到答卷。</p></div>
    </section>
    <Modal v-if="detail" :title="`答卷 #${detail.id}`" @close="detail = null">
      <p class="muted">{{ formatDate(detail.created_at) }}</p>
      <ol class="detail-list"><li v-for="question in result.statistics" :key="question.id"><b>{{ question.prompt }}</b><p>{{ answerText(question, detail) }}</p></li></ol>
    </Modal>
  </template>
</template>

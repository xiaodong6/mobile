<script setup>
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, ClipboardList, Inbox, Layers3, Plus, Radio } from 'lucide-vue-next'
import { api, formatDate, surveyStates, useAction } from '../api'

const surveys = ref([])
const questions = ref([])
const polls = ref([])
const { busy, error, run } = useAction()
const metrics = computed(() => [
  { label: '题库题目', value: questions.value.length, icon: Layers3, tone: 'mint' },
  { label: '问卷', value: surveys.value.length, icon: ClipboardList, tone: 'cream' },
  { label: '回收答卷', value: surveys.value.reduce((sum, item) => sum + item.responses, 0), icon: Inbox, tone: 'rose' },
  { label: '投票活动', value: polls.value.length, icon: Radio, tone: 'blue' },
])
onMounted(() => run(async () => {
  ;[questions.value, surveys.value, polls.value] = await Promise.all([
    api.get('/admin/question-bank'), api.get('/admin/surveys'), api.get('/admin/polls'),
  ])
}))
</script>

<template>
  <div class="page-head"><div><h1>工作台概览</h1><p>查看问卷回收情况，继续管理题库和投票活动。</p></div></div>
  <section class="hero">
    <div class="hero-copy">
      <h2>发起一份新问卷</h2>
      <p>逐题添加或从题库选题，发布后分享扫码链接。</p>
      <RouterLink to="/surveys/new" class="button hero-button"><Plus :size="17" /> 新建问卷 <ArrowRight :size="17" /></RouterLink>
    </div>
    <div class="hero-visual" aria-hidden="true">
      <div class="visual-grid"></div><div class="visual-orbit"></div>
      <div class="visual-bars"><i></i><i></i><i></i><i></i></div>
    </div>
  </section>
  <p v-if="error" class="alert error" role="alert">{{ error }}</p>
  <section class="metrics" aria-label="工作台统计">
    <article v-for="metric in metrics" :key="metric.label" class="metric">
      <div :class="['metric-icon', metric.tone]"><component :is="metric.icon" :size="20" /></div>
      <div><span class="muted">{{ metric.label }}</span><strong>{{ busy ? '—' : metric.value }}</strong></div>
    </article>
  </section>
  <section class="panel">
    <div class="panel-heading"><h2>最近问卷</h2><RouterLink to="/surveys" class="text-link">查看全部 <ArrowRight :size="15" /></RouterLink></div>
    <div v-if="surveys.length" class="table-scroll"><table><thead><tr><th>问卷名称</th><th>状态</th><th>答卷数</th><th>创建时间</th></tr></thead>
      <tbody><tr v-for="survey in surveys.slice(0, 5)" :key="survey.id">
        <td><RouterLink :to="`/surveys/${survey.id}`" class="row-title">{{ survey.title }}</RouterLink></td>
        <td><span :class="['tag', survey.status]">{{ surveyStates[survey.status] }}</span></td>
        <td>{{ survey.responses }}</td><td>{{ formatDate(survey.created_at) }}</td>
      </tr></tbody></table></div>
    <div v-else class="empty"><ClipboardList :size="29" /><p>{{ busy ? '正在加载…' : '还没有问卷' }}</p></div>
  </section>
</template>

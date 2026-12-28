<script setup>
import { computed, onMounted, ref } from 'vue'
import { BarChart3, ClipboardList, Plus, QrCode, Search } from 'lucide-vue-next'
import { api, formatDate, surveyStates, useAction } from '../api'
import Share from '../components/Share.vue'

const surveys = ref([])
const term = ref('')
const status = ref('')
const share = ref(null)
const { busy, error, run } = useAction()
const filtered = computed(() => surveys.value.filter(item => (!status.value || item.status === status.value) && item.title.toLowerCase().includes(term.value.trim().toLowerCase())))
onMounted(() => run(async () => { surveys.value = await api.get('/admin/surveys') }))
</script>

<template>
  <div class="page-head"><div><h1>问卷管理</h1><p>创建问卷、分享填写链接并查看回收结果。</p></div>
    <RouterLink class="button primary" to="/surveys/new"><Plus :size="17" /> 新建问卷</RouterLink></div>
  <p v-if="error" class="alert error" role="alert">{{ error }}</p>
  <section class="panel">
    <div class="toolbar"><div class="row wrap"><label class="search"><Search :size="17" /><input v-model="term" aria-label="搜索问卷" placeholder="搜索问卷"></label>
      <select v-model="status" aria-label="问卷状态"><option value="">全部状态</option><option v-for="(label, id) in surveyStates" :key="id" :value="id">{{ label }}</option></select></div></div>
    <div v-if="filtered.length" class="table-scroll"><table><thead><tr><th>问卷名称</th><th>状态</th><th>答卷数</th><th>创建时间</th><th class="align-right">操作</th></tr></thead><tbody>
      <tr v-for="survey in filtered" :key="survey.id">
        <td><RouterLink :to="`/surveys/${survey.id}`" class="row-title">{{ survey.title }}</RouterLink><small v-if="survey.description" class="row-sub">{{ survey.description }}</small></td>
        <td><span :class="['tag', survey.status]">{{ surveyStates[survey.status] }}</span></td><td>{{ survey.responses }}</td><td>{{ formatDate(survey.created_at) }}</td>
        <td class="align-right"><div class="row end" v-if="survey.status !== 'draft'"><button class="button quiet compact" @click="share = survey"><QrCode :size="15" /> 分享</button>
          <RouterLink class="button quiet compact" :to="`/surveys/${survey.id}/results`"><BarChart3 :size="15" /> 结果</RouterLink></div>
          <RouterLink v-else class="button quiet compact" :to="`/surveys/${survey.id}`">编辑</RouterLink></td>
      </tr>
    </tbody></table></div>
    <div v-else class="empty"><ClipboardList :size="31" /><p>{{ busy ? '正在加载…' : (surveys.length ? '没有符合条件的问卷' : '还没有问卷') }}</p></div>
  </section>
  <Share v-if="share" kind="survey" :code="share.code" @close="share = null" />
</template>

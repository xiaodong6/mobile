<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, ArrowRight, CircleStop, Eye, Play, QrCode, Radio, Users } from 'lucide-vue-next'
import { api, pollStates, useAction } from '../api'
import { usePoll } from '../pollState'
import BarChart from '../components/BarChart.vue'
import Share from '../components/Share.vue'

const route = useRoute()
const path = `/admin/polls/${route.params.id}`
const { poll, online, error: connectionError, refresh } = usePoll(path, true)
const { busy, error, run } = useAction()
const share = ref(false)
const action = name => run(async () => {
  await api.post(`${path}/actions/${name}`)
  await refresh()
})
</script>

<template>
  <RouterLink class="back-link" to="/polls"><ArrowLeft :size="16" /> 现场投票</RouterLink>
  <div class="page-head"><div><h1>{{ poll?.title || '活动控制页' }}</h1><p v-if="poll"><span :class="['tag', poll.status]">{{ pollStates[poll.status] }}</span> <span class="connection"><i :class="{ on: online }"></i>{{ online ? '实时连接' : '连接中' }}</span></p></div>
    <button v-if="poll" class="button primary" @click="share = true"><QrCode :size="17" /> 分享活动</button></div>
  <p v-if="error || connectionError" class="alert error" role="alert">{{ error || connectionError }}</p>
  <div v-if="poll" class="poll-layout">
    <section class="panel padded poll-current">
      <div class="question-tools"><span class="tag">第 {{ poll.position }} / {{ poll.round_count }} 轮</span><span class="participant-total"><Users :size="18" /><b>{{ poll.total }}</b> 人已投</span></div>
      <h2>{{ poll.question.prompt }}</h2>
      <div v-if="poll.revealed">
        <BarChart :data="poll.distribution" :label="poll.question.prompt" />
        <ul class="distribution"><li v-for="option in poll.distribution" :key="option.label"><b>{{ option.label }}</b><span>{{ option.count }} 票</span><span>{{ poll.total ? (option.count * 100 / poll.total).toFixed(1) + '%' : '—' }}</span></li></ul>
      </div>
      <div v-else class="pending-results"><Radio :size="28" /><p>{{ poll.status === 'waiting' ? '开票后将实时显示参与人数。' : '揭晓后显示各选项票数。' }}</p></div>
      <div v-if="poll.status !== 'finished'" class="poll-actions row wrap">
        <button v-if="poll.status === 'waiting'" class="button primary" :disabled="busy" @click="action('open')"><Play :size="16" /> 开始投票</button>
        <button v-if="['open', 'closed'].includes(poll.status) && !poll.revealed" class="button primary" :disabled="busy" @click="action('reveal')"><Eye :size="16" /> 揭晓结果</button>
        <button v-if="poll.status === 'open'" class="button secondary" :disabled="busy" @click="action('close')"><CircleStop :size="16" /> 结束本轮</button>
        <button v-if="poll.status === 'closed' && poll.position < poll.round_count" class="button secondary" :disabled="busy" @click="action('next')">下一轮 <ArrowRight :size="16" /></button>
        <button v-if="['closed', 'waiting'].includes(poll.status)" class="button quiet" :disabled="busy" @click="action('finish')">结束活动</button>
      </div>
    </section>
    <aside class="panel padded rounds-panel"><h2>轮次安排</h2><ol><li v-for="(round, index) in poll.rounds" :key="round.id" :class="{ current: poll.position === index + 1 }"><span>{{ String(index + 1).padStart(2, '0') }}</span>{{ round.prompt }}</li></ol></aside>
  </div>
  <Share v-if="share && poll" kind="poll" :code="poll.code" @close="share = false" />
</template>

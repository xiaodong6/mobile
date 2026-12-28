<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Check, Clock3, Radio, Waves } from 'lucide-vue-next'
import { api, pollStates, useAction } from '../api'
import { usePoll } from '../pollState'

const route = useRoute()
const path = `/public/polls/${route.params.code}`
const { poll, online, error: connectionError, refresh } = usePoll(path)
const { busy, error, run } = useAction()
const selected = ref(null)
const voted = ref(null)
watch(() => poll.value?.position, () => {
  selected.value = null
  voted.value = null
})
watch(() => poll.value?.selected, value => {
  voted.value = value ?? null
})
const submit = () => run(async () => {
  if (selected.value === null || !poll.value?.question) return
  const roundId = poll.value.question.round_id
  const result = await api.post(path + '/votes', { round_id: roundId, option: selected.value })
  if (poll.value?.question?.round_id === roundId) voted.value = result.selected
  await refresh()
})
</script>

<template>
  <main class="mobile-layout">
    <div class="mobile-brand"><span class="brand-icon"><Waves :size="18" /></span> 问卷工作台</div>
    <template v-if="poll">
      <header class="mobile-hero"><span class="connection"><i :class="{ on: online }"></i>{{ online ? '实时连接' : '连接中' }}</span><h1>{{ poll.title }}</h1>
        <div class="row wrap"><span class="mobile-round">第 {{ poll.position }} / {{ poll.round_count }} 轮</span><span :class="['tag', poll.status]">{{ pollStates[poll.status] }}</span></div></header>
      <section v-if="poll.status === 'waiting'" class="panel mobile-message"><span class="message-icon"><Clock3 :size="27" /></span><h2>等待主持人开始本轮</h2></section>
      <section v-else-if="poll.status === 'finished'" class="panel mobile-message"><span class="message-icon"><Radio :size="27" /></span><h2>投票活动已结束</h2><p>感谢你的参与。</p></section>
      <section v-else-if="poll.status === 'closed'" class="panel mobile-message"><span class="message-icon"><Clock3 :size="27" /></span><h2>本轮投票已结束</h2><p>等待主持人切换轮次。</p></section>
      <form v-else-if="poll.question" class="panel mobile-vote" @submit.prevent="submit">
        <h2>{{ poll.question.prompt }}</h2>
        <div v-if="voted !== null" class="alert success" role="status"><Check :size="18" /> 已投票：{{ poll.question.options[voted] }}</div>
        <div v-else class="answer-options">
          <label v-for="(option, index) in poll.question.options" :key="index" class="answer-option" :class="{ picked: selected === index }">
            <input v-model="selected" type="radio" name="vote" :value="index"><span>{{ option }}</span>
          </label>
        </div>
        <p v-if="error" class="alert error" role="alert">{{ error }}</p>
        <button v-if="voted === null" class="button primary full" :disabled="busy || selected === null">{{ busy ? '提交中…' : '提交投票' }}</button>
      </form>
      <p v-if="connectionError" class="alert error" role="alert">{{ connectionError }} <button class="button quiet compact" @click="refresh">重试</button></p>
    </template>
    <p v-else class="alert" :class="{ error: connectionError }" role="status">{{ connectionError || '正在打开活动…' }}</p>
  </main>
</template>

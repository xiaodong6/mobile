<script setup>
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Waves } from 'lucide-vue-next'
import { api, useAction } from '../api'
import { setAdmin } from '../main'

const form = reactive({ username: '', password: '' })
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const submit = () => run(async () => {
  setAdmin(await api.post('/admin/auth/login', form))
  const next = route.query.next
  await router.replace(typeof next === 'string' && /^\/(surveys|questions|polls)(\/|$)/.test(next) ? next : '/')
})
</script>

<template>
  <main class="login-layout">
    <section class="login-cover">
      <div class="brand"><span class="brand-icon"><Waves :size="25" /></span><span>问卷工作台<small>SURVEY STUDIO</small></span></div>
      <div class="login-art" aria-hidden="true">
        <div class="art-grid"></div><div class="art-bars"><i></i><i></i><i></i><i></i><i></i></div>
      </div>
      <div class="cover-heading"><h1>从收集答案<br>到看见结果</h1><p>问卷、题库与实时投票的管理工作台</p></div>
    </section>
    <section class="login-form-area">
      <form class="login-form" @submit.prevent="submit">
        <h2>管理员登录</h2>
        <p class="muted">登录后即可管理题库、发布问卷和发起投票。</p>
        <label>账号<input v-model="form.username" name="username" autocomplete="username" required autofocus placeholder="输入管理员账号"></label>
        <label>密码<input v-model="form.password" name="password" type="password" autocomplete="current-password" required placeholder="输入密码"></label>
        <p v-if="error" class="alert error" role="alert">{{ error }}</p>
        <button class="button primary full" :disabled="busy">{{ busy ? '正在登录…' : '登录' }} <ArrowRight :size="18" /></button>
      </form>
    </section>
  </main>
</template>

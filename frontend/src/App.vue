<script setup>
import { useRoute, useRouter } from 'vue-router'
import { ArrowUpRight, ClipboardList, LayoutDashboard, LibraryBig, LogOut, Radio, Waves } from 'lucide-vue-next'
import { admin, setAdmin } from './main'
import { api } from './api'

const route = useRoute()
const router = useRouter()
const links = [
  { to: '/', label: '概览', icon: LayoutDashboard },
  { to: '/questions', label: '题库管理', icon: LibraryBig },
  { to: '/surveys', label: '问卷管理', icon: ClipboardList },
  { to: '/polls', label: '现场投票', icon: Radio },
]

async function logout() {
  await api.post('/admin/auth/logout')
  setAdmin(null)
  router.replace('/login')
}
</script>

<template>
  <div v-if="route.meta.admin" class="shell">
    <aside class="sidebar">
      <RouterLink to="/" class="brand">
        <span class="brand-icon"><Waves :size="24" /></span>
        <span>问卷工作台<small>SURVEY STUDIO</small></span>
      </RouterLink>
      <nav aria-label="管理导航">
        <RouterLink v-for="link in links" :key="link.to" :to="link.to"
          :class="{ active: route.meta.section === link.label }">
          <component :is="link.icon" :size="18" /><span>{{ link.label }}</span>
          <ArrowUpRight v-if="route.meta.section === link.label" :size="13" class="nav-arrow" />
        </RouterLink>
      </nav>
      <div class="sidebar-foot">
        <div class="account-mark">{{ (admin?.username || 'A').slice(0, 1).toUpperCase() }}</div>
        <div class="account-label"><b>{{ admin?.username }}</b><small>管理员</small></div>
        <button class="logout-icon" type="button" title="退出登录" aria-label="退出登录" @click="logout"><LogOut :size="17" /></button>
      </div>
    </aside>
    <main class="workspace">
      <header class="topbar"><span>{{ route.meta.section }}</span><span class="topbar-right"><i></i> 管理后台</span></header>
      <div class="page"><RouterView :key="route.path" /></div>
    </main>
  </div>
  <RouterView v-else :key="route.path" />
</template>

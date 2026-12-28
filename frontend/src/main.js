import { createApp, ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { api } from './api'
import App from './App.vue'
import Login from './views/Login.vue'
import './style.css'

const Dashboard = () => import('./views/Dashboard.vue')
const Bank = () => import('./views/Bank.vue')
const Surveys = () => import('./views/Surveys.vue')
const SurveyEditor = () => import('./views/SurveyEditor.vue')
const Results = () => import('./views/Results.vue')
const Polls = () => import('./views/Polls.vue')
const PollConsole = () => import('./views/PollConsole.vue')
const MobileSurvey = () => import('./views/MobileSurvey.vue')
const MobilePoll = () => import('./views/MobilePoll.vue')

export const admin = ref(null)
export function setAdmin(user) {
  admin.value = user
}

const locked = (path, name, component, section) => ({ path, name, component, meta: { admin: true, section } })
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: Login },
    locked('/', 'dashboard', Dashboard, '概览'),
    locked('/questions', 'questions', Bank, '题库管理'),
    locked('/surveys', 'surveys', Surveys, '问卷管理'),
    locked('/surveys/new', 'survey-new', SurveyEditor, '问卷管理'),
    locked('/surveys/:id', 'survey-edit', SurveyEditor, '问卷管理'),
    locked('/surveys/:id/results', 'results', Results, '问卷管理'),
    locked('/polls', 'polls', Polls, '现场投票'),
    locked('/polls/:id', 'poll', PollConsole, '现场投票'),
    { path: '/s/:code', component: MobileSurvey },
    { path: '/live/:code', component: MobilePoll },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async target => {
  if (!target.meta.admin || admin.value) return true
  try {
    setAdmin(await api.get('/admin/auth/me'))
    return true
  } catch {
    return { name: 'login', query: target.path === '/' ? {} : { next: target.path } }
  }
})

window.addEventListener('survey:expired', () => {
  setAdmin(null)
  router.push({ name: 'login', query: { next: router.currentRoute.value.path } })
})

createApp(App).use(router).mount('#app')

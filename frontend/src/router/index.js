import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/RegisterView.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/DashboardView.vue'), meta: { title: '仪表盘' } },
      { path: 'accounts', name: 'Accounts', component: () => import('../views/AccountsView.vue'), meta: { title: '账户管理' } },
      { path: 'transactions', name: 'Transactions', component: () => import('../views/TransactionsView.vue'), meta: { title: '交易记录' } },
      { path: 'categories', name: 'Categories', component: () => import('../views/CategoriesView.vue'), meta: { title: '分类管理' } },
      { path: 'budgets', name: 'Budgets', component: () => import('../views/BudgetsView.vue'), meta: { title: '预算管理' } },
      { path: 'analytics', name: 'Analytics', component: () => import('../views/AnalyticsView.vue'), meta: { title: '消费分析' } },
      { path: 'import', name: 'Import', component: () => import('../views/ImportView.vue'), meta: { title: '账单导入' } },
      { path: 'savings', name: 'Savings', component: () => import('../views/SavingsView.vue'), meta: { title: '储蓄目标' } },
      { path: 'settings', name: 'Settings', component: () => import('../views/SettingsView.vue'), meta: { title: '个人设置' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · FinTrack` : 'FinTrack'
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: 'Login', query: { redirect: to.fullPath } }
  }
  if (to.meta.public && auth.isAuthenticated && (to.name === 'Login' || to.name === 'Register')) {
    return { name: 'Dashboard' }
  }
  return true
})

export default router

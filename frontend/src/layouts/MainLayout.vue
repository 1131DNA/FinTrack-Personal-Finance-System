<template>
  <el-container class="layout">
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <span class="logo-mark">FT</span>
        <span class="logo-text">FinTrack</span>
      </div>
      <el-menu :default-active="$route.path" router class="menu">
        <el-menu-item index="/dashboard"><el-icon><Odometer /></el-icon>仪表盘</el-menu-item>
        <el-menu-item index="/transactions"><el-icon><List /></el-icon>交易记录</el-menu-item>
        <el-menu-item index="/accounts"><el-icon><Wallet /></el-icon>账户管理</el-menu-item>
        <el-menu-item index="/categories"><el-icon><Menu /></el-icon>分类管理</el-menu-item>
        <el-menu-item index="/budgets"><el-icon><PieChart /></el-icon>预算管理</el-menu-item>
        <el-menu-item index="/analytics"><el-icon><TrendCharts /></el-icon>消费分析</el-menu-item>
        <el-menu-item index="/import"><el-icon><Upload /></el-icon>账单导入</el-menu-item>
        <el-menu-item index="/savings"><el-icon><Coin /></el-icon>储蓄目标</el-menu-item>
        <el-menu-item index="/settings"><el-icon><Setting /></el-icon>个人设置</el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <span class="header-title">{{ $route.meta.title }}</span>
        <el-dropdown @command="handleCommand">
          <span class="user-chip">
            <el-avatar :size="30" class="user-avatar">{{ userInitial }}</el-avatar>
            <span class="user-name">{{ auth.user?.nickname || auth.user?.username }}</span>
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="settings">个人设置</el-dropdown-item>
              <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

const userInitial = computed(() => {
  const name = auth.user?.nickname || auth.user?.username || 'U'
  return name.charAt(0).toUpperCase()
})

onMounted(() => {
  if (!auth.user) auth.fetchProfile().catch(() => {})
})

function handleCommand(cmd) {
  if (cmd === 'logout') {
    auth.logout()
    router.push({ name: 'Login' })
  } else if (cmd === 'settings') {
    router.push({ name: 'Settings' })
  }
}
</script>

<style scoped>
.layout {
  height: 100%;
}
.sidebar {
  background: #1d2939;
  display: flex;
  flex-direction: column;
}
.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 18px 20px;
  color: #fff;
}
.logo-mark {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #409eff, #2b6ef5);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
}
.logo-text {
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.5px;
}
.menu {
  border-right: none;
  background: transparent;
  flex: 1;
}
.menu :deep(.el-menu-item) {
  color: #a8b3c5;
}
.menu :deep(.el-menu-item:hover) {
  background: #263548;
  color: #fff;
}
.menu :deep(.el-menu-item.is-active) {
  background: #409eff;
  color: #fff;
}
.header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  z-index: 1;
}
.header-title {
  font-size: 16px;
  font-weight: 600;
}
.user-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  outline: none;
}
.user-avatar {
  background: #409eff;
}
.user-name {
  font-size: 14px;
}
.main {
  background: #f5f7fa;
  overflow-y: auto;
}
</style>

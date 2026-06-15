<template>
  <el-container class="layout-container">
    <!-- 侧边栏 -->
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <el-icon size="24" color="#fff"><Warning /></el-icon>
        <span>舆情监控系统</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        background-color="#001529"
        text-color="rgba(255,255,255,0.65)"
        active-text-color="#fff"
        class="sidebar-menu"
      >
        <el-menu-item
          v-for="item in menuItems"
          :key="item.path"
          :index="item.path"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <span class="page-title">{{ currentTitle }}</span>
        </div>
        <div class="header-right">
          <el-button
            type="primary"
            size="small"
            :loading="fetchLoading"
            @click="triggerFetch"
          >
            <el-icon><Refresh /></el-icon>
            立即抓取
          </el-button>
          <el-tag :type="schedulerRunning ? 'success' : 'danger'" size="small" style="margin-left:12px">
            {{ schedulerRunning ? '调度器运行中' : '调度器已停止' }}
          </el-tag>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { settingsApi } from '@/api'

const route = useRoute()
const fetchLoading = ref(false)
const schedulerRunning = ref(true)

const menuItems = [
  { path: '/dashboard', title: '仪表盘', icon: 'DataLine' },
  { path: '/accounts', title: '公众号管理', icon: 'ChatLineRound' },
  { path: '/articles', title: '文章列表', icon: 'Document' },
  { path: '/prompts', title: '提示词管理', icon: 'EditPen' },
  { path: '/settings', title: '系统设置', icon: 'Setting' },
]

const activeMenu = computed(() => route.path)
const currentTitle = computed(() => {
  const item = menuItems.find((m) => route.path.startsWith(m.path))
  return item?.title || ''
})

async function triggerFetch() {
  fetchLoading.value = true
  try {
    await settingsApi.triggerFetch()
    ElMessage.success('已触发全量抓取，请稍后查看文章列表')
  } finally {
    fetchLoading.value = false
  }
}

async function checkScheduler() {
  try {
    const status = await settingsApi.schedulerStatus()
    schedulerRunning.value = status.running
  } catch {}
}

onMounted(() => {
  checkScheduler()
  setInterval(checkScheduler, 30000)
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background-color: #001529;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 20px;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  flex-shrink: 0;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  overflow-y: auto;
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background-color: #1890ff !important;
}

.sidebar-menu :deep(.el-menu-item:hover) {
  background-color: rgba(255, 255, 255, 0.08) !important;
}

.header {
  background: #fff;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  height: 64px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #1a1a1a;
}

.header-right {
  display: flex;
  align-items: center;
}

.main-content {
  background: #f0f2f5;
  padding: 24px;
  overflow-y: auto;
}
</style>

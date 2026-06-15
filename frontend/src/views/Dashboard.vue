<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6" v-for="card in statCards" :key="card.label">
        <el-card shadow="never" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <p class="stat-label">{{ card.label }}</p>
              <p class="stat-value" :style="{ color: card.color }">{{ card.value }}</p>
            </div>
            <el-icon :size="40" :style="{ color: card.color + '33' }">
              <component :is="card.icon" />
            </el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top:16px">
      <!-- 趋势图 -->
      <el-col :span="16">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <div class="card-header">
              <span>近7天文章趋势</span>
              <el-radio-group v-model="trendDays" size="small" @change="loadTrend">
                <el-radio-button :value="7">7天</el-radio-button>
                <el-radio-button :value="14">14天</el-radio-button>
                <el-radio-button :value="30">30天</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <v-chart :option="trendOption" style="height:280px" autoresize />
        </el-card>
      </el-col>

      <!-- 最新负面文章 -->
      <el-col :span="8">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <span>最新负面预警</span>
          </template>
          <div v-if="stats.recent_negative?.length === 0" class="empty-tip">
            <el-icon size="32" color="#ccc"><Bell /></el-icon>
            <p>暂无负面文章</p>
          </div>
          <div
            v-for="item in stats.recent_negative"
            :key="item.id"
            class="negative-item"
            @click="openArticle(item.url)"
          >
            <el-tag type="danger" size="small" style="flex-shrink:0">{{ item.account_name }}</el-tag>
            <span class="negative-title">{{ item.title }}</span>
            <el-badge
              v-if="item.sentiment_score"
              :value="item.sentiment_score?.toFixed(1)"
              :type="item.sentiment_score >= 7 ? 'danger' : 'warning'"
            />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { dashboardApi } from '@/api'

use([CanvasRenderer, LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent])

const stats = ref({
  total_accounts: 0,
  enabled_accounts: 0,
  today_fetched: 0,
  today_negative: 0,
  today_notified: 0,
  total_articles: 0,
  total_negative: 0,
  recent_negative: [],
})
const trendData = ref([])
const trendDays = ref(7)

const statCards = computed(() => [
  { label: '监控公众号', value: `${stats.value.enabled_accounts} / ${stats.value.total_accounts}`, icon: 'ChatLineRound', color: '#1890ff' },
  { label: '今日抓取', value: stats.value.today_fetched, icon: 'Document', color: '#52c41a' },
  { label: '今日负面', value: stats.value.today_negative, icon: 'Warning', color: '#fa8c16' },
  { label: '今日通知', value: stats.value.today_notified, icon: 'Bell', color: '#f5222d' },
])

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['抓取总量', '负面文章'] },
  grid: { left: 16, right: 16, top: 40, bottom: 20, containLabel: true },
  xAxis: { type: 'category', data: trendData.value.map((d) => d.date), boundaryGap: false },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    {
      name: '抓取总量',
      type: 'line',
      data: trendData.value.map((d) => d.total),
      smooth: true,
      itemStyle: { color: '#1890ff' },
      areaStyle: { color: 'rgba(24,144,255,0.1)' },
    },
    {
      name: '负面文章',
      type: 'line',
      data: trendData.value.map((d) => d.negative),
      smooth: true,
      itemStyle: { color: '#f5222d' },
      areaStyle: { color: 'rgba(245,34,45,0.1)' },
    },
  ],
}))

async function loadStats() {
  stats.value = await dashboardApi.getStats()
}

async function loadTrend() {
  trendData.value = await dashboardApi.getTrend(trendDays.value)
}

function openArticle(url) {
  window.open(url, '_blank')
}

onMounted(() => {
  loadStats()
  loadTrend()
})
</script>

<style scoped>
.dashboard {}

.stat-row {}

.stat-card {
  border-radius: 8px;
}

.stat-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-label {
  font-size: 13px;
  color: #888;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
}

.chart-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.empty-tip {
  text-align: center;
  color: #ccc;
  padding: 24px 0;
}

.empty-tip p {
  margin-top: 8px;
  font-size: 13px;
}

.negative-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 0;
  border-bottom: 1px solid #f5f5f5;
  cursor: pointer;
  transition: background 0.2s;
}

.negative-item:hover {
  background: #fafafa;
}

.negative-item:last-child {
  border-bottom: none;
}

.negative-title {
  flex: 1;
  font-size: 13px;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>

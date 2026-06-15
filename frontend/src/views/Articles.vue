<template>
  <div>
    <el-card shadow="never" style="border-radius:8px">
      <!-- 过滤器 -->
      <el-form :inline="true" :model="filters" style="margin-bottom:16px">
        <el-form-item label="情感">
          <el-select v-model="filters.sentiment" placeholder="全部" clearable style="width:120px" @change="search">
            <el-option label="负面" value="negative" />
            <el-option label="正面" value="positive" />
            <el-option label="待分析" value="pending" />
            <el-option label="分析失败" value="error" />
          </el-select>
        </el-form-item>
        <el-form-item label="公众号">
          <el-select v-model="filters.account_id" placeholder="全部" clearable style="width:160px" @change="search">
            <el-option v-for="a in accounts" :key="a.id" :label="a.name" :value="a.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.search" placeholder="文章标题搜索" clearable style="width:200px" @keyup.enter="search" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="articles" v-loading="loading" stripe style="width:100%">
        <el-table-column label="情感" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="sentimentTagType(row.sentiment)" size="small">
              {{ sentimentLabel(row.sentiment) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="评分" width="70" align="center">
          <template #default="{ row }">
            <span v-if="row.sentiment_score !== null" :style="{ color: scoreColor(row.sentiment_score), fontWeight: 600 }">
              {{ row.sentiment_score?.toFixed(1) }}
            </span>
            <span v-else style="color:#ccc">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="account_name" label="公众号" width="130" />
        <el-table-column label="文章标题" min-width="260">
          <template #default="{ row }">
            <el-link :href="row.url" target="_blank" type="primary" :underline="false">
              {{ row.title }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column label="发布时间" width="130" align="center">
          <template #default="{ row }">{{ row.published_at ? formatTime(row.published_at) : '-' }}</template>
        </el-table-column>
        <el-table-column label="抓取时间" width="130" align="center">
          <template #default="{ row }">{{ formatTime(row.fetched_at) }}</template>
        </el-table-column>
        <el-table-column label="已通知" width="80" align="center">
          <template #default="{ row }">
            <el-icon v-if="row.notified" color="#52c41a"><Check /></el-icon>
            <el-icon v-else color="#ccc"><Minus /></el-icon>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              size="small"
              text
              type="primary"
              :loading="analyzingId === row.id"
              @click="reanalyze(row)"
            >
              重新分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        style="margin-top:16px;justify-content:flex-end"
        @size-change="load"
        @current-change="load"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import { articlesApi, accountsApi } from '@/api'

const articles = ref([])
const accounts = ref([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const analyzingId = ref(null)
const filters = ref({ sentiment: '', account_id: null, search: '' })

function sentimentTagType(s) {
  return { negative: 'danger', positive: 'success', pending: 'info', error: 'warning' }[s] || 'info'
}
function sentimentLabel(s) {
  return { negative: '负面', positive: '正面', pending: '待分析', error: '失败' }[s] || s
}
function scoreColor(score) {
  if (score >= 7) return '#f5222d'
  if (score >= 4) return '#fa8c16'
  return '#52c41a'
}
function formatTime(t) {
  return dayjs(t).format('MM-DD HH:mm')
}

function search() {
  page.value = 1
  load()
}

function resetFilters() {
  filters.value = { sentiment: '', account_id: null, search: '' }
  search()
}

async function load() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      ...(filters.value.sentiment && { sentiment: filters.value.sentiment }),
      ...(filters.value.account_id && { account_id: filters.value.account_id }),
      ...(filters.value.search && { search: filters.value.search }),
    }
    const res = await articlesApi.list(params)
    articles.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function reanalyze(row) {
  analyzingId.value = row.id
  try {
    const res = await articlesApi.analyze(row.id)
    row.sentiment = res.sentiment
    row.sentiment_score = res.score
    ElMessage.success(`分析完成：${res.sentiment === 'negative' ? '负面' : '正面'}`)
  } finally {
    analyzingId.value = null
  }
}

onMounted(async () => {
  accounts.value = await accountsApi.list()
  await load()
})
</script>

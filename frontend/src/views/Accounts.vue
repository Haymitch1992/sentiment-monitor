<template>
  <div>
    <el-card shadow="never" style="border-radius:8px">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span style="font-weight:600">公众号列表</span>
          <el-button type="primary" @click="openDialog()">
            <el-icon><Plus /></el-icon> 添加公众号
          </el-button>
        </div>
      </template>

      <el-table :data="accounts" v-loading="loading" stripe>
        <el-table-column prop="name" label="公众号名称" min-width="140" />
        <el-table-column prop="wechat_id" label="微信号/ID" min-width="160" />
        <el-table-column label="RSS订阅地址" min-width="280">
          <template #default="{ row }">
            <el-link :href="row.rss_url" target="_blank" type="primary" :underline="false">
              {{ row.rss_url }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="poll_interval" label="轮询间隔" width="100" align="center">
          <template #default="{ row }">{{ row.poll_interval }} 分钟</template>
        </el-table-column>
        <el-table-column label="上次抓取" width="160" align="center">
          <template #default="{ row }">
            {{ row.last_fetched_at ? formatTime(row.last_fetched_at) : '从未' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.enabled"
              @change="toggleEnabled(row)"
              inline-prompt
              active-text="启用"
              inactive-text="停用"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="triggerFetch(row)">
              <el-icon><Refresh /></el-icon>
            </el-button>
            <el-button size="small" text type="primary" @click="openDialog(row)">
              <el-icon><Edit /></el-icon>
            </el-button>
            <el-button size="small" text type="danger" @click="deleteAccount(row)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 添加/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editId ? '编辑公众号' : '添加公众号'" width="480px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="110px">
        <el-form-item label="公众号名称" prop="name">
          <el-input v-model="form.name" placeholder="例：人民日报" />
        </el-form-item>
        <el-form-item label="搜狗微信号" prop="wechat_id">
          <el-input v-model="form.wechat_id" placeholder="例：rmrb（推荐）或 MzI1NDE3OTYx" :disabled="!!editId" />
          <div style="font-size:12px;color:#999;margin-top:4px">
            在搜狗微信搜索公众号后，从 URL 的 query= 参数获取；也可填 __biz= 值，但推荐搜狗微信号
          </div>
        </el-form-item>
        <el-form-item label="轮询间隔" prop="poll_interval">
          <el-input-number v-model="form.poll_interval" :min="5" :max="1440" :step="5" />
          <span style="margin-left:8px;color:#888">分钟</span>
        </el-form-item>
        <el-form-item label="启用监控">
          <el-switch v-model="form.enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { accountsApi } from '@/api'

const accounts = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const editId = ref(null)
const formRef = ref()
const form = ref({ name: '', wechat_id: '', poll_interval: 30, enabled: true })

const rules = {
  name: [{ required: true, message: '请输入公众号名称' }],
  wechat_id: [{ required: true, message: '请输入搜狗微信号' }],
  poll_interval: [{ required: true, type: 'number' }],
}

function formatTime(t) {
  return dayjs(t).format('MM-DD HH:mm')
}

async function load() {
  loading.value = true
  try {
    accounts.value = await accountsApi.list()
  } finally {
    loading.value = false
  }
}

function openDialog(row = null) {
  editId.value = row?.id || null
  form.value = row
    ? { name: row.name, wechat_id: row.wechat_id, poll_interval: row.poll_interval, enabled: row.enabled }
    : { name: '', wechat_id: '', poll_interval: 30, enabled: true }
  dialogVisible.value = true
}

async function save() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (editId.value) {
      await accountsApi.update(editId.value, { name: form.value.name, poll_interval: form.value.poll_interval, enabled: form.value.enabled })
    } else {
      await accountsApi.create(form.value)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    await load()
  } finally {
    saving.value = false
  }
}

async function toggleEnabled(row) {
  try {
    await accountsApi.update(row.id, { enabled: row.enabled })
    ElMessage.success(row.enabled ? '已启用' : '已停用')
  } catch {
    row.enabled = !row.enabled
  }
}

async function triggerFetch(row) {
  try {
    await accountsApi.fetch(row.id)
    ElMessage.success(`已触发 [${row.name}] 的抓取任务`)
  } catch {}
}

async function deleteAccount(row) {
  await ElMessageBox.confirm(`确定要删除公众号「${row.name}」及其所有文章吗？`, '确认删除', { type: 'warning' })
  await accountsApi.delete(row.id)
  ElMessage.success('删除成功')
  await load()
}

onMounted(load)
</script>

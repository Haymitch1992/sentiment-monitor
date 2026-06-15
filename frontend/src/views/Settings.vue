<template>
  <div>
    <el-row :gutter="16">
      <!-- AI 配置 -->
      <el-col :span="12">
        <el-card shadow="never" style="border-radius:8px;margin-bottom:16px">
          <template #header><span style="font-weight:600">DeepSeek AI 配置</span></template>
          <el-form :model="config" label-width="130px">
            <el-form-item label="API Key">
              <el-input
                v-model="config.deepseek_api_key"
                type="password"
                show-password
                placeholder="sk-..."
              />
            </el-form-item>
            <el-form-item label="模型">
              <el-select v-model="config.deepseek_model" style="width:100%">
                <el-option label="deepseek-chat (推荐)" value="deepseek-chat" />
                <el-option label="deepseek-reasoner" value="deepseek-reasoner" />
              </el-select>
            </el-form-item>
            <el-form-item label="RSSHub 地址">
              <el-input v-model="config.rsshub_base_url" placeholder="http://rsshub:1200" />
              <div style="font-size:12px;color:#999;margin-top:4px">Docker 部署时填 http://rsshub:1200，本地调试填 http://localhost:1200</div>
            </el-form-item>
            <el-form-item label="默认轮询间隔">
              <el-input-number v-model="config.default_poll_interval" :min="5" :max="1440" :step="5" />
              <span style="margin-left:8px;color:#888">分钟</span>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- SMTP 配置 -->
        <el-card shadow="never" style="border-radius:8px">
          <template #header><span style="font-weight:600">邮件 SMTP 配置</span></template>
          <el-form :model="config" label-width="130px">
            <el-form-item label="SMTP 服务器">
              <el-input v-model="config.smtp_host" placeholder="smtp.qq.com">
                <template #append>
                  <el-select v-model="smtpPreset" style="width:120px" placeholder="快捷填写" @change="applyPreset">
                    <el-option label="QQ邮箱" value="qq" />
                    <el-option label="163邮箱" value="163" />
                    <el-option label="Gmail" value="gmail" />
                    <el-option label="企业微信" value="exmail" />
                  </el-select>
                </template>
              </el-input>
            </el-form-item>
            <el-form-item label="端口">
              <el-input-number v-model="config.smtp_port" :min="1" :max="65535" style="width:140px" />
              <el-switch v-model="config.smtp_use_ssl" active-text="SSL" inactive-text="无" style="margin-left:16px" />
            </el-form-item>
            <el-form-item label="发件人邮箱">
              <el-input v-model="config.smtp_user" placeholder="your@email.com" />
            </el-form-item>
            <el-form-item label="授权码/密码">
              <el-input v-model="config.smtp_password" type="password" show-password placeholder="SMTP 授权码" />
            </el-form-item>
          </el-form>
          <div style="text-align:right;padding-top:8px">
            <el-button @click="testSmtp" :loading="testingSmtp">测试邮件</el-button>
          </div>
        </el-card>
      </el-col>

      <!-- 收件人管理 -->
      <el-col :span="12">
        <el-card shadow="never" style="border-radius:8px;margin-bottom:16px">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-weight:600">收件人列表</span>
              <el-button type="primary" size="small" @click="recipientDialogVisible = true">
                <el-icon><Plus /></el-icon> 添加
              </el-button>
            </div>
          </template>

          <el-table :data="recipients" stripe size="small">
            <el-table-column prop="name" label="姓名" width="100" />
            <el-table-column prop="email" label="邮箱" />
            <el-table-column label="状态" width="80" align="center">
              <template #default="{ row }">
                <el-switch v-model="row.enabled" @change="toggleRecipient(row)" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="70" align="center">
              <template #default="{ row }">
                <el-button size="small" text type="danger" @click="deleteRecipient(row)">
                  <el-icon><Delete /></el-icon>
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 调度器状态 -->
        <el-card shadow="never" style="border-radius:8px">
          <template #header><span style="font-weight:600">调度器状态</span></template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="运行状态">
              <el-tag :type="schedulerStatus.running ? 'success' : 'danger'">
                {{ schedulerStatus.running ? '运行中' : '已停止' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item v-for="job in schedulerStatus.jobs" :key="job.id" :label="job.name || job.id">
              下次运行：{{ job.next_run }}
            </el-descriptions-item>
          </el-descriptions>
          <div style="margin-top:12px;display:flex;gap:8px">
            <el-button type="primary" @click="triggerFetch" :loading="fetching">立即全量抓取</el-button>
            <el-button @click="loadSchedulerStatus">刷新状态</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 保存按钮 -->
    <div style="text-align:center;margin-top:24px">
      <el-button type="primary" size="large" :loading="saving" @click="saveConfig">
        保存配置
      </el-button>
    </div>

    <!-- 添加收件人弹窗 -->
    <el-dialog v-model="recipientDialogVisible" title="添加收件人" width="400px">
      <el-form :model="recipientForm" label-width="80px">
        <el-form-item label="姓名" required>
          <el-input v-model="recipientForm.name" placeholder="例：运营团队" />
        </el-form-item>
        <el-form-item label="邮箱" required>
          <el-input v-model="recipientForm.email" placeholder="example@domain.com" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recipientDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="addRecipient">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { settingsApi, recipientsApi } from '@/api'

const config = ref({
  deepseek_api_key: '',
  deepseek_model: 'deepseek-chat',
  rsshub_base_url: 'http://rsshub:1200',
  smtp_host: 'smtp.qq.com',
  smtp_port: 465,
  smtp_user: '',
  smtp_password: '',
  smtp_use_ssl: true,
  default_poll_interval: 30,
})

const smtpPresets = {
  qq: { host: 'smtp.qq.com', port: 465, ssl: true },
  163: { host: 'smtp.163.com', port: 465, ssl: true },
  gmail: { host: 'smtp.gmail.com', port: 587, ssl: false },
  exmail: { host: 'smtp.exmail.qq.com', port: 465, ssl: true },
}

const smtpPreset = ref('')
const saving = ref(false)
const testingSmtp = ref(false)
const fetching = ref(false)
const recipients = ref([])
const schedulerStatus = ref({ running: false, jobs: [] })
const recipientDialogVisible = ref(false)
const recipientForm = ref({ name: '', email: '' })

function applyPreset(val) {
  const p = smtpPresets[val]
  if (p) {
    config.value.smtp_host = p.host
    config.value.smtp_port = p.port
    config.value.smtp_use_ssl = p.ssl
  }
}

async function loadConfig() {
  config.value = await settingsApi.get()
}

async function saveConfig() {
  saving.value = true
  try {
    await settingsApi.update(config.value)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}

async function testSmtp() {
  testingSmtp.value = true
  try {
    await settingsApi.update(config.value)
    ElMessage.info('测试邮件功能暂未实现，请保存配置后手动触发一次抓取验证')
  } finally {
    testingSmtp.value = false
  }
}

async function loadRecipients() {
  recipients.value = await recipientsApi.list()
}

async function addRecipient() {
  if (!recipientForm.value.name || !recipientForm.value.email) {
    ElMessage.warning('请填写姓名和邮箱')
    return
  }
  await recipientsApi.create(recipientForm.value)
  ElMessage.success('添加成功')
  recipientDialogVisible.value = false
  recipientForm.value = { name: '', email: '' }
  await loadRecipients()
}

async function toggleRecipient(row) {
  await recipientsApi.update(row.id, { enabled: row.enabled })
}

async function deleteRecipient(row) {
  await ElMessageBox.confirm(`确定删除收件人「${row.name}」吗？`, '确认', { type: 'warning' })
  await recipientsApi.delete(row.id)
  ElMessage.success('已删除')
  await loadRecipients()
}

async function loadSchedulerStatus() {
  schedulerStatus.value = await settingsApi.schedulerStatus()
}

async function triggerFetch() {
  fetching.value = true
  try {
    await settingsApi.triggerFetch()
    ElMessage.success('已触发全量抓取任务')
  } finally {
    fetching.value = false
  }
}

onMounted(async () => {
  await loadConfig()
  await loadRecipients()
  await loadSchedulerStatus()
})
</script>

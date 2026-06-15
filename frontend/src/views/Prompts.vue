<template>
  <div>
    <el-row :gutter="16">
      <!-- 提示词列表 -->
      <el-col :span="10">
        <el-card shadow="never" style="border-radius:8px">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-weight:600">提示词模板</span>
              <el-button type="primary" size="small" @click="openCreate">
                <el-icon><Plus /></el-icon> 新建
              </el-button>
            </div>
          </template>

          <div v-if="prompts.length === 0" class="empty">暂无提示词，请新建</div>
          <div
            v-for="p in prompts"
            :key="p.id"
            class="prompt-item"
            :class="{ active: selectedId === p.id }"
            @click="selectPrompt(p)"
          >
            <div class="prompt-item-header">
              <span class="prompt-name">{{ p.name }}</span>
              <el-tag v-if="p.is_default" type="success" size="small">默认</el-tag>
            </div>
            <p class="prompt-preview">{{ p.content.slice(0, 60) }}...</p>
            <div class="prompt-actions">
              <el-button size="small" text type="primary" @click.stop="setDefault(p)" v-if="!p.is_default">
                设为默认
              </el-button>
              <el-button size="small" text type="danger" @click.stop="deletePrompt(p)">删除</el-button>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 编辑区 -->
      <el-col :span="14">
        <el-card shadow="never" style="border-radius:8px;height:100%">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-weight:600">{{ editMode === 'create' ? '新建提示词' : '编辑提示词' }}</span>
              <el-button type="primary" :loading="saving" @click="save" :disabled="!form.name">
                保存
              </el-button>
            </div>
          </template>

          <el-form :model="form" label-width="90px">
            <el-form-item label="名称" required>
              <el-input v-model="form.name" placeholder="例：通用负面新闻检测" />
            </el-form-item>
            <el-form-item label="设为默认">
              <el-switch v-model="form.is_default" />
            </el-form-item>
            <el-form-item label="提示词内容" required>
              <el-input
                v-model="form.content"
                type="textarea"
                :rows="16"
                placeholder="在此输入系统提示词...

示例：
你是一个专业的舆情分析师。请分析以下微信公众号文章，判断其是否包含负面内容。
请以 JSON 格式返回：{is_negative: bool, reason: string, score: number}"
              />
            </el-form-item>
          </el-form>

          <el-alert type="info" :closable="false" show-icon style="margin-top:8px">
            <template #title>
              提示词将作为 system 消息发给 DeepSeek。文章标题和内容会自动追加在 user 消息中。
              请确保提示词要求模型返回 JSON 格式，包含 <code>is_negative</code>、<code>reason</code>、<code>score</code> 字段。
            </template>
          </el-alert>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { promptsApi } from '@/api'

const DEFAULT_PROMPT = `你是一个专业的舆情分析师。请分析以下微信公众号文章，判断其是否包含负面内容。

负面内容包括但不限于：
- 公司负面新闻（丑闻、违规、处罚、诉讼）
- 产品质量问题、召回事件
- 高管人事变动、离职负面
- 财务危机、债务违约
- 社会舆论危机、公关事故
- 监管处罚、政策违规

请以 JSON 格式返回分析结果，格式如下：
{
  "is_negative": true 或 false,
  "reason": "判断原因的简要说明（50字以内）",
  "score": 负面程度评分（0到10的整数，0表示完全正面，10表示极度负面）
}

只返回 JSON，不要有任何其他文字。`

const prompts = ref([])
const selectedId = ref(null)
const editMode = ref('create')
const saving = ref(false)
const form = ref({ name: '', content: DEFAULT_PROMPT, is_default: false })

async function load() {
  prompts.value = await promptsApi.list()
}

function selectPrompt(p) {
  selectedId.value = p.id
  editMode.value = 'edit'
  form.value = { name: p.name, content: p.content, is_default: p.is_default }
}

function openCreate() {
  selectedId.value = null
  editMode.value = 'create'
  form.value = { name: '', content: DEFAULT_PROMPT, is_default: false }
}

async function save() {
  if (!form.value.name || !form.value.content) {
    ElMessage.warning('请填写名称和提示词内容')
    return
  }
  saving.value = true
  try {
    if (editMode.value === 'create') {
      const p = await promptsApi.create(form.value)
      selectedId.value = p.id
      editMode.value = 'edit'
    } else {
      await promptsApi.update(selectedId.value, form.value)
    }
    ElMessage.success('保存成功')
    await load()
  } finally {
    saving.value = false
  }
}

async function setDefault(p) {
  await promptsApi.setDefault(p.id)
  ElMessage.success(`已将「${p.name}」设为默认提示词`)
  await load()
}

async function deletePrompt(p) {
  await ElMessageBox.confirm(`确定要删除提示词「${p.name}」吗？`, '确认删除', { type: 'warning' })
  await promptsApi.delete(p.id)
  ElMessage.success('删除成功')
  if (selectedId.value === p.id) openCreate()
  await load()
}

onMounted(load)
</script>

<style scoped>
.empty {
  text-align: center;
  color: #ccc;
  padding: 24px 0;
  font-size: 13px;
}

.prompt-item {
  padding: 12px;
  border-radius: 6px;
  margin-bottom: 8px;
  cursor: pointer;
  border: 1px solid #f0f0f0;
  transition: all 0.2s;
}

.prompt-item:hover {
  border-color: #1890ff;
  background: #f0f7ff;
}

.prompt-item.active {
  border-color: #1890ff;
  background: #e6f4ff;
}

.prompt-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.prompt-name {
  font-weight: 600;
  font-size: 14px;
  color: #333;
}

.prompt-preview {
  font-size: 12px;
  color: #888;
  margin-bottom: 8px;
  line-height: 1.5;
}

.prompt-actions {
  display: flex;
  gap: 4px;
}
</style>

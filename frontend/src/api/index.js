import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err.response?.data?.detail || err.message || '请求失败'
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

// 仪表盘
export const dashboardApi = {
  getStats: () => http.get('/dashboard/stats'),
  getTrend: (days = 7) => http.get('/dashboard/trend', { params: { days } }),
}

// 公众号
export const accountsApi = {
  list: () => http.get('/accounts/'),
  create: (data) => http.post('/accounts/', data),
  update: (id, data) => http.patch(`/accounts/${id}`, data),
  delete: (id) => http.delete(`/accounts/${id}`),
  fetch: (id) => http.post(`/accounts/${id}/fetch`),
}

// 文章
export const articlesApi = {
  list: (params) => http.get('/articles/', { params }),
  get: (id) => http.get(`/articles/${id}`),
  analyze: (id) => http.post(`/articles/${id}/analyze`),
}

// 提示词
export const promptsApi = {
  list: () => http.get('/prompts/'),
  create: (data) => http.post('/prompts/', data),
  update: (id, data) => http.patch(`/prompts/${id}`, data),
  delete: (id) => http.delete(`/prompts/${id}`),
  setDefault: (id) => http.post(`/prompts/${id}/set-default`),
}

// 收件人
export const recipientsApi = {
  list: () => http.get('/recipients/'),
  create: (data) => http.post('/recipients/', data),
  update: (id, data) => http.patch(`/recipients/${id}`, data),
  delete: (id) => http.delete(`/recipients/${id}`),
}

// 系统设置
export const settingsApi = {
  get: () => http.get('/settings/'),
  update: (data) => http.patch('/settings/', data),
  triggerFetch: () => http.post('/settings/trigger-fetch'),
  schedulerStatus: () => http.get('/settings/scheduler/status'),
}

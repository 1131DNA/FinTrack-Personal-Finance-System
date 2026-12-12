import request from './request'

export const authApi = {
  login: (username, password) => request.post('/auth/token/', { username, password }),
  register: (payload) => request.post('/auth/register/', payload),
  profile: () => request.get('/auth/me/'),
  updateProfile: (payload) => request.patch('/auth/me/', payload),
  changePassword: (payload) => request.post('/auth/change-password/', payload),
}

export const accountApi = {
  list: () => request.get('/accounts/'),
  create: (payload) => request.post('/accounts/', payload),
  update: (id, payload) => request.patch(`/accounts/${id}/`, payload),
  remove: (id) => request.delete(`/accounts/${id}/`),
  checkBalance: () => request.get('/accounts/check-balance/'),
  recalculate: () => request.post('/accounts/recalculate/'),
}

export const categoryApi = {
  list: () => request.get('/categories/'),
  create: (payload) => request.post('/categories/', payload),
  update: (id, payload) => request.patch(`/categories/${id}/`, payload),
  remove: (id) => request.delete(`/categories/${id}/`),
}

export const transactionApi = {
  list: (params) => request.get('/transactions/', { params }),
  create: (payload) => request.post('/transactions/', payload),
  update: (id, payload) => request.patch(`/transactions/${id}/`, payload),
  remove: (id) => request.delete(`/transactions/${id}/`),
}

export const budgetApi = {
  list: () => request.get('/budgets/'),
  create: (payload) => request.post('/budgets/', payload),
  update: (id, payload) => request.patch(`/budgets/${id}/`, payload),
  remove: (id) => request.delete(`/budgets/${id}/`),
  progress: (id) => request.get(`/budgets/${id}/progress/`),
}

export const savingsApi = {
  list: () => request.get('/savings/'),
  create: (payload) => request.post('/savings/', payload),
  update: (id, payload) => request.patch(`/savings/${id}/`, payload),
  remove: (id) => request.delete(`/savings/${id}/`),
  addRecord: (id, payload) => request.post(`/savings/${id}/records/`, payload),
  deleteRecord: (id, recordId) => request.post(`/savings/${id}/records-delete/`, { record_id: recordId }),
}

export const importApi = {
  parse: (formData) => request.post('/imports/parse/', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  confirm: (payload) => request.post('/imports/confirm/', payload),
  batches: () => request.get('/imports/batches/'),
}

export const analyticsApi = {
  dashboard: () => request.get('/analytics/dashboard/'),
  trend: (months = 6) => request.get('/analytics/trend/', { params: { months } }),
  categoryPie: (params) => request.get('/analytics/category-pie/', { params }),
  monthlyCompare: (months = 6) => request.get('/analytics/monthly-compare/', { params: { months } }),
  accountDistribution: () => request.get('/analytics/account-distribution/'),
  categoryRanking: (params) => request.get('/analytics/category-ranking/', { params }),
  balanceTrend: (months = 6) => request.get('/analytics/balance-trend/', { params: { months } }),
}

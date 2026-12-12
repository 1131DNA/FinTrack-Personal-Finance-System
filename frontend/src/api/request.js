import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import router from '../router'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

request.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

request.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    const auth = useAuthStore()
    const status = error.response?.status
    const original = error.config

    if (status === 401 && original && !original._retry && auth.refreshToken) {
      original._retry = true
      try {
        const data = await axios.post('/api/auth/token/refresh/', {
          refresh: auth.refreshToken,
        })
        auth.setTokens(data.data)
        original.headers.Authorization = `Bearer ${data.data.access}`
        return request(original)
      } catch {
        auth.logout()
        router.push({ name: 'Login' })
      }
    }

    if (status === 401) {
      auth.logout()
      router.push({ name: 'Login' })
    }

    const detail = error.response?.data?.detail
    const message = typeof detail === 'string'
      ? detail
      : error.response?.data?.message || error.message || '网络请求失败'
    if (!original?.config?.silent) {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  },
)

export default request

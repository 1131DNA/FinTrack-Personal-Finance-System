import { defineStore } from 'pinia'
import request from '../api/request'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    accessToken: localStorage.getItem('ft_access') || '',
    refreshToken: localStorage.getItem('ft_refresh') || '',
    user: JSON.parse(localStorage.getItem('ft_user') || 'null'),
  }),
  getters: {
    isAuthenticated: (state) => !!state.accessToken,
  },
  actions: {
    setTokens({ access, refresh }) {
      this.accessToken = access
      this.refreshToken = refresh
      localStorage.setItem('ft_access', access)
      localStorage.setItem('ft_refresh', refresh)
    },
    setUser(user) {
      this.user = user
      localStorage.setItem('ft_user', JSON.stringify(user))
    },
    async login(username, password) {
      const data = await request.post('/auth/token/', { username, password })
      this.setTokens(data)
      await this.fetchProfile()
    },
    async register(payload) {
      await request.post('/auth/register/', payload)
    },
    async fetchProfile() {
      const data = await request.get('/auth/me/')
      this.setUser(data)
      return data
    },
    logout() {
      this.accessToken = ''
      this.refreshToken = ''
      this.user = null
      localStorage.removeItem('ft_access')
      localStorage.removeItem('ft_refresh')
      localStorage.removeItem('ft_user')
    },
  },
})

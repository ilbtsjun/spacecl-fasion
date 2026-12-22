import axios from 'axios'
import type { InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/stores/auth'

interface RetryConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

export const http = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 15000,
})

// 요청 시 인증 토큰 추가
http.interceptors.request.use((config) => {
  const auth = useAuthStore()

  if (auth.accessToken) {
    config.headers.Authorization =
      `Bearer ${auth.accessToken}`
  }

  return config
})

// 인증 만료 시 토큰 갱신
http.interceptors.response.use(
  (response) => response,

  async (error) => {
    const originalRequest = error.config as RetryConfig | undefined
    const auth = useAuthStore()

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      auth.accessToken
    ) {
      originalRequest._retry = true

      const refreshed = await auth.refresh()

      if (refreshed && auth.accessToken) {
        originalRequest.headers.Authorization =
          `Bearer ${auth.accessToken}`

        return http(originalRequest)
      }
    }

    return Promise.reject(error)
  }
)
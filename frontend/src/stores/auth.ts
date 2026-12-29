import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import { useCheckoutStore } from '@/stores/checkout'

interface AuthUser {
  id: number
  nickname: string
  role: string
  hasProfile: boolean
}

interface TokenResponse {
  accessToken: string
  user: AuthUser
}

const authHttp = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 15000,
})

export const useAuthStore = defineStore('auth', () => {
  const user = ref<AuthUser | null>(null)
  const accessToken = ref<string | null>(null)
  const initialized = ref(false)

  const isLoggedIn = computed(
    () => !!accessToken.value && !!user.value
  )

  const isAdmin = computed(
    () => user.value?.role.toUpperCase() === 'ADMIN'
  )

  let refreshPromise: Promise<boolean> | null = null

  function setAuth(data: TokenResponse) {
    if (user.value?.id !== data.user.id) {
      useCheckoutStore().clearDraft()
  }

    accessToken.value = data.accessToken
    user.value = data.user
  }

  function clearAuth() {
    useCheckoutStore().clearDraft()
    accessToken.value = null
    user.value = null
  }

  async function login(email: string, password: string) {
    const { data } = await authHttp.post<TokenResponse>(
      '/auth/login',
      { email, password }
    )

    setAuth(data)
    initialized.value = true

    return data.user
  }

  async function signup(
    email: string,
    password: string,
    nickname: string,
    termsAgreed: boolean
  ) {
    const { data } = await authHttp.post('/auth/signup', {
      email,
      password,
      nickname,
      termsAgreed,
    })

    return data
  }

  function refresh(): Promise<boolean> {
    if (refreshPromise) return refreshPromise

    refreshPromise = (async () => {
      try {
        const { data } = await authHttp.post<TokenResponse>(
          '/auth/refresh'
        )

        setAuth(data)
        return true
      } catch {
        clearAuth()
        return false
      } finally {
        initialized.value = true
        refreshPromise = null
      }
    })()

    return refreshPromise
  }

  async function logout() {
    await authHttp.post('/auth/logout')
    clearAuth()
    initialized.value = true
  }

  return {
    user,
    accessToken,
    initialized,
    isLoggedIn,
    isAdmin,
    login,
    signup,
    refresh,
    logout,
    clearAuth,
  }
})
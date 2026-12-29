
<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const errorMessage = ref('')

async function handleLogin() {
  if (loading.value) return

  errorMessage.value = ''

  if (!email.value.trim() || !password.value) {
    errorMessage.value = '이메일과 비밀번호를 입력해 주세요.'
    return
  }

  loading.value = true

  try {
    await auth.login(email.value.trim(), password.value)

    const redirect = route.query.redirect

    await router.replace(
      typeof redirect === 'string' && redirect.startsWith('/')
        ? redirect
        : '/'
    )
  } catch (error) {
    if (isAxiosError(error)) {
      errorMessage.value =
        error.response?.data?.message ||
        '로그인에 실패했습니다. 다시 시도해 주세요.'
    } else {
      errorMessage.value = '잠시 후 다시 시도해 주세요.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="login-container">

      <div class="login-heading">
        <span class="eyebrow">CoDI / MEMBER</span>
        <h1>SIGN IN.</h1>
        <p>당신만의 스타일을 시작하세요.</p>
      </div>

      <form class="login-form" @submit.prevent="handleLogin">

        <div class="field">
          <label for="email">EMAIL / 이메일</label>

          <input
            id="email"
            v-model="email"
            type="email"
            placeholder="이메일을 입력해 주세요"
            autocomplete="email"
            required
          />
        </div>

        <div class="field">
          <label for="password">PASSWORD / 비밀번호</label>

          <div class="password-field">
            <input
              id="password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="비밀번호를 입력해 주세요"
              autocomplete="current-password"
              maxlength="64"
              required
            />

            <button
              type="button"
              class="password-toggle"
              :aria-pressed="showPassword"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'HIDE' : 'SHOW' }}
            </button>
          </div>
        </div>

        <p
          v-if="errorMessage"
          class="error-message"
          role="alert"
        >
          {{ errorMessage }}
        </p>

        <RouterLink
          to="/password-reset"
          class="forgot-password"
        >
          비밀번호를 잊으셨나요?
        </RouterLink>

        <button
          type="submit"
          class="login-button"
          :disabled="loading"
        >
          {{ loading ? '로그인 중...' : '로그인' }}
        </button>

      </form>

      <div class="signup-section">
        <p>아직 CoDI의 회원이 아니신가요?</p>

        <RouterLink to="/signup" class="signup-button">
          회원가입
        </RouterLink>
      </div>

    </section>
  </main>
</template>

<style scoped>
.login-page {
  width: 100%;
  min-height: 650px;
  padding: 90px 24px 110px;
  box-sizing: border-box;
  background: #fff;
  color: #111;
}

.login-container {
  width: 100%;
  max-width: 420px;
  margin: 0 auto;
}

.login-heading {
  text-align: center;
  margin-bottom: 48px;
}

.eyebrow {
  display: block;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 3px;
  color: #777;
  margin-bottom: 16px;
}

.login-heading h1 {
  font-size: 52px;
  font-weight: 900;
  letter-spacing: -3px;
  line-height: 1.1;
  margin: 0 0 18px;
  color: #111;
}

.login-heading p {
  font-size: 14px;
  color: #777;
  margin: 0;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.field label {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.field input {
  width: 100%;
  height: 54px;
  padding: 0 16px;
  border: 1px solid #d8d8d8;
  border-radius: 0;
  background: #fff;
  color: #111;
  font-size: 14px;
  box-sizing: border-box;
  transition: border-color 0.2s;
}

.field input::placeholder {
  color: #999;
}

.field input:focus {
  outline: none;
  border-color: #111;
}

.password-field {
  position: relative;
}

.password-field input {
  padding-right: 75px;
}

.password-toggle {
  position: absolute;
  top: 50%;
  right: 16px;
  transform: translateY(-50%);
  border: none;
  background: transparent;
  color: #777;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1px;
  cursor: pointer;
}

.login-button {
  width: 100%;
  height: 56px;
  margin-top: 6px;
  border: 1px solid #111;
  border-radius: 0;
  background: #111;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.login-button:hover {
  background: #333;
}

.login-button:disabled {
  background: #888;
  border-color: #888;
  cursor: not-allowed;
}

.error-message {
  color: #c62828;
  font-size: 13px;
  line-height: 1.6;
  margin: -8px 0 0;
}

.signup-section {
  margin-top: 36px;
  padding-top: 28px;
  border-top: 1px solid #e5e5e5;
  text-align: center;
}

.signup-section p {
  font-size: 13px;
  color: #777;
  margin: 0 0 16px;
}

.signup-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 54px;
  border: 1px solid #111;
  box-sizing: border-box;
  color: #111;
  background: #fff;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  transition: background 0.2s;
}

.signup-button:hover {
  background: #f5f5f5;
}

@media (max-width: 600px) {
  .login-page {
    min-height: auto;
    padding: 60px 24px 80px;
  }

  .login-heading h1 {
    font-size: 42px;
  }

  .login-heading {
    margin-bottom: 36px;
  }
}
.forgot-password {
  align-self: flex-end;
  margin-top: -10px;
  font-size: 12px;
  color: #777;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.forgot-password:hover {
  color: #111;
}
</style>

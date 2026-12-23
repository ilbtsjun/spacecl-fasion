
<script setup lang="ts">
import { ref, computed, onUnmounted } from 'vue'
import { RouterLink } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

const email = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const resetToken = ref('')

const step = ref(1)
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const remainingSeconds = ref(0)

let timer: ReturnType<typeof setInterval> | null = null
let expiresAt = 0

const timeLabel = computed(() => {
  const minutes = Math.floor(remainingSeconds.value / 60)
  const seconds = remainingSeconds.value % 60

  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
})

const statusLabel = computed(() => {
  if (step.value === 4) return 'COMPLETE'
  if (step.value === 3) return 'VERIFIED'
  if (step.value === 2) return 'CODE REQUESTED'
  return 'STANDBY'
})

function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

function startTimer() {
  stopTimer()
  expiresAt = Date.now() + 600000
  remainingSeconds.value = 600

  timer = setInterval(() => {
    remainingSeconds.value = Math.max(
      0,
      Math.ceil((expiresAt - Date.now()) / 1000),
    )

    if (remainingSeconds.value === 0) {
      stopTimer()
    }
  }, 1000)
}

onUnmounted(stopTimer)

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

function getErrorMessage(error: unknown) {
  if (isAxiosError(error)) {
    if (error.response?.status === 429) {
      return '요청 횟수가 너무 많습니다. 잠시 후 다시 시도해 주세요.'
    }

    const message = error.response?.data?.message

    if (typeof message === 'string') {
      return message
    }
  }

  return '요청을 처리하지 못했습니다. 다시 시도해 주세요.'
}

function restart() {
  stopTimer()
  step.value = 1
  code.value = ''
  resetToken.value = ''
  newPassword.value = ''
  confirmPassword.value = ''
  remainingSeconds.value = 0
  clearMessages()
}

async function sendCode() {
  if (loading.value || step.value > 2) return

  clearMessages()

  const address = email.value.trim().toLowerCase()

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)) {
    errorMessage.value = '올바른 이메일을 입력해 주세요.'
    return
  }

  loading.value = true

  try {
    await http.post('/auth/password-reset', {
      email: address,
    })

    email.value = address
    code.value = ''
    resetToken.value = ''
    step.value = 2

    startTimer()

    successMessage.value =
      '가입된 이메일이면 인증번호를 보냈습니다.'
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

async function verifyCode() {
  if (loading.value || step.value !== 2) return

  clearMessages()

  if (remainingSeconds.value <= 0) {
    errorMessage.value =
      '인증시간이 만료되었습니다. 인증번호를 다시 요청해 주세요.'
    return
  }

  if (!/^[0-9]{6}$/.test(code.value)) {
    errorMessage.value = '인증번호 6자리를 입력해 주세요.'
    return
  }

  loading.value = true

  try {
    const { data } = await http.post<{
      resetToken: string
    }>('/auth/password-reset/verify', {
      email: email.value,
      code: code.value,
    })

    if (!data.resetToken) {
      throw new Error('Reset token missing')
    }

    resetToken.value = data.resetToken
    code.value = ''
    step.value = 3

    stopTimer()

    successMessage.value =
      '인증이 완료되었습니다. 새 비밀번호를 입력해 주세요.'
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

async function resetPassword() {
  if (loading.value || step.value !== 3) return

  clearMessages()

  const password = newPassword.value

  if (
    password.length < 8 ||
    password.length > 64 ||
    !/[A-Za-z]/.test(password) ||
    !/[0-9]/.test(password)
  ) {
    errorMessage.value =
      '비밀번호는 영문과 숫자를 포함한 8~64자리로 입력해 주세요.'
    return
  }

  if (new TextEncoder().encode(password).length > 72) {
    errorMessage.value = '비밀번호가 너무 깁니다.'
    return
  }

  if (password !== confirmPassword.value) {
    errorMessage.value = '비밀번호가 일치하지 않습니다.'
    return
  }

  loading.value = true

  try {
    await http.post('/auth/password-reset/confirm', {
      resetToken: resetToken.value,
      newPassword: password,
    })

    resetToken.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    email.value = ''

    step.value = 4
  } catch (error) {
    if (
      isAxiosError(error) &&
      error.response?.data?.code === 'INVALID_RESET_TOKEN'
    ) {
      restart()
      errorMessage.value =
        '인증이 만료되었습니다. 다시 인증해 주세요.'
    } else {
      errorMessage.value = getErrorMessage(error)
    }
  } finally {
    loading.value = false
  }
}
</script>


<template>
  <section class="reset-page">
    <div class="reset-container">

      <header class="reset-heading">
        <span class="brand">CoDI.</span>

        <p class="eyebrow">
          PRIVATE ACCOUNT SERVICES
        </p>

        <div class="heading-line"></div>

        <h1>
          {{ step === 4 ? 'Access restored.' : 'Recover access.' }}
        </h1>

        <p class="subtitle">
          {{ step === 4 ? '비밀번호 변경 완료' : '비밀번호 재설정' }}
        </p>
      </header>

      <div v-if="step !== 4" class="form-panel">

        <form
          class="form-section"
          @submit.prevent="sendCode"
        >
          <label for="reset-email">
            Email address
          </label>

          <div class="input-row">
            <input
              id="reset-email"
              v-model="email"
              type="email"
              autocomplete="email"
              placeholder="가입한 이메일"
              :disabled="step !== 1 || loading"
              required
            />

            <button
              type="submit"
              class="inline-button"
              :disabled="loading || step > 2"
            >
              {{ step === 1 ? 'SEND CODE' : 'RESEND' }}
            </button>
          </div>

          <button
            v-if="step > 1"
            type="button"
            class="change-email"
            :disabled="loading"
            @click="restart"
          >
            Change email
          </button>
        </form>

        <form
          class="form-section"
          @submit.prevent="verifyCode"
        >
          <div class="label-row">
            <label for="reset-code">
              Verification code
            </label>

            <span v-if="step === 2" class="timer">
              {{ timeLabel }}
            </span>

            <span v-if="step === 3" class="verified">
              VERIFIED
            </span>
          </div>

          <div class="input-row">
            <input
              id="reset-code"
              v-model="code"
              type="text"
              inputmode="numeric"
              autocomplete="one-time-code"
              maxlength="6"
              placeholder="인증번호 6자리"
              :disabled="step !== 2 || loading"
            />

            <button
              type="submit"
              class="inline-button"
              :disabled="
                step !== 2 ||
                loading ||
                remainingSeconds === 0
              "
            >
              VERIFY
            </button>
          </div>
        </form>

        <form
          class="password-form"
          @submit.prevent="resetPassword"
        >
          <div class="form-section">
            <label for="new-password">
              New password
            </label>

            <div class="input-row">
              <input
                id="new-password"
                v-model="newPassword"
                type="password"
                autocomplete="new-password"
                maxlength="64"
                placeholder="새 비밀번호"
                :disabled="step !== 3 || loading"
                required
              />
            </div>

            <p class="field-note">
              영문과 숫자를 포함한 8~64자리
            </p>
          </div>

          <div class="form-section">
            <label for="confirm-password">
              Confirm password
            </label>

            <div class="input-row">
              <input
                id="confirm-password"
                v-model="confirmPassword"
                type="password"
                autocomplete="new-password"
                maxlength="64"
                placeholder="새 비밀번호 확인"
                :disabled="step !== 3 || loading"
                required
              />
            </div>
          </div>

          <p
            v-if="errorMessage"
            class="message error-message"
            role="alert"
          >
            {{ errorMessage }}
          </p>

          <p
            v-if="successMessage"
            class="message success-message"
            role="status"
          >
            {{ successMessage }}
          </p>

          <button
            type="submit"
            class="reset-button"
            :disabled="step !== 3 || loading"
          >
            {{ loading ? 'PROCESSING...' : 'RESET PASSWORD' }}
          </button>
        </form>

        <RouterLink to="/login" class="back-link">
          RETURN TO SIGN IN
        </RouterLink>

      </div>

      <div v-else class="complete-panel">
        <p>
          비밀번호가 정상적으로 변경되었습니다.<br />
          새로운 비밀번호로 로그인해 주세요.
        </p>

        <RouterLink to="/login" class="reset-button">
          RETURN TO SIGN IN
        </RouterLink>
      </div>

      <footer class="system-footer">
        <span class="status">{{ statusLabel }}</span>
        <span>CoDI. / ACCOUNT SERVICES</span>
      </footer>

    </div>
  </section>
</template>

<style scoped>
.reset-page {
  width: 100%;
  min-height: 80vh;
  padding: 90px 24px 100px;
  box-sizing: border-box;
  background: #f4f5f7;
  color: #15171a;
}

.reset-container {
  width: 100%;
  max-width: 420px;
  margin: 0 auto;
}

.reset-heading {
  text-align: center;
  margin-bottom: 52px;
}

.brand {
  display: block;
  font-size: 32px;
  font-weight: 900;
  letter-spacing: -2px;
}

.eyebrow {
  margin: 16px 0 0;
  font-size: 9px;
  font-weight: 500;
  letter-spacing: 3px;
  color: #626871;
}

.heading-line {
  width: 52px;
  height: 1px;
  margin: 26px auto;
  background: #a9adb4;
}

.reset-heading h1 {
  margin: 0;
  font-size: clamp(32px, 5vw, 42px);
  font-weight: 300;
  letter-spacing: -1.5px;
  line-height: 1.2;
}

.subtitle {
  margin: 14px 0 0;
  font-size: 12px;
  color: #626871;
  letter-spacing: 1px;
}

.form-panel,
.password-form {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
}

.form-section label {
  font-size: 12px;
  font-weight: 400;
  color: #626871;
  letter-spacing: 0.5px;
}

.input-row {
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid #a9adb4;
  transition: border-color 0.2s;
}

.input-row:focus-within {
  border-color: #15171a;
}

.input-row input {
  flex: 1;
  width: 100%;
  min-width: 0;
  height: 44px;
  padding: 0;
  box-sizing: border-box;
  border: none;
  border-radius: 0;
  outline: none;
  background: transparent;
  color: #15171a;
  font-size: 14px;
}

.input-row input::placeholder {
  color: #626871;
  opacity: 0.8;
  font-size: 12px;
}

.input-row input:disabled {
  color: #626871;
  cursor: not-allowed;
  opacity: 0.65;
}

.inline-button {
  flex-shrink: 0;
  padding: 10px 0 10px 12px;
  border: none;
  background: transparent;
  color: #15171a;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 1px;
  cursor: pointer;
}

.inline-button:hover:not(:disabled) {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.inline-button:disabled {
  color: #a9adb4;
  cursor: not-allowed;
}

.change-email {
  align-self: flex-end;
  border: none;
  padding: 4px 0;
  background: transparent;
  color: #626871;
  font-size: 11px;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}

.change-email:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.timer {
  font-size: 11px;
  color: #626871;
  font-variant-numeric: tabular-nums;
}

.verified {
  font-size: 9px;
  letter-spacing: 1.5px;
  color: #15171a;
}

.field-note {
  margin: 3px 0 0;
  font-size: 10px;
  color: #626871;
}

.message {
  margin: 0;
  font-size: 12px;
  line-height: 1.7;
}

.error-message {
  color: #a52a2a;
}

.success-message {
  color: #626871;
}

.reset-button {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  min-height: 54px;
  padding: 16px;
  box-sizing: border-box;
  border: 1px solid #15171a;
  border-radius: 0;
  background: #15171a;
  color: #f4f5f7;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 2px;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.2s;
}

.reset-button:hover:not(:disabled) {
  background: #393e45;
}

.reset-button:disabled {
  background: #a9adb4;
  border-color: #a9adb4;
  color: #454950;
  cursor: not-allowed;
}

.back-link {
  align-self: center;
  font-size: 10px;
  letter-spacing: 1.5px;
  color: #626871;
  text-decoration: none;
}

.back-link:hover {
  color: #15171a;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.complete-panel {
  text-align: center;
}

.complete-panel p {
  margin: 0 0 36px;
  font-size: 13px;
  line-height: 2;
  color: #626871;
}

.system-footer {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  margin-top: 56px;
  padding-top: 22px;
  border-top: 1px solid #dfe3e8;
  color: #626871;
  font-size: 9px;
  letter-spacing: 1.5px;
}

.status {
  font-size: 8px;
  letter-spacing: 2px;
}

@media (max-width: 600px) {
  .reset-page {
    padding: 60px 28px 70px;
  }

  .reset-heading {
    margin-bottom: 40px;
  }

  .form-panel,
  .password-form {
    gap: 26px;
  }
}
</style>

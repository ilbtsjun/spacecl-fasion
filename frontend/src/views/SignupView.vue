
<script setup lang="ts">
import { ref, computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth'
import termsText from '@/assets/legal/terms.txt?raw'

const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const nickname = ref('')

const showPassword = ref(false)
const showConfirmPassword = ref(false)

const termsAgreed = ref(false)
const privacyAgreed = ref(false)

const loading = ref(false)
const errorMessage = ref('')

const activeModal = ref<'terms' | 'privacy' | null>(null)

const allAgreed = computed({
  get: () => termsAgreed.value && privacyAgreed.value,
  set: (value: boolean) => {
    termsAgreed.value = value
    privacyAgreed.value = value
  },
})

async function handleSignup() {
  if (loading.value) return

  errorMessage.value = ''

  if (!email.value.trim()) {
    errorMessage.value = '이메일을 입력해 주세요.'
    return
  }

  if (
    password.value.length < 8 ||
    password.value.length > 64 ||
    !/[A-Za-z]/.test(password.value) ||
    !/\d/.test(password.value)
  ) {
    errorMessage.value =
      '비밀번호는 영문과 숫자를 포함한 8~64자여야 합니다.'
    return
  }

  if (password.value !== confirmPassword.value) {
    errorMessage.value = '비밀번호가 일치하지 않습니다.'
    return
  }

  if (
    nickname.value.trim().length < 2 ||
    nickname.value.trim().length > 20
  ) {
    errorMessage.value = '닉네임은 2~20자로 입력해 주세요.'
    return
  }

  if (!allAgreed.value) {
    errorMessage.value = '필수 약관에 모두 동의해 주세요.'
    return
  }

  loading.value = true

  try {
    await auth.signup(
      email.value.trim(),
      password.value,
      nickname.value.trim(),
      allAgreed.value
    )

    window.alert('회원가입이 완료되었습니다.')
    await router.push('/login')
  } catch (error) {
    if (isAxiosError(error)) {
      errorMessage.value =
        error.response?.data?.message ||
        '회원가입에 실패했습니다. 다시 시도해 주세요.'
    } else {
      errorMessage.value = '잠시 후 다시 시도해 주세요.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="signup-page">
    <section class="signup-container">

      <div class="signup-heading">
        <span class="eyebrow">CoDI / MEMBER</span>
        <h1>JOIN US.</h1>
        <p>당신의 취향을 발견하는 첫걸음.</p>
      </div>

      <form class="signup-form" @submit.prevent="handleSignup">

        <div class="field">
          <label for="signup-email">EMAIL / 이메일</label>
          <input
            id="signup-email"
            v-model="email"
            type="email"
            autocomplete="email"
            placeholder="이메일을 입력해 주세요"
            required
          />
        </div>

        <div class="field">
          <label for="signup-password">PASSWORD / 비밀번호</label>

          <div class="password-field">
            <input
              id="signup-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="new-password"
              placeholder="영문 및 숫자 포함 8자 이상"
              minlength="8"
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

        <div class="field">
          <label for="confirm-password">
            CONFIRM PASSWORD / 비밀번호 확인
          </label>

          <div class="password-field">
            <input
              id="confirm-password"
              v-model="confirmPassword"
              :type="showConfirmPassword ? 'text' : 'password'"
              autocomplete="new-password"
              placeholder="비밀번호를 다시 입력해 주세요"
              maxlength="64"
              required
            />

            <button
              type="button"
              class="password-toggle"
              :aria-pressed="showConfirmPassword"
              @click="showConfirmPassword = !showConfirmPassword"
            >
              {{ showConfirmPassword ? 'HIDE' : 'SHOW' }}
            </button>
          </div>

          <small
            v-if="confirmPassword"
            :class="password === confirmPassword
              ? 'match-message'
              : 'error-message'"
          >
            {{ password === confirmPassword
              ? '비밀번호가 일치합니다.'
              : '비밀번호가 일치하지 않습니다.' }}
          </small>
        </div>

        <div class="field">
          <label for="nickname">NICKNAME / 닉네임</label>
          <input
            id="nickname"
            v-model="nickname"
            type="text"
            autocomplete="nickname"
            placeholder="2~20자 이내로 입력해 주세요"
            minlength="2"
            maxlength="20"
            required
          />
        </div>

        <section class="agreement-section">
          <h2>AGREEMENT / 약관 동의</h2>

          <div class="agreement-box">

            <label class="agreement-row all-agreement">
              <input
                v-model="allAgreed"
                type="checkbox"
              />
              <strong>전체 동의하기</strong>
            </label>

            <div class="agreement-divider"></div>

            <div class="agreement-row">
              <label>
                <input
                  v-model="termsAgreed"
                  type="checkbox"
                />
                <span>만 14세 이상이며 이용약관에 동의합니다. (필수)</span>
              </label>

              <button
                type="button"
                class="view-terms"
                @click="activeModal = 'terms'"
              >
                내용보기
              </button>
            </div>

            <div class="agreement-row">
              <label>
                <input
                  v-model="privacyAgreed"
                  type="checkbox"
                />
                <span>개인정보 수집·이용에 동의합니다. (필수)</span>
              </label>

              <button
                type="button"
                class="view-terms"
                @click="activeModal = 'privacy'"
              >
                내용보기
              </button>
            </div>

          </div>
        </section>

        <p
          v-if="errorMessage"
          class="error-message"
          role="alert"
        >
          {{ errorMessage }}
        </p>

        <button
          type="submit"
          class="signup-button"
          :disabled="loading || !allAgreed"
        >
          {{ loading ? '가입 처리 중...' : '회원가입' }}
        </button>

      </form>

      <div class="login-section">
        <p>
          이미 CoDI의 회원이신가요?
          <RouterLink to="/login">로그인</RouterLink>
        </p>
      </div>

    </section>

    <Teleport to="body">
      <div
        v-if="activeModal"
        class="modal-overlay"
        @click.self="activeModal = null"
        @keydown.esc="activeModal = null"
      >
        <section
          class="terms-modal"
          role="dialog"
          aria-modal="true"
          aria-labelledby="terms-title"
        >
          <div class="modal-heading">
            <h2 id="terms-title">
              {{ activeModal === 'terms'
                ? '이용약관'
                : '개인정보 수집·이용 동의' }}
            </h2>

            <button
              type="button"
              aria-label="닫기"
              @click="activeModal = null"
            >
              ×
            </button>
          </div>

          <div class="modal-content">
            <p v-if="activeModal === 'terms'" class="terms-text">{{ termsText }}</p>
            <template v-else>
              <p>항목: 이메일, 비밀번호, 닉네임</p>
              <p>목적: 회원 식별, 로그인, 비밀번호 재설정 안내</p>
              <p>보유 기간: 회원 탈퇴 시까지</p>
              <p>동의를 거부할 수 있으나, 거부하면 회원가입을 할 수 없습니다.</p>
              <p>
                <a href="/privacy" target="_blank">개인정보 처리방침 전체 보기</a>
              </p>
            </template>
          </div>

          <button
            type="button"
            class="modal-close"
            @click="activeModal = null"
          >
            닫기
          </button>
        </section>
      </div>
    </Teleport>

  </main>
</template>

<style scoped>
.signup-page {
  width: 100%;
  padding: 90px 24px 110px;
  box-sizing: border-box;
  background: #fff;
  color: #111;
}

.signup-container {
  width: 100%;
  max-width: 440px;
  margin: 0 auto;
}

.signup-heading {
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

.signup-heading h1 {
  font-size: 52px;
  font-weight: 900;
  letter-spacing: -3px;
  line-height: 1.1;
  margin: 0 0 18px;
  color: #111;
}

.signup-heading p {
  font-size: 14px;
  color: #777;
}

.signup-form {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.field label,
.agreement-section h2 {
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

.match-message {
  color: #28754e;
  font-size: 12px;
}

.error-message {
  color: #c62828;
  font-size: 13px;
  line-height: 1.6;
}

.agreement-section {
  margin-top: 10px;
}

.agreement-section h2 {
  margin-bottom: 14px;
}

.agreement-box {
  padding: 20px;
  border: 1px solid #ddd;
}

.agreement-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 14px 0;
  font-size: 13px;
}

.agreement-row label,
.all-agreement {
  display: flex;
  align-items: center;
  gap: 8px;
}

.all-agreement {
  justify-content: flex-start;
  margin-top: 0;
}

.agreement-row input {
  width: 17px;
  height: 17px;
  accent-color: #111;
  cursor: pointer;
  flex-shrink: 0;
}

.agreement-divider {
  height: 1px;
  background: #e5e5e5;
}

.view-terms {
  border: none;
  background: transparent;
  color: #777;
  font-size: 11px;
  text-decoration: underline;
  cursor: pointer;
  white-space: nowrap;
}

.signup-button,
.modal-close {
  width: 100%;
  height: 56px;
  border: 1px solid #111;
  border-radius: 0;
  background: #111;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.signup-button:hover {
  background: #333;
}

.signup-button:disabled {
  background: #999;
  border-color: #999;
  cursor: not-allowed;
}

.login-section {
  margin-top: 32px;
  padding-top: 24px;
  border-top: 1px solid #e5e5e5;
  text-align: center;
  color: #777;
  font-size: 13px;
}

.login-section a {
  color: #111;
  font-weight: 600;
  text-decoration: underline;
  margin-left: 10px;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(0, 0, 0, 0.5);
}

.terms-modal {
  width: 100%;
  max-width: 520px;
  padding: 28px;
  box-sizing: border-box;
  background: #fff;
  color: #111;
}

.modal-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 18px;
  border-bottom: 1px solid #ddd;
}

.modal-heading h2 {
  font-size: 18px;
  font-weight: 700;
}

.modal-heading button {
  border: none;
  background: transparent;
  color: #111;
  font-size: 28px;
  cursor: pointer;
}

.modal-content {
  height: 280px;
  overflow-y: auto;
  padding: 20px 0;
  font-size: 14px;
  line-height: 1.8;
  color: #555;
}

.modal-content p + p {
  margin-top: 8px;
}

.modal-content a {
  color: #111;
  text-decoration: underline;
}

.terms-text {
  white-space: pre-wrap;
  word-break: keep-all;
}

.modal-close {
  margin-top: 18px;
}

@media (max-width: 600px) {
  .signup-page {
    padding: 60px 20px 80px;
  }

  .signup-heading h1 {
    font-size: 42px;
  }

  .agreement-box {
    padding: 14px;
  }

  .agreement-row {
    font-size: 12px;
  }
}
</style>

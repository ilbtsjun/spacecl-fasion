
<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { streamChat } from '@/api/chat'
import { useAuthStore } from '@/stores/auth'
import ProductCard from '@/components/ProductCard.vue'

interface ChatProduct {
  id: number
  name: string
  brand: string | null
  finalPrice: number
  thumbnailUrl: string | null
}

interface ChatMessage {
  role: 'USER' | 'ASSISTANT'
  content: string
  products?: ChatProduct[]
  faqs?: string[]
}

interface ChatSession {
  id: string
  title: string
  lastMessageAt: string
}

const auth = useAuthStore()

const isOpen = ref(false)
const input = ref('')
const messages = ref<ChatMessage[]>([])

const sessionId = ref<string | null>(
  sessionStorage.getItem('chatSessionId')
)

const sending = ref(false)
const errorMessage = ref('')
const sessions = ref<ChatSession[]>([])
const showSessions = ref(false)

let activeRequest: AbortController | null = null

const vFocus = {
  mounted: (el: HTMLElement) => el.focus()
}

function startRequest() {
  activeRequest?.abort()

  const controller = new AbortController()
  activeRequest = controller
  sending.value = true

  return controller
}

function isCurrent(controller: AbortController) {
  return activeRequest === controller &&
    !controller.signal.aborted
}

function finishRequest(controller: AbortController) {
  if (activeRequest !== controller) return

  activeRequest = null
  sending.value = false
}

function cancelRequest() {
  activeRequest?.abort()
  activeRequest = null
  sending.value = false
}

async function sendMessage() {
  const content = input.value.trim()
  if (!content || sending.value) return

  const controller = startRequest()

  messages.value.push({ role: 'USER', content })
  input.value = ''
  errorMessage.value = ''

  try {
    if (!sessionId.value) {
      const { data } = await http.post<{ id: string }>(
        '/chat/sessions',
        undefined,
        { signal: controller.signal }
      )

      if (!isCurrent(controller)) return

      sessionId.value = data.id
      sessionStorage.setItem('chatSessionId', data.id)
    }

    if (!isCurrent(controller)) return

    messages.value.push({
      role: 'ASSISTANT',
      content: ''
    })

    const answer = messages.value.at(-1)!

    await streamChat(
      sessionId.value!,
      content,
      (name, data) => {
        if (!isCurrent(controller)) return

        if (name === 'token') {
          answer.content += data.text
        } else if (name === 'products') {
          answer.products = data.items
        } else if (name === 'done') {
          answer.faqs = data.faqs
        }
      },
      controller.signal
    )

    if (!isCurrent(controller)) return

    if (!answer.content) {
      answer.content = '답변을 받지 못했습니다. 다시 질문해 주세요.'
    }

  } catch (error) {
    if (!isCurrent(controller)) return

    const last = messages.value.at(-1)

    if (last?.role === 'ASSISTANT' && !last.content) {
      messages.value.pop()
    }

    if (isAxiosError(error) && error.response?.status === 404) {
      newChat()
      errorMessage.value = '대화가 만료되었습니다. 다시 보내 주세요.'
    } else if (
      isAxiosError(error) &&
      error.response?.status === 429
    ) {
      errorMessage.value = '요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.'
    } else {
      errorMessage.value = '답변을 받지 못했습니다. 다시 시도해 주세요.'
    }

    input.value = input.value || content

  } finally {
    finishRequest(controller)
  }
}

function askFaq(question: string) {
  if (sending.value) return

  input.value = question
  sendMessage()
}

async function openChat() {
  isOpen.value = true
  showSessions.value = false

  if (!sessionId.value || messages.value.length || sending.value) {
    return
  }

  errorMessage.value = ''
  const controller = startRequest()

  try {
    const { data } = await http.get<ChatMessage[]>(
      `/chat/sessions/${sessionId.value}/messages`,
      { signal: controller.signal }
    )

    if (!isCurrent(controller)) return

    messages.value = data

  } catch (error) {
    if (!isCurrent(controller)) return

    if (isAxiosError(error) && error.response?.status === 404) {
      newChat()
    } else {
      errorMessage.value = '이전 대화를 불러오지 못했습니다.'
    }

  } finally {
    finishRequest(controller)
  }
}

async function openSessions() {
  if (sending.value || !auth.isLoggedIn) return

  errorMessage.value = ''
  const controller = startRequest()

  try {
    const { data } = await http.get<ChatSession[]>(
      '/chat/sessions',
      { signal: controller.signal }
    )

    if (!isCurrent(controller)) return

    sessions.value = data
    showSessions.value = true

  } catch {
    if (!isCurrent(controller)) return

    errorMessage.value = '지난 대화를 불러오지 못했습니다.'

  } finally {
    finishRequest(controller)
  }
}

function newChat() {
  cancelRequest()

  messages.value = []
  sessions.value = []
  input.value = ''
  sessionId.value = null
  errorMessage.value = ''
  showSessions.value = false

  sessionStorage.removeItem('chatSessionId')
}

function selectSession(id: string) {
  if (sending.value) return

  newChat()

  sessionId.value = id
  sessionStorage.setItem('chatSessionId', id)

  openChat()
}

function formatDate(value: string) {
  return new Date(value).toLocaleString('ko-KR', {
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

watch(
  () => auth.user?.id,
  (current, previous) => {
    if (previous && current !== previous) {
      newChat()
      isOpen.value = false
    }
  },
  { flush: 'sync' }
)

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    isOpen.value = false
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  cancelRequest()
  window.removeEventListener('keydown', handleKeydown)
})
</script>


<template>
  <Teleport to="body">
    <button
      type="button"
      class="chat-open"
      :aria-expanded="isOpen"
      aria-controls="codi-chat-panel"
      aria-label="CoDI AI 챗봇 열기 또는 닫기"
      @click="isOpen ? (isOpen = false) : openChat()"
    >
    <div class="launcher-stage" aria-hidden="true">
      <div class="chrome-object">
        <i
          v-for="n in 4"
          :key="n"
          class="chrome-ring"
          :style="{ '--rotation': `${n * 45}deg` }"
        ></i>
        <div class="chrome-core"></div>
      </div>
    </div>
      <span class="launcher-ai">CoDI AI</span>
    </button>

    <Transition name="chat-panel">
      <section
        v-if="isOpen"
        id="codi-chat-panel"
        class="chat-modal"
        role="dialog"
        aria-labelledby="chat-title"
      >
        <header class="modal-heading">
          <div class="chat-brand">
            <img src="/favicon.svg" class="brand-symbol" alt="" />

            <div class="brand-text">
              <h2 id="chat-title">CoDI</h2>
            </div>
          </div>

          <div class="window-controls">
            <button
              type="button"
              aria-label="최소화"
              @click="isOpen = false"
            >−</button>

            <button
              type="button"
              aria-label="닫기"
              @click="isOpen = false"
            >×</button>
          </div>
        </header>

        <div class="chat-actions">
          <button
            v-if="auth.isLoggedIn"
            type="button"
            class="chat-new"
            :disabled="sending"
            @click="showSessions ? (showSessions = false) : openSessions()"
          >
            {{ showSessions ? '돌아가기' : '지난 대화' }}
          </button>

          <button
            type="button"
            class="chat-new primary"
            :disabled="sending || (!messages.length && !showSessions)"
            @click="newChat"
          >
            새 대화 <span>＋</span>
          </button>
        </div>

        <div v-if="showSessions" class="chat-sessions">
          <span class="section-label">CONVERSATION ARCHIVE</span>

          <p v-if="!sessions.length" class="chat-empty">
            최근 7일 동안 나눈 대화가 없습니다.
          </p>

          <button
            v-for="session in sessions"
            :key="session.id"
            type="button"
            class="chat-session"
            :disabled="sending"
            @click="selectSession(session.id)"
          >
            <span>{{ session.title }}</span>
            <small>{{ formatDate(session.lastMessageAt) }}</small>
          </button>
        </div>

        <div v-else class="chat-list">
          <div class="chat-messages" aria-live="polite">

            <div v-if="!messages.length" class="welcome">
              <div class="chrome-stage" aria-hidden="true">
                <div class="chrome-object">
                  <i
                    v-for="n in 4"
                    :key="n"
                    class="chrome-ring"
                    :style="{ '--rotation': `${n * 45}deg` }"
                  ></i>
                  <div class="chrome-core"></div>
                </div>
              </div>

              <h3>Style without limits.</h3>
              <p>
                당신의 취향에 맞는 스타일을 찾아보세요.<br />
                CoDI가 함께할게요.
              </p>

              <div class="welcome-prompts">
                <button
                  type="button"
                  :disabled="sending"
                  @click="askFaq('오늘 입을 코디 추천해줘')"
                >
                  오늘의 코디 추천 <span>↗</span>
                </button>
                <button
                  type="button"
                  :disabled="sending"
                  @click="askFaq('10만원 이하 코디 추천해줘')"
                >
                  예산별 코디 추천 <span>↗</span>
                </button>
                <button
                  type="button"
                  :disabled="sending"
                  @click="askFaq('배송은 얼마나 걸리나요?')"
                >
                  배송 및 주문 문의 <span>↗</span>
                </button>
              </div>
            </div>

            <template
              v-for="(message, index) in messages"
              :key="index"
            >
              <div
                class="message-group"
                :class="{ 'user-group': message.role === 'USER' }"
              >
                <span
                  v-if="message.role === 'ASSISTANT'"
                  class="message-label"
                >
                  <img src="/favicon.svg" class="message-icon" alt="" />
                  CoDI
                </span>

                <p
                  class="message"
                  :class="{ mine: message.role === 'USER' }"
                >
                  <span v-if="message.content">
                    {{ message.content }}
                  </span>

                  <span v-else class="typing">
                    <span class="chrome-loader" aria-hidden="true"></span>
                    <small>답변 생성 중</small>
                  </span>
                </p>
              </div>

              <div
                v-if="message.products?.length"
                class="recommendations"
              >
                <div class="recommendation-heading">
                  <span>SELECTED ITEMS</span>
                  <span>{{ message.products.length }} ITEMS</span>
                </div>

                <div class="chat-products">
                  <RouterLink
                    v-for="product in message.products"
                    :key="product.id"
                    :to="{
                      name: 'product-detail',
                      params: { id: product.id }
                    }"
                    class="product-link"
                    @click="isOpen = false"
                  >
                    <ProductCard
                      :name="product.name"
                      :brand="product.brand ?? undefined"
                      :price="product.finalPrice"
                      :image-url="product.thumbnailUrl ?? undefined"
                    />
                  </RouterLink>
                </div>
              </div>

              <div
                v-if="message.faqs?.length"
                class="chat-faqs"
              >
                <button
                  v-for="question in message.faqs"
                  :key="question"
                  type="button"
                  :disabled="sending"
                  @click="askFaq(question)"
                >
                  {{ question }} ↗
                </button>
              </div>
            </template>
          </div>
        </div>

        <p
          v-if="errorMessage"
          class="chat-error"
          role="alert"
        >
          {{ errorMessage }}
        </p>

        <footer v-if="!showSessions" class="chat-footer">
          <form class="chat-form" @submit.prevent="sendMessage">
            <input
              v-model="input"
              v-focus
              type="text"
              maxlength="1000"
              placeholder="메시지를 입력하세요"
              aria-label="메시지"
            />

            <button
              type="submit"
              aria-label="메시지 전송"
              :disabled="!input.trim() || sending"
            >
              <svg
                viewBox="0 0 24 24"
                width="23"
                height="23"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M4 12H20M13 5L20 12L13 19"
                  stroke="currentColor"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </button>
          </form>

        </footer>
      </section>
    </Transition>
  </Teleport>
</template>

<style scoped>
.chat-open,
.chat-modal {
  font-family: inherit;
  box-sizing: border-box;
}

.chat-open {
  position: fixed;
  right: 26px;
  bottom: calc(24px + env(safe-area-inset-bottom));
  z-index: 9999;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 68px;
  height: 68px;
  padding: 0;
  border: 1px solid #a9adb4;
  border-radius: 50%;
  background: linear-gradient(145deg, #353535, #080808 70%);
  color: #f4f5f7;
  box-shadow:
    inset 0 1px 3px rgba(255, 255, 255, .2),
    0 6px 24px rgba(0, 0, 0, .25);
  cursor: pointer;
  transition: background .25s, border-color .25s, color .25s;
}

.launcher-logo {
  font-size: 19px;
  font-weight: 800;
  letter-spacing: -1px;
  line-height: 1.1;
}

.launcher-ai {
  margin-top: 3px;
  font-size: 12px;
  letter-spacing: 2px;
}

.chat-open:hover {
  background: #dfe3e8;
  color: #15171a;
  border-color: #fff;
}

.chat-modal {
  position: fixed;
  right: 26px;
  bottom: calc(108px + env(safe-area-inset-bottom));
  z-index: 9998;
  display: flex;
  flex-direction: column;
  width: 460px;
  max-width: calc(100vw - 32px);
  height: min(640px, calc(100dvh - 132px - env(safe-area-inset-bottom)));
  padding: 22px;
  overflow: hidden;
  border: 1px solid #898989;
  border-radius: 24px;
  background: linear-gradient(145deg, #242424 0%, #101010 30%, #090909 100%);
  color: #f4f5f7;
  box-shadow:
    inset 0 1px 2px rgba(255, 255, 255, .14),
    0 18px 60px rgba(0, 0, 0, .35);
  color-scheme: dark;
}

.chat-modal *,
.chat-modal *::before,
.chat-modal *::after {
  box-sizing: border-box;
}

.chat-modal button,
.chat-modal input {
  font-family: inherit;
}

.chat-modal button {
  cursor: pointer;
}

.chat-modal button:disabled {
  opacity: .4;
  cursor: not-allowed;
}

.chat-modal button:focus-visible,
.chat-modal a:focus-visible,
.chat-open:focus-visible {
  outline: 2px solid #dfe3e8;
  outline-offset: 3px;
}

.modal-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
  gap: 10px;
}

.chat-brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-symbol {
  width: 29px;
  height: 29px;
  flex-shrink: 0;
  color: #e5e5e5;
}

.brand-text h2 {
  margin: 0;
  color: #f4f5f7;
  font-size: 21px;
  font-weight: 700;
  letter-spacing: -.7px;
}

.brand-text > span {
  display: block;
  margin-top: 5px;
  color: #a9adb4;
  font-size: 9px;
  letter-spacing: 1.6px;
}

.window-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}

.window-controls button {
  width: 32px;
  height: 36px;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #e5e5e5;
  font-size: 24px;
  transition: background .2s;
}

.window-controls button:hover {
  background: #333;
}

.chat-actions {
  display: flex;
  justify-content: flex-end;
  flex-shrink: 0;
  gap: 8px;
  padding: 17px 0 15px;
  border-bottom: 1px solid #363636;
}

.chat-new {
  min-height: 34px;
  padding: 7px 16px;
  border: 1px solid #555;
  border-radius: 30px;
  background: transparent;
  color: #e5e5e5;
  font-size: 12px;
  transition: background .2s, border-color .2s;
}

.chat-new.primary {
  background: linear-gradient(145deg, #505050, #292929);
  border-color: #777;
}

.chat-new:hover:not(:disabled) {
  background: #454545;
  border-color: #a9adb4;
}

.chat-list,
.chat-sessions {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: #484848 transparent;
}

.chat-list {
  display: flex;
  flex-direction: column-reverse;
}

.chat-messages {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-bottom: auto;
  padding: 18px 2px;
}

.welcome {
  padding: 24px 6px;
}

.welcome-symbol {
  display: block;
  margin-bottom: 18px;
  color: #dfe3e8;
  font-size: 48px;
  line-height: 1;
}

.section-label {
  color: #a9adb4;
  font-size: 10px;
  letter-spacing: 2px;
}

.welcome h3 {
  margin: 10px 0 14px;
  color: #f4f5f7;
  font-size: 32px;
  font-weight: 500;
  letter-spacing: -1.5px;
}

.welcome p {
  margin: 0 0 26px;
  color: #b5b5b5;
  font-size: 13px;
  line-height: 1.8;
}

.welcome-prompts {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.welcome-prompts button {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 13px 15px;
  border: 1px solid #414141;
  border-radius: 10px;
  background: #1c1c1c;
  color: #e5e5e5;
  font-size: 12px;
  text-align: left;
  transition: background .2s;
}

.welcome-prompts button:hover:not(:disabled) {
  background: #353535;
}

.message-group {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.user-group {
  align-items: flex-end;
}

.message-label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #d5d5d5;
  font-size: 11px;
  font-weight: 600;
}

.message-label span {
  font-size: 18px;
}

.message {
  max-width: 92%;
  margin: 0;
  padding: 12px 15px;
  border: 1px solid #414141;
  border-radius: 14px 14px 14px 2px;
  background: linear-gradient(135deg, #2b2b2b, #202020);
  color: #ededed;
  font-size: 13px;
  line-height: 1.8;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.message.mine {
  max-width: 86%;
  border-color: #535353;
  border-radius: 14px 14px 2px 14px;
  background: #404040;
  color: #fff;
}

.recommendations {
  min-width: 0;
}

.recommendation-heading {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  color: #a9adb4;
  font-size: 9px;
  letter-spacing: 1.3px;
}

.chat-products {
  display: flex;
  gap: 9px;
  overflow-x: auto;
  padding-bottom: 8px;
  scrollbar-width: thin;
  scrollbar-color: #555 transparent;
  scroll-snap-type: x proximity;
}

.product-link {
  flex: 0 0 calc((100% - 18px) / 3);
  min-width: 0;
  overflow: hidden;
  border: 1px solid #414141;
  border-radius: 10px;
  background: #1c1c1c;
  color: #f4f5f7;
  text-decoration: none;
  scroll-snap-align: start;
  transition: border-color .2s, background .2s;
}

.product-link:hover {
  border-color: #b5b5b5;
  background: #303030;
}

.product-link :deep(article) {
  margin: 0;
  border: 0;
  background: transparent;
  color: #f4f5f7;
  box-shadow: none;
}

.product-link :deep(img) {
  display: block;
  width: 100%;
  object-fit: cover;
}

.product-link :deep(p),
.product-link :deep(h3),
.product-link :deep(h4),
.product-link :deep(span),
.product-link :deep(strong) {
  color: #e5e5e5;
  font-size: 11px;
}

.chat-faqs {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.chat-faqs button {
  padding: 8px 12px;
  border: 1px solid #4a4a4a;
  border-radius: 30px;
  background: #202020;
  color: #dfe3e8;
  font-size: 11px;
  transition: background .2s;
}

.chat-faqs button:hover:not(:disabled) {
  background: #404040;
}

.chat-sessions {
  padding: 20px 0;
}

.chat-session {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  padding: 17px 10px;
  border: 0;
  border-bottom: 1px solid #363636;
  background: transparent;
  color: #e5e5e5;
  font-size: 13px;
  text-align: left;
  transition: background .2s;
}

.chat-session:hover:not(:disabled) {
  background: #252525;
}

.chat-session span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-session small {
  flex-shrink: 0;
  color: #a9adb4;
  font-size: 10px;
}

.chat-empty {
  padding: 20px 0;
  color: #a9adb4;
  font-size: 13px;
}

.chat-error {
  flex-shrink: 0;
  margin: 0 0 10px;
  color: #ffaaaa;
  font-size: 12px;
  overflow-wrap: anywhere;
}

.chat-footer {
  flex-shrink: 0;
  padding-top: 12px;
  border-top: 1px solid #363636;
}

.chat-form {
  display: flex;
  align-items: center;
  min-height: 49px;
  overflow: hidden;
  border: 1px solid #666;
  border-radius: 15px;
  background: #242424;
  transition: border-color .2s;
}

.chat-form:focus-within {
  border-color: #dfe3e8;
}

.chat-form input {
  flex: 1;
  min-width: 0;
  height: 48px;
  padding: 0 14px;
  border: 0;
  outline: none;
  background: transparent;
  color: #f4f5f7;
  font-size: 14px;
}

.chat-form input::placeholder {
  color: #aaa;
}

.chat-form button {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  align-self: stretch;
  width: 52px;
  border: 0;
  border-left: 1px solid #414141;
  background: #101010;
  color: #f4f5f7;
  transition: background .2s, color .2s;
}

.chat-form button:hover:not(:disabled) {
  background: #dfe3e8;
  color: #15171a;
}

.footer-caption {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-top: 12px;
  color: #a9adb4;
  font-size: 8px;
  letter-spacing: 1.2px;
}

.typing {
  display: flex;
  align-items: center;
  gap: 5px;
  min-height: 22px;
}

.typing i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #dfe3e8;
  animation: typing-pulse 1.2s infinite;
}

.typing i:nth-child(2) {
  animation-delay: .15s;
}

.typing i:nth-child(3) {
  animation-delay: .3s;
}

.typing small {
  margin-left: 6px;
  color: #b5b5b5;
  font-size: 11px;
}

@keyframes typing-pulse {
  0%, 80%, 100% { opacity: .3; }
  40% { opacity: 1; }
}

.chat-panel-enter-active,
.chat-panel-leave-active {
  transition: opacity .25s ease, transform .25s ease;
}

.chat-panel-enter-from,
.chat-panel-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(.98);
}

@media (max-width: 600px) {
  .chat-open {
    right: 14px;
    bottom: calc(14px + env(safe-area-inset-bottom));
    width: 58px;
    height: 58px;
  }

  .launcher-logo {
    font-size: 17px;
  }

  .chat-modal {
    right: 10px;
    bottom: calc(86px + env(safe-area-inset-bottom));
    width: calc(100vw - 20px);
    max-width: none;
    height: min(640px, calc(100dvh - 100px - env(safe-area-inset-bottom)));
    padding: 16px;
    border-radius: 20px;
  }

  .brand-text h2 {
    font-size: 18px;
  }

  .brand-text > span {
    font-size: 8px;
  }

  .chat-form input {
    font-size: 16px;
  }

  .message {
    font-size: 13px;
  }

  .footer-caption {
    font-size: 7px;
    letter-spacing: .7px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .chat-panel-enter-active,
  .chat-panel-leave-active,
  .chat-open,
  .chat-modal * {
    transition: none !important;
    animation: none !important;
  }
}
.chat-open {
  width: 86px;
  height: 86px;
  gap: 5px;
}

.launcher-icon {
  width: 30px;
  height: 30px;
  object-fit: contain;
}

.launcher-ai {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: -.3px;
}

.chat-open:hover {
  background: #303030;
  color: #fff;
}

.chat-modal {
  bottom: calc(126px + env(safe-area-inset-bottom));
  height: min(640px, calc(100dvh - 150px - env(safe-area-inset-bottom)));
}

.brand-symbol {
  width: 44px;
  height: 44px;
  border: 1px solid #777;
  object-fit: contain;
}

.brand-text {
  padding-left: 14px;
  border-left: 1px solid #444;
}

.message-icon {
  width: 22px;
  height: 22px;
  border: 1px solid #555;
  object-fit: contain;
}

.welcome-symbol {
  width: 48px;
  height: 48px;
  object-fit: contain;
}

@media (max-width: 600px) {
  .chat-open {
    width: 70px;
    height: 70px;
  }

  .launcher-icon {
    width: 25px;
    height: 25px;
  }

  .launcher-ai {
    font-size: 10px;
  }

  .chat-modal {
    bottom: calc(98px + env(safe-area-inset-bottom));
    height: min(640px, calc(100dvh - 112px - env(safe-area-inset-bottom)));
  }

  .brand-symbol {
    width: 36px;
    height: 36px;
  }
}
/* 챗봇 버튼 호버 효과 통일 */
.chat-new,
.chat-new.primary,
.chat-open {
  transition:
    background .2s ease,
    border-color .2s ease,
    color .2s ease;
}

.chat-new:hover:not(:disabled),
.chat-new.primary:hover:not(:disabled),
.chat-open:hover {
  background: #454545;
  border-color: #a9adb4;
  color: #f4f5f7;
  transform: none;
}
.launcher-icon {
  mix-blend-mode: lighten;
}
/* 버튼 기본 배경 및 전환 효과 통일 */
.chat-new,
.chat-new.primary,
.chat-open {
  background: #101010 !important;
  background-image: none !important;
  border: 1px solid #555 !important;
  color: #f4f5f7 !important;
  transition:
    background-color .2s ease,
    border-color .2s ease !important;
}

/* 지난 대화 버튼과 동일한 호버 효과 */
.chat-new:hover:not(:disabled),
.chat-new.primary:hover:not(:disabled),
.chat-open:hover {
  background-color: #454545 !important;
  background-image: none !important;
  border-color: #a9adb4 !important;
  color: #f4f5f7 !important;
  transform: none !important;
}
/* CHROME OBJECT */

.chat-modal {
  background: radial-gradient(
    ellipse at 50% 30%,
    #242529 0%,
    #141415 45%,
    #0B0B0C 100%
  ) !important;
}

.welcome {
  text-align: center;
  padding: 12px 8px 20px !important;
}

.chrome-stage {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 175px;
  perspective: 500px;
}

.chrome-object {
  position: relative;
  width: 124px;
  height: 124px;
  transform-style: preserve-3d;
  animation: chrome-rotate 12s linear infinite;
}

.chrome-ring {
  position: absolute;
  inset: 8px;
  border: 10px solid #B9BDC4;
  border-radius: 50%;
  transform: rotateY(var(--rotation));
  box-shadow:
    inset 2px 3px 3px #FFFFFF,
    inset -4px -4px 6px #303238,
    2px 3px 5px #000000,
    -2px -2px 3px #E6E8EC;
}

.chrome-core {
  position: absolute;
  inset: 47px;
  border-radius: 50%;
  background: radial-gradient(
    circle at 30% 25%,
    #FFFFFF,
    #C5CAD1 25%,
    #626871 50%,
    #15171A 75%,
    #A9ADB4
  );
  box-shadow: 0 0 24px #FFFFFF40;
}

@keyframes chrome-rotate {
  from {
    transform: rotateX(25deg)
      rotateY(0deg) rotateZ(0deg);
  }

  to {
    transform: rotateX(385deg)
      rotateY(360deg) rotateZ(360deg);
  }
}

.welcome h3 {
  font-size: 30px !important;
  font-weight: 600 !important;
  letter-spacing: -1.5px;
  margin: 12px 0 !important;
}

.welcome p {
  font-size: 13px;
  line-height: 1.8;
  color: #A9ADB4;
}

.welcome-prompts {
  margin-top: 24px;
  text-align: left;
}

.welcome-prompts button {
  background: linear-gradient(
    120deg,
    #242529,
    #19191B
  ) !important;
  border: 1px solid #42444A !important;
  border-radius: 12px !important;
}

.welcome-prompts button:hover {
  background: #3B3D42 !important;
  border-color: #858B94 !important;
}

.chrome-loader {
  display: inline-block;
  width: 22px;
  height: 22px;
  border: 3px solid #626871;
  border-top-color: #FFFFFF;
  border-bottom-color: #DFE3E8;
  border-radius: 50%;
  animation: chrome-loading 1s linear infinite;
}

@keyframes chrome-loading {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .chrome-object,
  .chrome-loader {
    animation: none;
  }
}
/* 챗봇 첫 화면 정렬 */
.chat-list:has(.welcome) {
  flex-direction: column;
  overflow-y: auto;
  min-height: 0;
}

.chat-list:has(.welcome) .chat-messages {
  flex-shrink: 0;
  margin-bottom: 0;
  padding: 0 2px;
}

.welcome {
  padding: 8px 8px 12px !important;
}

.chrome-stage {
  height: 155px;
  flex-shrink: 0;
}

.welcome h3 {
  margin: 6px 0 10px !important;
  font-size: 26px !important;
}

.welcome-prompts {
  margin-top: 16px;
}
/* 챗봇 버튼 회전형 실버 오브젝트 */
.launcher-stage {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  perspective: 240px;
  flex-shrink: 0;
}

.launcher-stage .chrome-object {
  width: 44px;
  height: 44px;
  animation-duration: 12s;
}

.launcher-stage .chrome-ring {
  inset: 3px;
  border-width: 4px;
}

.launcher-stage .chrome-core {
  inset: 16px;
}

.chat-open {
  gap: 4px;
}

@media (max-width: 768px) {
  .launcher-stage {
    transform: scale(0.8);
  }
}
</style>

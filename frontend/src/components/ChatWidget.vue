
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
    if (current !== previous) {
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
  <button type="button" class="chat-open" @click="openChat">AI 챗봇</button>

  <div
    v-if="isOpen"
    class="modal-overlay"
    @click.self="isOpen = false"
  >
    <section class="chat-modal" role="dialog" aria-modal="true" aria-labelledby="chat-title">
      <div class="modal-heading">
        <h2 id="chat-title">CoDI 챗봇</h2>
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
          <button type="button" class="chat-new" :disabled="sending || !messages.length" @click="newChat">새 대화</button>
          <button type="button" aria-label="닫기" @click="isOpen = false">×</button>
        </div>
      </div>

      <div v-if="showSessions" class="chat-sessions">
        <p v-if="!sessions.length" class="chat-empty">최근 7일 동안 나눈 대화가 없습니다.</p>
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
          <p v-if="!messages.length" class="chat-empty">무엇을 도와드릴까요?</p>
          <template v-for="(message, index) in messages" :key="index">
            <p class="message" :class="{ mine: message.role === 'USER' }">{{ message.content || '답변을 준비하고 있어요...' }}</p>

            <div v-if="message.products?.length" class="chat-products">
              <RouterLink
                v-for="product in message.products"
                :key="product.id"
                :to="{ name: 'product-detail', params: { id: product.id } }"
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

            <div v-if="message.faqs?.length" class="chat-faqs">
              <button
                v-for="question in message.faqs"
                :key="question"
                type="button"
                :disabled="sending"
                @click="askFaq(question)"
              >
                {{ question }}
              </button>
            </div>
          </template>
        </div>
      </div>

      <p v-if="errorMessage" class="chat-error" role="alert">{{ errorMessage }}</p>

      <form v-if="!showSessions" class="chat-form" @submit.prevent="sendMessage">
        <input
          v-model="input"
          v-focus
          type="text"
          maxlength="1000"
          placeholder="메시지를 입력하세요"
          aria-label="메시지"
        />
        <button type="submit" :disabled="!input.trim() || sending">전송</button>
      </form>
    </section>
  </div>
</template>

<style scoped>
.chat-open {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 100;
  padding: 16px 22px;
  border: 1px solid #fff;
  background: #181B20;
  color: #fff;
  font-size: 13px;
  cursor: pointer;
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

.chat-modal {
  width: 100%;
  max-width: 520px;
  padding: 28px;
  box-sizing: border-box;
  background: #fff;
  color: #15171A;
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

.chat-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.modal-heading .chat-new {
  padding: 8px 12px;
  border: 1px solid #A9ADB4;
  font-size: 12px;
}

.modal-heading .chat-new:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.chat-sessions {
  height: min(420px, 50vh);
  overflow-y: auto;
}

.chat-sessions .chat-empty {
  padding: 20px 0;
}

.chat-session {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  width: 100%;
  padding: 16px 4px;
  border: none;
  border-bottom: 1px solid #ddd;
  background: transparent;
  color: inherit;
  font-size: 14px;
  text-align: left;
  cursor: pointer;
}

.chat-session:hover {
  background: #F4F5F7;
}

.chat-session span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-session small {
  flex-shrink: 0;
  color: #666B72;
  font-size: 12px;
}

.chat-list {
  display: flex;
  flex-direction: column-reverse;
  height: min(420px, 50vh);
  overflow-y: auto;
}

.chat-messages {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: auto;
  padding: 20px 0;
}

.chat-empty {
  color: #666B72;
  font-size: 14px;
}

.message {
  align-self: flex-start;
  max-width: 80%;
  padding: 10px 14px;
  background: #F4F5F7;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.message.mine {
  align-self: flex-end;
  background: #181B20;
  color: #fff;
}

.chat-products {
  display: flex;
  gap: 12px;
  overflow-x: auto;
}

.product-link {
  flex: 0 0 130px;
  color: inherit;
  text-decoration: none;
}

.chat-faqs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chat-faqs button {
  padding: 8px 12px;
  border: 1px solid #999;
  background: transparent;
  color: inherit;
  font-size: 13px;
  cursor: pointer;
}

.chat-faqs button:hover:not(:disabled) {
  background: #F4F5F7;
}

.chat-faqs button:disabled {
  opacity: 0.5;
  cursor: default;
}

.chat-error {
  padding-bottom: 12px;
  color: #B32626;
  font-size: 13px;
}

.chat-form {
  display: flex;
  gap: 8px;
  padding-top: 16px;
  border-top: 1px solid #ddd;
}

.chat-form input {
  flex: 1;
  min-width: 0;
  height: 48px;
  padding: 0 14px;
  border: 1px solid #A9ADB4;
  border-radius: 0;
  font-size: 14px;
}

.chat-form button {
  padding: 0 22px;
  border: none;
  background: #181B20;
  color: #fff;
  font-size: 13px;
  cursor: pointer;
}

.chat-form button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
@media (max-width: 600px) {
  .chat-open {
    right: 14px;
    bottom: calc(14px + env(safe-area-inset-bottom));
    padding: 12px 16px;
    font-size: 12px;
  }

  .modal-overlay {
    padding: 10px;
    box-sizing: border-box;
    overscroll-behavior: contain;
  }

  .chat-modal {
    display: flex;
    flex-direction: column;
    width: 100%;
    max-width: 100%;
    height: min(680px, calc(100dvh - 20px));
    padding: 16px;
    overflow: hidden;
  }

  .modal-heading {
    flex-shrink: 0;
    gap: 8px;
    padding-bottom: 12px;
  }

  .modal-heading h2 {
    font-size: 15px;
    white-space: nowrap;
  }

  .chat-actions {
    gap: 6px;
  }

  .modal-heading .chat-new {
    padding: 8px;
    font-size: 11px;
    white-space: nowrap;
  }

  .modal-heading button[aria-label="닫기"] {
    min-width: 36px;
    min-height: 44px;
  }

  .chat-list,
  .chat-sessions {
    flex: 1;
    min-height: 0;
    height: auto;
    overscroll-behavior: contain;
  }

  .message {
    max-width: 88%;
    font-size: 13px;
    box-sizing: border-box;
  }

  .chat-products {
    min-width: 0;
    gap: 10px;
  }

  .product-link {
    flex: 0 0 110px;
  }

  .chat-session {
    gap: 8px;
    font-size: 13px;
  }

  .chat-session small {
    font-size: 10px;
  }

  .chat-form {
    flex-shrink: 0;
    padding-top: 12px;
  }

  .chat-form input {
    font-size: 16px;
    padding: 0 10px;
  }

  .chat-form button {
    flex-shrink: 0;
    padding: 0 16px;
  }

  .chat-error {
    flex-shrink: 0;
    overflow-wrap: anywhere;
  }
}
</style>

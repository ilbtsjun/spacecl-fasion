<script setup lang="ts">
import { ref } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { streamChat } from '@/api/chat'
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
}

const isOpen = ref(false)
const input = ref('')
const messages = ref<ChatMessage[]>([])

const sessionId = ref<string | null>(null)
const sending = ref(false)
const errorMessage = ref('')

const vFocus = { mounted: (el: HTMLElement) => el.focus() }

async function sendMessage() {
  const content = input.value.trim()
  if (!content || sending.value) return

  messages.value.push({ role: 'USER', content })
  input.value = ''
  errorMessage.value = ''
  sending.value = true

  try {
    if (!sessionId.value) {
      const { data } = await http.post<{ id: string }>('/chat/sessions')
      sessionId.value = data.id
    }

    messages.value.push({ role: 'ASSISTANT', content: '' })
    await streamChat(sessionId.value, content, (name, data) => {
      if (name === 'token') {
        messages.value.at(-1)!.content += data.text
      } else if (name === 'products') {
        messages.value.at(-1)!.products = data.items
      }
    })
  } catch (error) {
    const last = messages.value.at(-1)!
    if (last.role === 'ASSISTANT' && !last.content) messages.value.pop()

    errorMessage.value = isAxiosError(error) && error.response?.status === 429
      ? '요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.'
      : '답변을 받지 못했습니다. 다시 시도해 주세요.'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <button type="button" class="chat-open" @click="isOpen = true">AI 챗봇</button>

  <div
    v-if="isOpen"
    class="modal-overlay"
    @click.self="isOpen = false"
    @keydown.esc="isOpen = false"
  >
    <section class="chat-modal" role="dialog" aria-modal="true" aria-labelledby="chat-title">
      <div class="modal-heading">
        <h2 id="chat-title">CoDI 챗봇</h2>
        <button type="button" aria-label="닫기" @click="isOpen = false">×</button>
      </div>

      <div class="chat-list">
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
          </template>
        </div>
      </div>

      <p v-if="errorMessage" class="chat-error" role="alert">{{ errorMessage }}</p>

      <form class="chat-form" @submit.prevent="sendMessage">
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
</style>

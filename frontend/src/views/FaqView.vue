<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { http } from '@/api/http'

interface Faq {
  id: number
  category: string
  question: string
  answer: string
}

const categories = [
  { code: 'ORDER', label: '주문' },
  { code: 'DELIVERY', label: '배송' },
  { code: 'RETURN', label: '교환 및 반품' },
  { code: 'SIZE', label: '사이즈' },
  { code: 'ACCOUNT', label: '계정' },
  { code: 'ETC', label: '기타' },
]

const faqs = ref<Faq[]>([])
const isLoading = ref(true)
const errorMessage = ref('')

const groups = computed(() =>
  categories
    .map((category) => ({
      ...category,
      items: faqs.value.filter((faq) => faq.category === category.code),
    }))
    .filter((group) => group.items.length),
)

async function fetchFaqs() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<Faq[]>('/faqs')
    faqs.value = data
  } catch {
    errorMessage.value = '자주 묻는 질문을 불러오지 못했습니다.'
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  window.scrollTo(0, 0)
  fetchFaqs()
})
</script>

<template>
  <section class="faq-page">
    <div class="faq-container">
      <div class="faq-heading">
        <h1>FAQ.</h1>
        <p>자주 묻는 질문</p>
      </div>

      <p v-if="isLoading" class="faq-status" role="status">불러오는 중입니다.</p>

      <div v-else-if="errorMessage" class="faq-status" role="alert">
        <p>{{ errorMessage }}</p>
        <button type="button" @click="fetchFaqs">다시 시도</button>
      </div>

      <p v-else-if="!groups.length" class="faq-status">등록된 질문이 없습니다.</p>

      <template v-else>
        <section v-for="group in groups" :key="group.code" class="faq-group">
          <h2>{{ group.label }}</h2>

          <div class="faq-list">
            <details v-for="faq in group.items" :key="faq.id">
              <summary>{{ faq.question }}</summary>
              <p>{{ faq.answer }}</p>
            </details>
          </div>
        </section>
      </template>
    </div>
  </section>
</template>

<style scoped>
.faq-page {
  padding: 90px 24px 110px;
}

.faq-container {
  max-width: 960px;
  margin: 0 auto;
}

.faq-heading {
  padding-bottom: 28px;
  border-bottom: 1px solid #111;
}

.faq-heading h1 {
  margin-bottom: 8px;
  font-size: 42px;
  font-weight: 800;
  letter-spacing: -2px;
}

.faq-heading p {
  color: #666;
}

.faq-status {
  padding: 60px 0;
  color: #666;
  text-align: center;
}

.faq-status button {
  margin-top: 16px;
  padding: 10px 20px;
  border: 1px solid #111;
  background: #fff;
  color: #111;
}

.faq-group {
  display: grid;
  grid-template-columns: 180px 1fr;
  border-bottom: 1px solid #ccc;
}

.faq-group h2 {
  padding: 24px 0;
  font-size: 18px;
  font-weight: 800;
}

.faq-list details + details {
  border-top: 1px solid #e5e5e5;
}

.faq-list summary {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 0;
  font-size: 16px;
  font-weight: 600;
  list-style: none;
  cursor: pointer;
}

.faq-list summary::after {
  content: '+';
  font-size: 20px;
  font-weight: 400;
  line-height: 1.2;
}

.faq-list details[open] summary::after {
  content: '−';
}

.faq-list summary:hover {
  color: #666;
}

.faq-list details p {
  padding: 0 44px 28px 0;
  font-size: 15px;
  line-height: 1.8;
  color: #444;
  white-space: pre-line;
  word-break: keep-all;
  overflow-wrap: anywhere;
}
</style>

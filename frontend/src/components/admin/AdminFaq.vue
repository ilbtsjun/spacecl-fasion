
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

type Category =
  | 'ORDER'
  | 'DELIVERY'
  | 'RETURN'
  | 'SIZE'
  | 'ACCOUNT'
  | 'ETC'

interface FaqForm {
  category: Category
  question: string
  answer: string
  keywords: string[]
  isActive: boolean
}

interface Faq extends FaqForm {
  id: number
}

interface FaqPage {
  items: Faq[]
  total: number
  page: number
  pageSize: number
}

const categories: {
  code: Category
  label: string
}[] = [
  { code: 'ORDER', label: '주문' },
  { code: 'DELIVERY', label: '배송' },
  { code: 'RETURN', label: '교환 및 반품' },
  { code: 'SIZE', label: '사이즈' },
  { code: 'ACCOUNT', label: '계정' },
  { code: 'ETC', label: '기타' },
]

const faqs = ref<Faq[]>([])

const loading = ref(false)
const busy = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const keyword = ref('')
const appliedKeyword = ref('')
const keywordInput = ref('')

const page = ref(1)
const pageSize = 10
const total = ref(0)
const totalFaqs = ref<number | null>(null)

const mode = ref<'list' | 'create' | 'edit'>('list')
const selectedId = ref<number | null>(null)

function emptyForm(): FaqForm {
  return {
    category: 'ORDER',
    question: '',
    answer: '',
    keywords: [],
    isActive: true,
  }
}

const form = ref<FaqForm>(emptyForm())

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

function categoryLabel(code: Category) {
  return categories.find(
    item => item.code === code
  )?.label || code
}

function showError(error: unknown) {
  const message = isAxiosError(error)
    ? error.response?.data?.message
    : undefined

  errorMessage.value =
    typeof message === 'string'
      ? message
      : '작업을 완료하지 못했습니다. 다시 시도해 주세요.'
}

async function fetchFaqs() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<FaqPage>(
      '/admin/faqs',
      {
        params: {
          page: page.value,
          pageSize,
          keyword: appliedKeyword.value || undefined,
        },
      },
    )

    faqs.value = data.items
    total.value = data.total

    if (!appliedKeyword.value) {
      totalFaqs.value = data.total
    }

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchFaqs()
    }
  } catch (error) {
    faqs.value = []
    total.value = 0
    showError(error)
  } finally {
    loading.value = false
  }
}

async function refresh() {
  await fetchFaqs()

  if (appliedKeyword.value) {
    try {
      const { data } = await http.get<FaqPage>(
        '/admin/faqs',
        {
          params: {
            page: 1,
            pageSize: 1,
          },
        },
      )

      totalFaqs.value = data.total
    } catch (error) {
      showError(error)
    }
  }
}

function searchFaqs() {
  if (loading.value || busy.value) return

  appliedKeyword.value = keyword.value.trim()
  page.value = 1
  successMessage.value = ''

  fetchFaqs()
}

function resetSearch() {
  keyword.value = ''
  searchFaqs()
}

function changePage(next: number) {
  if (
    loading.value ||
    busy.value ||
    next < 1 ||
    next > totalPages.value
  ) return

  page.value = next
  fetchFaqs()
}

function openCreate() {
  selectedId.value = null
  form.value = emptyForm()
  keywordInput.value = ''

  errorMessage.value = ''
  successMessage.value = ''

  mode.value = 'create'

  window.scrollTo({ top: 0 })
}

function openEdit(faq: Faq) {
  selectedId.value = faq.id

  form.value = {
    category: faq.category,
    question: faq.question,
    answer: faq.answer,
    keywords: [...faq.keywords],
    isActive: faq.isActive,
  }

  keywordInput.value = ''
  errorMessage.value = ''
  successMessage.value = ''

  mode.value = 'edit'

  window.scrollTo({ top: 0 })
}

function backToList() {
  if (busy.value) return

  mode.value = 'list'
  selectedId.value = null
  keywordInput.value = ''
  errorMessage.value = ''

  window.scrollTo({ top: 0 })

  refresh()
}

function addKeyword(): boolean {
  errorMessage.value = ''

  const value = keywordInput.value.trim()

  if (!value) return true

  if (value.length > 20) {
    errorMessage.value =
      '키워드는 20자 이하로 입력해 주세요.'
    return false
  }

  if (form.value.keywords.includes(value)) {
    errorMessage.value =
      '이미 등록된 키워드입니다.'
    return false
  }

  if (form.value.keywords.length >= 10) {
    errorMessage.value =
      '키워드는 최대 10개까지 등록할 수 있습니다.'
    return false
  }

  form.value.keywords.push(value)
  keywordInput.value = ''

  return true
}

function removeKeyword(index: number) {
  if (busy.value) return

  form.value.keywords.splice(index, 1)
}

async function saveFaq() {
  if (busy.value) return

  errorMessage.value = ''
  successMessage.value = ''

  const question = form.value.question.trim()
  const answer = form.value.answer.trim()

  if (!question || question.length > 200) {
    errorMessage.value =
      '질문은 1~200자로 입력해 주세요.'
    return
  }

  if (!answer || answer.length > 2000) {
    errorMessage.value =
      '답변은 1~2000자로 입력해 주세요.'
    return
  }

  if (keywordInput.value.trim() && !addKeyword()) {
    return
  }

  const payload: FaqForm = {
    category: form.value.category,
    question,
    answer,
    keywords: [...form.value.keywords],
    isActive: form.value.isActive,
  }

  busy.value = true

  try {
    if (mode.value === 'create') {
      await http.post('/admin/faqs', payload)

      successMessage.value =
        'FAQ가 정상적으로 등록되었습니다.'

    } else if (selectedId.value !== null) {
      await http.put(
        `/admin/faqs/${selectedId.value}`,
        payload,
      )

      successMessage.value =
        'FAQ가 정상적으로 수정되었습니다.'
    }

    mode.value = 'list'
    selectedId.value = null

    keyword.value = ''
    appliedKeyword.value = ''
    page.value = 1

    await refresh()

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function deleteFaq() {
  if (
    busy.value ||
    selectedId.value === null
  ) return

  const confirmed = window.confirm(
    '이 FAQ를 삭제하시겠습니까?'
  )

  if (!confirmed) return

  busy.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await http.delete(
      `/admin/faqs/${selectedId.value}`,
    )

    successMessage.value =
      'FAQ가 삭제되었습니다.'

    mode.value = 'list'
    selectedId.value = null

    await refresh()

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

onMounted(refresh)
</script>

<template>
  <section class="faq-module">

    <header class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 06 / KNOWLEDGE MANAGEMENT
        </span>

        <h1>FAQ.</h1>

        <p>자주 묻는 질문 및 답변 관리</p>
      </div>

      <div
        v-if="mode === 'list'"
        class="header-actions"
      >
        <button
          :disabled="loading || busy"
          @click="refresh"
        >
          ↻ REFRESH
        </button>

        <button
          class="primary-button"
          :disabled="loading || busy"
          @click="openCreate"
        >
          + NEW FAQ
        </button>
      </div>

      <button
        v-else
        :disabled="busy"
        @click="backToList"
      >
        ← FAQ INDEX
      </button>
    </header>

    <div
      v-if="errorMessage"
      class="error-message"
      role="alert"
    >
      {{ errorMessage }}
    </div>

    <div
      v-if="successMessage"
      class="success-message"
      role="status"
    >
      {{ successMessage }}
    </div>

    <!-- FAQ 목록 -->
    <template v-if="mode === 'list'">

      <div class="metric-card">

        <div class="metric-info">
          <span>TOTAL FAQ</span>

          <strong>
            {{
              totalFaqs === null
                ? '—'
                : String(totalFaqs).padStart(3, '0')
            }}
          </strong>

          <small>전체 등록 FAQ</small>
        </div>

        <div class="metric-symbol">
          <svg
            viewBox="0 0 100 100"
            fill="none"
            aria-hidden="true"
          >
            <rect
              x="10"
              y="10"
              width="80"
              height="80"
              stroke="currentColor"
            />

            <circle
              cx="50"
              cy="50"
              r="30"
              stroke="currentColor"
            />

            <path
              d="M50 10V90M10 50H90"
              stroke="currentColor"
            />

            <rect
              x="36"
              y="36"
              width="28"
              height="28"
              stroke="currentColor"
              transform="rotate(45 50 50)"
            />
          </svg>
        </div>

      </div>

      <form
        class="search-panel"
        @submit.prevent="searchFaqs"
      >
        <input
          v-model="keyword"
          maxlength="50"
          placeholder="FAQ 검색"
          aria-label="FAQ 검색"
          :disabled="loading || busy"
        />

        <button
          type="submit"
          class="primary-button"
          :disabled="loading || busy"
        >
          SEARCH
        </button>

        <button
          type="button"
          :disabled="loading || busy"
          @click="resetSearch"
        >
          RESET
        </button>
      </form>

      <div class="index-header">
        <span>KNOWLEDGE INDEX</span>
        <span>{{ total }} RESULTS</span>
      </div>

      <div
        v-if="loading"
        class="empty-state"
      >
        RETRIEVING FAQ DATA...
      </div>

      <div
        v-else-if="!faqs.length"
        class="empty-state"
      >
        NO FAQ FOUND.

        <p>등록된 FAQ 또는 검색 결과가 없습니다.</p>
      </div>

      <div v-else class="faq-list">

        <article
          v-for="faq in faqs"
          :key="faq.id"
          class="faq-row"
        >
          <div class="faq-number">
            {{ String(faq.id).padStart(3, '0') }}
          </div>

          <div class="faq-info">

            <span class="eyebrow">
              {{ faq.category }}
              /
              {{ categoryLabel(faq.category) }}
            </span>

            <strong>{{ faq.question }}</strong>

            <p class="answer-preview">
              {{ faq.answer }}
            </p>

            <div
              v-if="faq.keywords.length"
              class="keyword-list"
            >
              <span
                v-for="(word, index) in faq.keywords"
                :key="index"
                class="keyword-tag"
              >
                # {{ word }}
              </span>
            </div>

          </div>

          <span
            class="status-label"
            :class="{ active: faq.isActive }"
          >
            {{ faq.isActive ? 'ACTIVE' : 'INACTIVE' }}
          </span>

          <button
            :disabled="busy"
            @click="openEdit(faq)"
          >
            EDIT ↗
          </button>

        </article>

      </div>

      <div class="pagination">

        <button
          :disabled="page <= 1 || loading || busy"
          @click="changePage(page - 1)"
        >
          ← PREV
        </button>

        <span>
          {{ String(page).padStart(2, '0') }}
          /
          {{ String(totalPages).padStart(2, '0') }}
        </span>

        <button
          :disabled="page >= totalPages || loading || busy"
          @click="changePage(page + 1)"
        >
          NEXT →
        </button>

      </div>

    </template>

    <!-- FAQ 등록 및 수정 -->
    <template v-else>

      <div class="editor-header">
        <span class="eyebrow">
          {{
            mode === 'create'
              ? 'NEW KNOWLEDGE ENTRY'
              : `FAQ ID / ${selectedId}`
          }}
        </span>

        <h2>
          {{ mode === 'create' ? 'CREATE FAQ.' : 'EDIT FAQ.' }}
        </h2>

        <p>
          질문과 답변 및 검색 키워드를 관리합니다.
        </p>
      </div>

      <form @submit.prevent="saveFaq">

        <fieldset :disabled="busy">

          <section class="panel">

            <div class="panel-heading">
              <span>01 / CLASSIFICATION</span>
              <h2>CATEGORY.</h2>
            </div>

            <div class="category-grid">

              <button
                v-for="category in categories"
                :key="category.code"
                type="button"
                class="category-button"
                :class="{
                  selected: form.category === category.code
                }"
                :aria-pressed="form.category === category.code"
                @click="form.category = category.code"
              >
                <strong>{{ category.code }}</strong>

                <small>{{ category.label }}</small>
              </button>

            </div>

          </section>

          <section class="panel">

            <div class="panel-heading">
              <span>02 / KNOWLEDGE CONTENT</span>
              <h2>QUESTION & ANSWER.</h2>
            </div>

            <label class="field">

              <span>QUESTION / 질문 *</span>

              <input
                v-model="form.question"
                maxlength="200"
                placeholder="질문을 입력해 주세요."
                required
              />

              <small class="character-count">
                {{ form.question.length }} / 200
              </small>

            </label>

            <label class="field">

              <span>ANSWER / 답변 *</span>

              <textarea
                v-model="form.answer"
                maxlength="2000"
                rows="8"
                placeholder="답변을 입력해 주세요."
                required
              ></textarea>

              <small class="character-count">
                {{ form.answer.length }} / 2000
              </small>

            </label>

          </section>

          <section class="panel">

            <div class="panel-heading">
              <span>03 / SEARCH PARAMETERS</span>
              <h2>KEYWORDS.</h2>

              <p>
                관련 키워드를 최대 10개까지 등록할 수 있습니다.
              </p>
            </div>

            <div class="keyword-input">

              <input
                v-model="keywordInput"
                maxlength="20"
                placeholder="키워드 입력"
                aria-label="FAQ 키워드"
                @keydown.enter.prevent="addKeyword"
              />

              <button
                type="button"
                @click="addKeyword"
              >
                + ADD
              </button>

            </div>

            <div class="keyword-editor-list">

              <button
                v-for="(word, index) in form.keywords"
                :key="index"
                type="button"
                class="keyword-chip"
                :aria-label="`${word} 삭제`"
                @click="removeKeyword(index)"
              >
                # {{ word }} ×
              </button>

            </div>

            <small class="character-count">
              {{ form.keywords.length }} / 10 KEYWORDS
            </small>

          </section>

          <section class="panel">

            <div class="panel-heading">
              <span>04 / PUBLICATION STATUS</span>
              <h2>STATUS.</h2>
            </div>

            <div class="status-options">

              <button
                type="button"
                :class="{ selected: form.isActive }"
                :aria-pressed="form.isActive"
                @click="form.isActive = true"
              >
                <strong>ACTIVE</strong>
                <small>활성화</small>
              </button>

              <button
                type="button"
                :class="{ selected: !form.isActive }"
                :aria-pressed="!form.isActive"
                @click="form.isActive = false"
              >
                <strong>INACTIVE</strong>
                <small>비활성화</small>
              </button>

            </div>

          </section>

          <div class="editor-actions">

            <button
              type="button"
              @click="backToList"
            >
              CANCEL
            </button>

            <button
              type="submit"
              class="primary-button"
            >
              {{
                busy
                  ? 'SAVING...'
                  : mode === 'create'
                    ? 'CREATE FAQ'
                    : 'SAVE CHANGES'
              }}
            </button>

          </div>

        </fieldset>

      </form>

      <!-- FAQ 삭제 -->
      <section
        v-if="mode === 'edit'"
        class="delete-panel"
      >
        <div>
          <span class="eyebrow">
            RECORD MANAGEMENT
          </span>

          <h2>DELETE FAQ.</h2>

          <p>선택한 FAQ의 삭제를 요청합니다.</p>
        </div>

        <button
          class="delete-button"
          :disabled="busy"
          @click="deleteFaq"
        >
          DELETE FAQ
        </button>

      </section>

    </template>

  </section>
</template>

<style scoped>
.faq-module {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;
  --muted: #626871;

  min-width: 0;
  color: var(--ink);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
  margin-bottom: 32px;
}

.eyebrow {
  font-size: 10px;
  letter-spacing: 1px;
  color: var(--muted);
}

h1 {
  margin: 12px 0 8px;
  font-size: clamp(32px, 4vw, 48px);
  font-weight: 400;
  letter-spacing: -2px;
  line-height: 1.1;
}

h2 {
  margin: 10px 0;
  font-size: 26px;
  font-weight: 400;
  letter-spacing: -.8px;
}

p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}

button,
input,
textarea {
  box-sizing: border-box;
  border: 1px solid var(--line);
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  font-family: inherit;
}

button {
  padding: 12px 16px;
  font-size: 10px;
  letter-spacing: .5px;
  cursor: pointer;
  transition: background .2s;
}

button:hover {
  background: var(--panel);
}

button:disabled {
  opacity: .45;
  cursor: not-allowed;
}

input,
textarea {
  width: 100%;
  min-width: 0;
  padding: 14px;
  font-size: 13px;
  outline: none;
}

input:focus,
textarea:focus {
  border-color: var(--ink);
}

textarea {
  resize: vertical;
  line-height: 1.8;
}

fieldset {
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.primary-button,
button.selected {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.primary-button:hover,
button.selected:hover {
  background: #353940;
}

.header-actions {
  display: flex;
  gap: 5px;
}

.metric-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 140px;
  padding: 28px;
  border: 1px solid var(--line);
  background: var(--panel);
}

.metric-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.metric-info span {
  font-size: 10px;
  letter-spacing: 1px;
}

.metric-info strong {
  font-size: 48px;
  font-weight: 400;
  letter-spacing: -2px;
}

.metric-info small {
  color: var(--muted);
  font-size: 11px;
}

.metric-symbol {
  width: 100px;
  height: 100px;
  color: var(--muted);
}

.metric-symbol svg {
  width: 100%;
  height: 100%;
}

.search-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  gap: 5px;
  margin: 28px 0 18px;
}

.index-header {
  display: flex;
  justify-content: space-between;
  padding: 14px 16px;
  background: var(--panel);
  border: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .8px;
}

.faq-row {
  display: grid;
  grid-template-columns:
    48px minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 16px;
  padding: 24px 10px;
  border-bottom: 1px solid var(--line);
}

.faq-number {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  background: var(--panel);
  font-size: 12px;
  letter-spacing: 1px;
}

.faq-info {
  display: flex;
  flex-direction: column;
  gap: 9px;
  min-width: 0;
}

.faq-info strong {
  font-size: 14px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.answer-preview {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.keyword-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.keyword-tag {
  padding: 5px 7px;
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 10px;
  overflow-wrap: anywhere;
}

.status-label {
  padding: 7px 10px;
  background: var(--panel);
  border: 1px solid var(--line);
  font-size: 10px;
}

.status-label.active {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.empty-state {
  padding: 50px 20px;
  border: 1px solid var(--line);
  text-align: center;
  font-size: 12px;
  letter-spacing: .6px;
}

.empty-state p {
  margin-top: 12px;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 24px;
  margin: 30px 0;
  font-size: 11px;
}

.editor-header {
  padding: 30px;
  margin-bottom: 18px;
  background: var(--dark);
  color: var(--base);
}

.editor-header h2 {
  font-size: 36px;
}

.editor-header .eyebrow,
.editor-header p {
  color: var(--line);
}

.panel {
  padding: 26px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--base);
}

.panel-heading {
  padding-bottom: 18px;
  margin-bottom: 22px;
  border-bottom: 1px solid var(--line);
}

.panel-heading > span {
  color: var(--muted);
  font-size: 10px;
  letter-spacing: 1px;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
}

.category-button,
.status-options button {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: 10px;
  min-height: 80px;
  padding: 16px;
}

.category-button strong,
.status-options strong {
  font-size: 12px;
  font-weight: 500;
}

.category-button small,
.status-options small {
  font-size: 11px;
  opacity: .8;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 22px;
}

.field:last-child {
  margin-bottom: 0;
}

.field > span {
  font-size: 10px;
  letter-spacing: .6px;
}

.character-count {
  display: block;
  text-align: right;
  font-size: 10px;
  color: var(--muted);
}

.keyword-input {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 5px;
}

.keyword-editor-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 18px 0;
}

.keyword-chip {
  padding: 10px 12px;
  background: var(--panel);
  font-size: 11px;
}

.status-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
}

.editor-actions {
  display: flex;
  justify-content: flex-end;
  gap: 5px;
  margin-bottom: 24px;
}

.editor-actions button {
  min-width: 120px;
}

.delete-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding: 26px;
  margin-top: 30px;
  border: 1px solid var(--line);
}

.delete-button {
  border-color: #A32C2C;
  color: #A32C2C;
}

.delete-button:hover {
  background: #F0E0E0;
}

.error-message,
.success-message {
  padding: 16px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  font-size: 12px;
}

.error-message {
  color: #A32C2C;
  border-color: #A32C2C;
}

.success-message {
  background: var(--panel);
  color: var(--ink);
}

@media (max-width: 900px) {
  .faq-row {
    grid-template-columns:
      40px minmax(0, 1fr) auto;
    gap: 12px;
  }

  .faq-number {
    width: 40px;
    height: 40px;
  }
}

@media (max-width: 600px) {
  .section-header,
  .delete-panel {
    flex-wrap: wrap;
  }

  .metric-card {
    padding: 20px;
  }

  .metric-symbol {
    width: 80px;
    height: 80px;
  }

  .search-panel {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .search-panel input {
    grid-column: 1 / -1;
  }

  .category-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .panel {
    padding: 16px;
  }

  .editor-actions button {
    min-width: 0;
    flex: 1;
  }
}
</style>

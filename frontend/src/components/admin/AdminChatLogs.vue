
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

interface ChatSession {
  sessionId: string
  userId: number | null
  lastMessageAt: string
  messageCount: number
  failedCount: number
  question: string | null
  answer: string | null
}

interface ChatMessage {
  id: number
  role: string
  content: string
  isFailed: boolean
  modelName: string | null
  latencyMs: number | null
  createdAt: string
}

interface ChatDetail {
  sessionId: string
  userId: number | null
  startedAt: string
  messages: ChatMessage[]
}

interface ChatPage {
  items: ChatSession[]
  total: number
  page: number
  pageSize: number
}

interface Filters {
  userId: number | undefined
  dateFrom: string
  dateTo: string
  failedOnly: boolean
}

const sessions = ref<ChatSession[]>([])
const selected = ref<ChatDetail | null>(null)

const loading = ref(false)
const detailLoading = ref(false)
const errorMessage = ref('')

const userId = ref('')
const dateFrom = ref('')
const dateTo = ref('')
const failedOnly = ref(false)

const appliedFilters = ref<Filters>({
  userId: undefined,
  dateFrom: '',
  dateTo: '',
  failedOnly: false,
})

const page = ref(1)
const pageSize = 10
const total = ref(0)

const totalSessions = ref<number | null>(null)
const failedSessions = ref<number | null>(null)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

const failedMessages = computed(() =>
  selected.value?.messages.filter(
    message => message.isFailed
  ).length ?? 0
)

function formatDate(value: string) {
  return new Date(value).toLocaleString('ko-KR', {
    timeZone: 'Asia/Seoul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatUser(id: number | null) {
  return id === null
    ? 'GUEST'
    : `UID / ${String(id).padStart(4, '0')}`
}

function formatCount(value: number | null) {
  return value === null
    ? '—'
    : String(value).padStart(3, '0')
}

function showError(error: unknown) {
  errorMessage.value = isAxiosError(error)
    ? error.response?.data?.message ||
      '챗봇 로그를 불러오지 못했습니다.'
    : '작업 중 오류가 발생했습니다.'
}

async function fetchSessions() {
  loading.value = true
  errorMessage.value = ''

  try {
    const filters = appliedFilters.value

    const { data } = await http.get<ChatPage>(
      '/admin/chat-logs',
      {
        params: {
          page: page.value,
          pageSize,
          userId: filters.userId,
          dateFrom: filters.dateFrom || undefined,
          dateTo: filters.dateTo || undefined,
          failedOnly: filters.failedOnly,
        },
      },
    )

    sessions.value = data.items
    total.value = data.total

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchSessions()
    }
  } catch (error) {
    sessions.value = []
    total.value = 0
    showError(error)
  } finally {
    loading.value = false
  }
}

async function fetchTotals() {
  try {
    const [all, failed] = await Promise.all([
      http.get<ChatPage>('/admin/chat-logs', {
        params: {
          page: 1,
          pageSize: 1,
        },
      }),

      http.get<ChatPage>('/admin/chat-logs', {
        params: {
          page: 1,
          pageSize: 1,
          failedOnly: true,
        },
      }),
    ])

    totalSessions.value = all.data.total
    failedSessions.value = failed.data.total
  } catch (error) {
    showError(error)
  }
}

async function refresh() {
  errorMessage.value = ''

  await Promise.all([
    fetchSessions(),
    fetchTotals(),
  ])
}

function searchSessions() {
  if (loading.value) return

  errorMessage.value = ''

  const rawId = String(userId.value ?? '').trim()
  const id = rawId ? Number(rawId) : undefined

  if (
    id !== undefined &&
    (!Number.isSafeInteger(id) || id < 1)
  ) {
    errorMessage.value =
      '회원 번호는 양의 정수로 입력해 주세요.'
    return
  }

  if (
    dateFrom.value &&
    dateTo.value &&
    dateFrom.value > dateTo.value
  ) {
    errorMessage.value =
      '시작일은 종료일보다 늦을 수 없습니다.'
    return
  }

  appliedFilters.value = {
    userId: id,
    dateFrom: dateFrom.value,
    dateTo: dateTo.value,
    failedOnly: failedOnly.value,
  }

  page.value = 1
  fetchSessions()
}

function resetFilters() {
  userId.value = ''
  dateFrom.value = ''
  dateTo.value = ''
  failedOnly.value = false

  searchSessions()
}

function filterFailed(value: boolean) {
  if (loading.value) return

  failedOnly.value = value
  searchSessions()
}

function changePage(next: number) {
  if (
    loading.value ||
    next < 1 ||
    next > totalPages.value
  ) return

  page.value = next
  fetchSessions()
}

async function openDetail(sessionId: string) {
  if (detailLoading.value) return

  detailLoading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<ChatDetail>(
      `/admin/chat-logs/${encodeURIComponent(sessionId)}`,
    )

    selected.value = data

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    detailLoading.value = false
  }
}

function backToList() {
  selected.value = null
  errorMessage.value = ''

  window.scrollTo({ top: 0 })
}

onMounted(refresh)
</script>

<template>
  <section class="chat-module">

    <header class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 05 / AI MONITORING
        </span>

        <h1>CHAT LOGS.</h1>

        <p>AI 챗봇 세션 및 응답 기록 모니터링</p>
      </div>

      <button
        v-if="!selected"
        :disabled="loading || detailLoading"
        @click="refresh"
      >
        ↻ REFRESH
      </button>

      <button
        v-else
        @click="backToList"
      >
        ← SESSION INDEX
      </button>
    </header>

    <div
      v-if="errorMessage"
      class="error-message"
      role="alert"
    >
      {{ errorMessage }}
    </div>

    <!-- 세션 목록 -->
    <template v-if="!selected">

      <div class="metric-grid">

        <button
          class="metric-card"
          :class="{
            active: !appliedFilters.failedOnly
          }"
          :disabled="loading"
          @click="filterFailed(false)"
        >
          <span>TOTAL SESSIONS</span>

          <strong>
            {{ formatCount(totalSessions) }}
          </strong>

          <small>전체 대화 세션</small>
        </button>

        <button
          class="metric-card"
          :class="{
            active: appliedFilters.failedOnly
          }"
          :disabled="loading"
          @click="filterFailed(true)"
        >
          <span>FAILED SESSIONS</span>

          <strong>
            {{ formatCount(failedSessions) }}
          </strong>

          <small>응답 실패가 포함된 세션</small>
        </button>

      </div>

      <!-- 검색 필터 -->
      <form
        class="filter-panel"
        @submit.prevent="searchSessions"
      >
        <div class="filter-fields">

          <label>
            USER ID / 회원 번호

            <input
              v-model="userId"
              type="number"
              min="1"
              step="1"
              placeholder="전체 회원"
              :disabled="loading"
            />
          </label>

          <label>
            DATE FROM / 시작일

            <input
              v-model="dateFrom"
              type="date"
              :disabled="loading"
            />
          </label>

          <label>
            DATE TO / 종료일

            <input
              v-model="dateTo"
              type="date"
              :disabled="loading"
            />
          </label>

        </div>

        <div class="filter-actions">

          <label class="checkbox-label">
            <input
              v-model="failedOnly"
              type="checkbox"
              :disabled="loading"
            />

            FAILED ONLY / 실패 세션만
          </label>

          <div class="action-buttons">

            <button
              type="submit"
              class="primary-button"
              :disabled="loading"
            >
              SEARCH
            </button>

            <button
              type="button"
              :disabled="loading"
              @click="resetFilters"
            >
              RESET
            </button>

          </div>

        </div>
      </form>

      <div class="index-header">
        <span>SESSION INDEX</span>
        <span>{{ total }} RESULTS</span>
      </div>

      <div
        v-if="loading"
        class="empty-state"
      >
        RETRIEVING SESSION DATA...
      </div>

      <div
        v-else-if="!sessions.length"
        class="empty-state"
      >
        NO CHAT LOGS FOUND.

        <p>저장된 대화 기록 또는 검색 결과가 없습니다.</p>
      </div>

      <div v-else class="session-list">

        <article
          v-for="session in sessions"
          :key="session.sessionId"
          class="session-row"
        >
          <div class="session-symbol">
            <svg
              viewBox="0 0 48 48"
              fill="none"
              aria-hidden="true"
            >
              <rect
                x="5"
                y="5"
                width="38"
                height="38"
                stroke="currentColor"
              />

              <circle
                cx="24"
                cy="24"
                r="12"
                stroke="currentColor"
              />

              <path
                d="M24 12V36M12 24H36"
                stroke="currentColor"
              />
            </svg>
          </div>

          <div class="session-info">

            <span class="eyebrow">
              {{ formatUser(session.userId) }}
            </span>

            <strong>
              {{ session.question || '질문 기록 없음' }}
            </strong>

            <p class="answer-preview">
              {{ session.answer || '응답 기록 없음' }}
            </p>

            <small>
              {{ formatDate(session.lastMessageAt) }}
            </small>

          </div>

          <div class="session-stats">

            <span
              class="status-label"
              :class="{
                failed: session.failedCount > 0
              }"
            >
              {{
                session.failedCount > 0
                  ? 'FAILED'
                  : 'NORMAL'
              }}
            </span>

            <small>
              {{ session.messageCount }} MESSAGES
            </small>

            <small v-if="session.failedCount > 0">
              {{ session.failedCount }} FAILED
            </small>

          </div>

          <button
            :disabled="detailLoading"
            @click="openDetail(session.sessionId)"
          >
            VIEW ↗
          </button>

        </article>

      </div>

      <div class="pagination">

        <button
          :disabled="page <= 1 || loading"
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
          :disabled="page >= totalPages || loading"
          @click="changePage(page + 1)"
        >
          NEXT →
        </button>

      </div>

    </template>

    <!-- 세션 상세 -->
    <template v-else>

      <div class="detail-header">

        <span class="eyebrow">
          SESSION IDENTIFICATION
        </span>

        <h2>{{ formatUser(selected.userId) }}</h2>

        <p class="session-id">
          SESSION ID / {{ selected.sessionId }}
        </p>

        <p>
          STARTED AT /
          {{ formatDate(selected.startedAt) }}
        </p>

      </div>

      <div class="detail-metrics">

        <div>
          <span>TOTAL MESSAGES</span>

          <strong>
            {{ formatCount(selected.messages.length) }}
          </strong>
        </div>

        <div>
          <span>FAILED MESSAGES</span>

          <strong>
            {{ formatCount(failedMessages) }}
          </strong>
        </div>

      </div>

      <section class="conversation-panel">

        <div class="panel-heading">
          <span>01 / CONVERSATION HISTORY</span>

          <h2>SESSION LOG.</h2>

          <p>사용자 질문 및 AI 응답 상세 기록</p>
        </div>

        <div
          v-if="!selected.messages.length"
          class="empty-state"
        >
          NO MESSAGES.
        </div>

        <article
          v-for="message in selected.messages"
          :key="message.id"
          class="message-row"
          :class="{
            'user-message':
              message.role.toLowerCase() === 'user'
          }"
        >
          <div
            class="message-card"
            :class="{
              'assistant-message':
                message.role.toLowerCase() === 'assistant',
              'failed-message': message.isFailed
            }"
          >

            <div class="message-header">

              <span>
                {{ message.role.toUpperCase() }}
              </span>

              <span v-if="message.isFailed">
                [ FAILED ]
              </span>

            </div>

            <div class="message-content">
              {{ message.content }}
            </div>

            <div class="message-meta">

              <span>
                {{ formatDate(message.createdAt) }}
              </span>

              <span v-if="message.modelName">
                MODEL / {{ message.modelName }}
              </span>

              <span v-if="message.latencyMs !== null">
                LATENCY /
                {{ message.latencyMs.toLocaleString() }} ms
              </span>

            </div>

          </div>
        </article>

      </section>

      <button @click="backToList">
        ← BACK TO SESSION INDEX
      </button>

    </template>

  </section>
</template>

<style scoped>
.chat-module {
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
  overflow-wrap: anywhere;
}

p {
  margin: 0;
  font-size: 12px;
  line-height: 1.7;
  color: var(--muted);
}

button,
input {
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

.primary-button {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.primary-button:hover {
  background: #353940;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  min-height: 145px;
  padding: 24px;
  background: var(--panel);
  text-align: left;
}

.metric-card.active {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.metric-card span {
  font-size: 10px;
  letter-spacing: 1px;
}

.metric-card strong {
  font-size: 42px;
  font-weight: 400;
  letter-spacing: -2px;
}

.metric-card small {
  font-size: 11px;
}

.filter-panel {
  margin: 28px 0 18px;
  padding: 18px;
  border: 1px solid var(--line);
}

.filter-fields {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.filter-fields label {
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 10px;
  letter-spacing: .5px;
}

.filter-fields input {
  width: 100%;
  min-width: 0;
  padding: 12px;
  font-size: 12px;
  outline: none;
}

.filter-fields input:focus {
  border-color: var(--ink);
}

.filter-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 18px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 10px;
  cursor: pointer;
}

.checkbox-label input {
  accent-color: var(--dark);
}

.action-buttons {
  display: flex;
  gap: 5px;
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

.session-row {
  display: grid;
  grid-template-columns:
    56px minmax(0, 1fr) 100px auto;
  align-items: center;
  gap: 16px;
  padding: 22px 10px;
  border-bottom: 1px solid var(--line);
}

.session-symbol {
  width: 56px;
  height: 56px;
  display: grid;
  place-items: center;
  background: var(--panel);
  color: var(--muted);
}

.session-symbol svg {
  width: 38px;
  height: 38px;
}

.session-info,
.session-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.session-info strong {
  font-size: 14px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.session-info small,
.session-stats small {
  font-size: 10px;
  color: var(--muted);
}

.answer-preview {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.status-label {
  width: fit-content;
  padding: 7px 10px;
  border: 1px solid var(--line);
  background: var(--panel);
  font-size: 10px;
}

.status-label.failed {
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

.detail-header {
  padding: 28px;
  margin-bottom: 18px;
  background: var(--dark);
  color: var(--base);
}

.detail-header .eyebrow,
.detail-header p {
  color: var(--line);
}

.detail-header h2 {
  font-size: 36px;
}

.session-id {
  overflow-wrap: anywhere;
  margin-bottom: 8px;
}

.detail-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
  margin-bottom: 18px;
}

.detail-metrics > div {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 24px;
  background: var(--panel);
  border: 1px solid var(--line);
}

.detail-metrics span {
  font-size: 10px;
  letter-spacing: 1px;
}

.detail-metrics strong {
  font-size: 32px;
  font-weight: 400;
}

.conversation-panel {
  padding: 26px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--base);
}

.panel-heading {
  padding-bottom: 18px;
  margin-bottom: 24px;
  border-bottom: 1px solid var(--line);
}

.panel-heading > span {
  font-size: 10px;
  letter-spacing: 1px;
  color: var(--muted);
}

.message-row {
  display: flex;
  justify-content: flex-start;
  margin-bottom: 20px;
}

.message-row.user-message {
  justify-content: flex-end;
}

.message-card {
  width: fit-content;
  min-width: 0;
  max-width: 85%;
  padding: 20px;
  border: 1px solid var(--line);
  background: var(--panel);
  color: var(--ink);
}

.message-card.assistant-message {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.message-card.failed-message {
  border: 1px dashed #A32C2C;
}

.message-header {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: 1px;
}

.message-content {
  padding: 18px 0;
  font-size: 13px;
  line-height: 1.8;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.message-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
  font-size: 9px;
  opacity: .75;
  overflow-wrap: anywhere;
}

.error-message {
  padding: 16px;
  margin-bottom: 18px;
  border: 1px solid #A32C2C;
  color: #A32C2C;
  font-size: 12px;
}

@media (max-width: 900px) {
  .session-row {
    grid-template-columns:
      48px minmax(0, 1fr) auto;
    gap: 12px;
  }

  .session-symbol {
    width: 48px;
    height: 48px;
  }

  .filter-fields {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {
  .section-header {
    flex-wrap: wrap;
  }

  .metric-card {
    min-height: 120px;
    padding: 16px;
  }

  .metric-card strong {
    font-size: 30px;
  }

  .filter-actions {
    flex-wrap: wrap;
  }

  .conversation-panel {
    padding: 16px;
  }

  .message-card {
    max-width: 100%;
    padding: 14px;
  }

  .detail-metrics > div {
    padding: 16px;
  }
}
</style>

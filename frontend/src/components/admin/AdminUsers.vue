
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

interface User {
  id: number
  email: string
  nickname: string
  role: string
  createdAt: string
  isDeleted: boolean
  isSuspended: boolean
}

interface UserDetail extends User {
  phone: string | null
  orderCount: number
  totalSpent: number
}

interface UserPage {
  items: User[]
  total: number
  page: number
  pageSize: number
}

const users = ref<User[]>([])
const selected = ref<UserDetail | null>(null)

const loading = ref(false)
const detailLoading = ref(false)
const errorMessage = ref('')

const keyword = ref('')
const appliedKeyword = ref('')

const page = ref(1)
const pageSize = 10
const total = ref(0)
const registeredCount = ref<number | null>(null)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

function money(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
}

function formatId(id: number) {
  return String(id).padStart(4, '0')
}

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

function showError(error: unknown) {
  errorMessage.value = isAxiosError(error)
    ? error.response?.data?.message ||
      '회원 정보를 불러오지 못했습니다.'
    : '작업 중 오류가 발생했습니다.'
}

async function fetchUsers() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<UserPage>(
      '/admin/users',
      {
        params: {
          page: page.value,
          pageSize,
          keyword: appliedKeyword.value || undefined,
        },
      },
    )

    users.value = data.items
    total.value = data.total

    if (!appliedKeyword.value) {
      registeredCount.value = data.total
    }

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchUsers()
    }
  } catch (error) {
    users.value = []
    total.value = 0
    showError(error)
  } finally {
    loading.value = false
  }
}

async function refresh() {
  await fetchUsers()

  if (appliedKeyword.value) {
    try {
      const { data } = await http.get<UserPage>(
        '/admin/users',
        {
          params: {
            page: 1,
            pageSize: 1,
          },
        },
      )

      registeredCount.value = data.total
    } catch (error) {
      showError(error)
    }
  }
}

function searchUsers() {
  if (loading.value) return

  appliedKeyword.value = keyword.value.trim()
  page.value = 1
  fetchUsers()
}

function resetSearch() {
  keyword.value = ''
  searchUsers()
}

function changePage(next: number) {
  if (
    loading.value ||
    next < 1 ||
    next > totalPages.value
  ) return

  page.value = next
  fetchUsers()
}

async function openDetail(id: number) {
  if (detailLoading.value) return

  detailLoading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<UserDetail>(
      `/admin/users/${id}`,
    )

    selected.value = data

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    detailLoading.value = false
  }
}

async function toggleSuspend() {
  if (!selected.value || detailLoading.value) return

  const { id, isSuspended } = selected.value

  if (
    !window.confirm(
      isSuspended
        ? '이 회원의 이용 정지를 해제하시겠습니까?'
        : '이 회원의 이용을 정지하시겠습니까? 로그인된 기기에서도 바로 로그아웃됩니다.',
    )
  ) return

  detailLoading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.post<UserDetail>(
      `/admin/users/${id}/${isSuspended ? 'restore' : 'suspend'}`,
    )

    selected.value = data
    await fetchUsers()
  } catch (error) {
    showError(error)
  } finally {
    detailLoading.value = false
  }
}

function statusLabel(user: User) {
  if (user.isDeleted) return '탈퇴 회원'
  return user.isSuspended ? '정지 회원' : '정상 회원'
}

function backToList() {
  selected.value = null
  errorMessage.value = ''

  window.scrollTo({ top: 0 })
}

onMounted(refresh)
</script>

<template>
  <section class="users-module">

    <header class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 04 / USER MANAGEMENT
        </span>

        <h1>USERS.</h1>

        <p>등록 회원 및 계정 정보 관리</p>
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
        ← USER INDEX
      </button>
    </header>

    <div
      v-if="errorMessage"
      class="error-message"
      role="alert"
    >
      {{ errorMessage }}
    </div>

    <!-- 회원 목록 -->
    <template v-if="!selected">

      <div class="metric-card">
        <div>
          <span>TOTAL REGISTERED USERS</span>

          <strong>
            {{
              registeredCount === null
                ? '—'
                : String(registeredCount).padStart(3, '0')
            }}
          </strong>

          <small>등록 회원 수</small>
        </div>

        <div class="metric-symbol">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>

      <form
        class="search-panel"
        @submit.prevent="searchUsers"
      >
        <input
          v-model="keyword"
          maxlength="50"
          placeholder="이메일 / 닉네임 검색"
          aria-label="회원 검색"
          :disabled="loading"
        />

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
          @click="resetSearch"
        >
          RESET
        </button>
      </form>

      <div class="index-header">
        <span>USER INDEX</span>
        <span>{{ total }} RESULTS</span>
      </div>

      <div
        v-if="loading"
        class="empty-state"
      >
        RETRIEVING USER DATA...
      </div>

      <div
        v-else-if="!users.length"
        class="empty-state"
      >
        NO USERS FOUND.

        <p>등록된 회원 또는 검색 결과가 없습니다.</p>
      </div>

      <div v-else class="user-list">

        <article
          v-for="user in users"
          :key="user.id"
          class="user-row"
        >
          <div class="user-avatar">
            <svg
              viewBox="0 0 48 48"
              fill="none"
              aria-hidden="true"
            >
              <circle
                cx="24"
                cy="17"
                r="7"
                stroke="currentColor"
              />

              <path
                d="M10 39V35C10 28 38 28 38 35V39"
                stroke="currentColor"
              />

              <rect
                x="3"
                y="3"
                width="42"
                height="42"
                stroke="currentColor"
                stroke-dasharray="2 4"
              />
            </svg>
          </div>

          <div class="user-info">
            <span class="eyebrow">
              UID / {{ formatId(user.id) }}
            </span>

            <strong>{{ user.nickname }}</strong>

            <small>{{ user.email }}</small>
          </div>

          <div class="role-info">
            <span
              class="role-label"
              :class="{ admin: user.role === 'ADMIN' }"
            >
              {{ user.role }}
            </span>

            <small>
              {{ statusLabel(user) }}
            </small>
          </div>

          <div class="date-info">
            <small>REGISTERED AT</small>

            <span>
              {{ formatDate(user.createdAt) }}
            </span>
          </div>

          <button
            :disabled="detailLoading"
            @click="openDetail(user.id)"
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

    <!-- 회원 상세 -->
    <template v-else>

      <div class="detail-header">
        <div>
          <span class="eyebrow">
            USER IDENTIFICATION /
            {{ formatId(selected.id) }}
          </span>

          <h2>{{ selected.nickname }}</h2>

          <p>{{ selected.email }}</p>
        </div>

        <div class="detail-role">
          {{ selected.role }}
        </div>
      </div>

      <div class="detail-metrics">
        <div>
          <span>TOTAL ORDERS</span>

          <strong>
            {{ selected.orderCount.toLocaleString('ko-KR') }}
          </strong>

          <small>누적 주문 횟수</small>
        </div>

        <div>
          <span>TOTAL SPENT</span>

          <strong>
            {{ money(selected.totalSpent) }}
          </strong>

          <small>누적 결제 금액</small>
        </div>
      </div>

      <section class="panel">
        <div class="panel-heading">
          <span>01 / ACCOUNT INFORMATION</span>
          <h2>ACCOUNT DATA.</h2>
        </div>

        <div class="data-grid">

          <div>
            <small>USER ID / 회원 번호</small>
            <strong>{{ formatId(selected.id) }}</strong>
          </div>

          <div>
            <small>NICKNAME / 닉네임</small>
            <strong>{{ selected.nickname }}</strong>
          </div>

          <div>
            <small>EMAIL / 이메일</small>
            <strong>{{ selected.email }}</strong>
          </div>

          <div>
            <small>CONTACT / 연락처</small>
            <strong>{{ selected.phone || '미등록' }}</strong>
          </div>

          <div>
            <small>ROLE / 회원 권한</small>
            <strong>{{ selected.role }}</strong>
          </div>

          <div>
            <small>STATUS / 계정 상태</small>

            <strong>
              {{ statusLabel(selected) }}
            </strong>
          </div>

          <div class="full-width">
            <small>REGISTERED AT / 가입일</small>

            <strong>
              {{ formatDate(selected.createdAt) }}
            </strong>
          </div>

        </div>
      </section>

      <section
        v-if="!selected.isDeleted && selected.role !== 'ADMIN'"
        class="access-panel"
      >
        <div>
          <span class="eyebrow">02 / ACCESS CONTROL</span>

          <h2>ACCOUNT ACCESS.</h2>

          <p>
            {{
              selected.isSuspended
                ? '정지된 회원입니다. 해제하면 다시 로그인할 수 있습니다.'
                : '정지하면 로그인과 주문을 할 수 없습니다.'
            }}
          </p>
        </div>

        <button
          :disabled="detailLoading"
          @click="toggleSuspend"
        >
          {{ selected.isSuspended ? 'RESTORE USER' : 'SUSPEND USER' }}
        </button>
      </section>

      <button @click="backToList">
        ← BACK TO USER INDEX
      </button>

    </template>

  </section>
</template>

<style scoped>
.users-module {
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
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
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

input {
  width: 100%;
  min-width: 0;
  padding: 13px 12px;
  font-size: 12px;
  outline: none;
}

input:focus {
  border-color: var(--ink);
}

.metric-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 28px;
  min-height: 140px;
  background: var(--panel);
  border: 1px solid var(--line);
}

.metric-card > div:first-child {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.metric-card span,
.detail-metrics span {
  font-size: 10px;
  letter-spacing: 1px;
}

.metric-card strong {
  font-size: 48px;
  font-weight: 400;
  letter-spacing: -2px;
}

.metric-card small,
.detail-metrics small {
  font-size: 11px;
  color: var(--muted);
}

.metric-symbol {
  position: relative;
  width: 100px;
  height: 100px;
  display: grid;
  place-items: center;
}

.metric-symbol span {
  position: absolute;
  width: 80px;
  height: 80px;
  border: 1px solid var(--line);
  border-radius: 50%;
}

.metric-symbol span:nth-child(2) {
  width: 56px;
  height: 56px;
  border-radius: 0;
  transform: rotate(45deg);
}

.metric-symbol span:nth-child(3) {
  width: 32px;
  height: 32px;
  border-color: var(--ink);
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

.user-row {
  display: grid;
  grid-template-columns:
    56px minmax(0, 1fr)
    80px 135px auto;
  align-items: center;
  gap: 16px;
  padding: 20px 10px;
  border-bottom: 1px solid var(--line);
}

.user-avatar {
  width: 56px;
  height: 56px;
  display: grid;
  place-items: center;
  background: var(--panel);
  color: var(--muted);
}

.user-avatar svg {
  width: 36px;
  height: 36px;
}

.user-info,
.role-info,
.date-info {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}

.user-info strong {
  font-size: 15px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.user-info small,
.role-info small,
.date-info small {
  font-size: 10px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.date-info span {
  font-size: 11px;
}

.role-label {
  width: fit-content;
  padding: 7px 10px;
  border: 1px solid var(--line);
  background: var(--panel);
  font-size: 10px;
}

.role-label.admin {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 24px;
  margin: 30px 0;
  font-size: 11px;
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

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding: 30px;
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

.detail-role {
  padding: 12px 18px;
  border: 1px solid var(--line);
  font-size: 11px;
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

.detail-metrics strong {
  font-size: clamp(20px, 3vw, 32px);
  font-weight: 400;
  letter-spacing: -1px;
  overflow-wrap: anywhere;
}

.panel {
  padding: 26px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--base);
}

.access-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding: 26px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--panel);
}

.panel-heading {
  padding-bottom: 18px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--line);
}

.panel-heading > span {
  font-size: 10px;
  color: var(--muted);
  letter-spacing: 1px;
}

.data-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.data-grid > div {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px;
  background: var(--panel);
}

.data-grid small {
  font-size: 10px;
  color: var(--muted);
}

.data-grid strong {
  font-size: 13px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.full-width {
  grid-column: 1 / -1;
}

.error-message {
  padding: 16px;
  margin-bottom: 18px;
  border: 1px solid #A32C2C;
  color: #A32C2C;
  font-size: 12px;
}

@media (max-width: 1100px) {
  .user-row {
    grid-template-columns:
      48px minmax(0, 1fr) auto;
    gap: 12px;
  }

  .user-avatar {
    width: 48px;
    height: 48px;
  }
}

@media (max-width: 600px) {
  .section-header,
  .detail-header {
    flex-wrap: wrap;
  }

  .metric-card {
    padding: 20px;
  }

  .metric-symbol {
    width: 80px;
  }

  .search-panel {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .search-panel input {
    grid-column: 1 / -1;
  }

  .panel {
    padding: 16px;
  }

  .data-grid {
    grid-template-columns: 1fr;
  }

  .detail-metrics > div {
    padding: 16px;
  }
}
</style>

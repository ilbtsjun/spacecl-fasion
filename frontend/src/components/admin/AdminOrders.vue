
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

type OrderStatus =
  | 'PAID'
  | 'SHIPPING'
  | 'DELIVERED'
  | 'CANCELED'

type ChangeStatus = Exclude<OrderStatus, 'PAID'>

interface Order {
  id: number
  orderNumber: string
  status: OrderStatus
  totalPrice: number
  orderedAt: string
  firstItemName: string
  itemCount: number
  thumbnailUrl: string | null
  receiverName: string
}

interface OrderItem {
  id: number
  productId: number
  productName: string
  thumbnailUrl: string | null
  color: string
  size: string
  unitPrice: number
  quantity: number
  lineTotal: number
}

interface OrderDetail {
  id: number
  orderNumber: string
  status: OrderStatus
  totalPrice: number
  receiverName: string
  phone: string
  address: string
  memo: string | null
  orderedAt: string
  canceledAt: string | null
  items: OrderItem[]
  statusLogs: StatusLog[]
}

interface StatusLog {
  fromStatus: OrderStatus
  toStatus: OrderStatus
  actorNickname: string
  actorRole: string
  createdAt: string
}

interface OrderPage {
  items: Order[]
  total: number
  page: number
  pageSize: number
}

const orders = ref<Order[]>([])
const selected = ref<OrderDetail | null>(null)

const loading = ref(false)
const busy = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const keyword = ref('')
const status = ref<OrderStatus | ''>('')

const page = ref(1)
const pageSize = 10
const total = ref(0)

const nextStatus = ref<ChangeStatus | ''>('')

const statuses: OrderStatus[] = [
  'PAID',
  'SHIPPING',
  'DELIVERED',
  'CANCELED',
]

const statusLabels: Record<OrderStatus, string> = {
  PAID: '결제 완료',
  SHIPPING: '배송 중',
  DELIVERED: '배송 완료',
  CANCELED: '주문 취소',
}

const totals = ref<Record<OrderStatus, number | null>>({
  PAID: null,
  SHIPPING: null,
  DELIVERED: null,
  CANCELED: null,
})

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

const availableStatuses = computed<ChangeStatus[]>(() => {
  switch (selected.value?.status) {
    case 'PAID':
      return ['SHIPPING', 'CANCELED']

    case 'SHIPPING':
      return ['DELIVERED']

    default:
      return []
  }
})

function money(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
}

function formatDate(value: string | null) {
  if (!value) return '-'

  return new Date(value).toLocaleString('ko-KR', {
    timeZone: 'Asia/Seoul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

function showError(error: unknown) {
  if (isAxiosError(error)) {
    const data = error.response?.data

    errorMessage.value =
      data?.message ||
      (
        typeof data?.detail === 'string'
          ? data.detail
          : '주문 정보를 처리하지 못했습니다.'
      )
  } else {
    errorMessage.value =
      '작업 중 오류가 발생했습니다.'
  }
}

async function fetchOrders() {
  loading.value = true

  try {
    const { data } = await http.get<OrderPage>(
      '/admin/orders',
      {
        params: {
          page: page.value,
          pageSize,
          keyword: keyword.value.trim() || undefined,
          status: status.value || undefined,
        },
      },
    )

    orders.value = data.items
    total.value = data.total

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchOrders()
    }
  } catch (error) {
    orders.value = []
    total.value = 0
    showError(error)
  } finally {
    loading.value = false
  }
}

async function fetchTotals() {
  const results = await Promise.allSettled(
    statuses.map(async state => {
      const { data } = await http.get<OrderPage>(
        '/admin/orders',
        {
          params: {
            page: 1,
            pageSize: 1,
            status: state,
          },
        },
      )

      totals.value[state] = data.total
    })
  )

  if (results.some(result => result.status === 'rejected')) {
    errorMessage.value =
      '일부 주문 통계를 불러오지 못했습니다.'
  }
}

async function refresh() {
  clearMessages()

  await Promise.all([
    fetchOrders(),
    fetchTotals(),
  ])
}

function searchOrders() {
  if (loading.value) return

  clearMessages()
  page.value = 1
  fetchOrders()
}

function resetFilters() {
  keyword.value = ''
  status.value = ''
  searchOrders()
}

function filterStatus(state: OrderStatus) {
  if (loading.value) return

  status.value = status.value === state ? '' : state
  searchOrders()
}

function changePage(next: number) {
  if (
    loading.value ||
    next < 1 ||
    next > totalPages.value
  ) return

  clearMessages()
  page.value = next
  fetchOrders()
}

async function openDetail(id: number) {
  if (busy.value) return

  clearMessages()
  busy.value = true

  try {
    const { data } = await http.get<OrderDetail>(
      `/admin/orders/${id}`,
    )

    selected.value = data
    nextStatus.value = ''

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function backToList() {
  if (busy.value) return

  selected.value = null
  nextStatus.value = ''

  await refresh()

  window.scrollTo({ top: 0 })
}

async function updateStatus() {
  if (
    !selected.value ||
    !nextStatus.value ||
    busy.value
  ) return

  const target = nextStatus.value

  if (!availableStatuses.value.includes(target)) {
    errorMessage.value =
      '변경할 수 없는 주문 상태입니다.'
    return
  }

  const confirmed = window.confirm(
    `주문 상태를 '${statusLabels[target]}'로 변경하시겠습니까?`
  )

  if (!confirmed) return

  clearMessages()
  busy.value = true

  const id = selected.value.id

  try {
    await http.patch(
      `/admin/orders/${id}/status`,
      { status: target },
    )

    nextStatus.value = ''

    successMessage.value =
      '주문 상태가 변경되었습니다.'

    try {
      const { data } = await http.get<OrderDetail>(
        `/admin/orders/${id}`,
      )

      selected.value = data
    } catch {
      selected.value = null

      errorMessage.value =
        '상태는 변경되었지만 상세 정보를 다시 불러오지 못했습니다.'
    }

    await Promise.all([
      fetchOrders(),
      fetchTotals(),
    ])
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

onMounted(refresh)
</script>

<template>
  <section class="orders-module">

    <header class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 03 / ORDER CONTROL
        </span>

        <h1>ORDERS.</h1>

        <p>주문 내역 및 배송 상태 관리</p>
      </div>

      <button
        v-if="!selected"
        :disabled="loading || busy"
        @click="refresh"
      >
        ↻ REFRESH
      </button>

      <button
        v-else
        :disabled="busy"
        @click="backToList"
      >
        ← ORDER INDEX
      </button>
    </header>

    <div
      v-if="errorMessage"
      class="message error"
      role="alert"
    >
      {{ errorMessage }}
    </div>

    <div
      v-if="successMessage"
      class="message success"
      role="status"
    >
      {{ successMessage }}
    </div>

    <!-- 주문 목록 -->
    <template v-if="!selected">

      <div class="metric-grid">
        <button
          v-for="state in statuses"
          :key="state"
          class="metric-card"
          :class="{ active: status === state }"
          :disabled="loading || busy"
          @click="filterStatus(state)"
        >
          <span>{{ state }}</span>

          <strong>
            {{
              totals[state] === null
                ? '—'
                : String(totals[state]).padStart(3, '0')
            }}
          </strong>

          <small>{{ statusLabels[state] }}</small>
        </button>
      </div>

      <form
        class="filter-panel"
        @submit.prevent="searchOrders"
      >
        <input
          v-model="keyword"
          maxlength="50"
          placeholder="주문번호 / 수령인 검색"
          aria-label="주문 검색"
          :disabled="loading"
        />

        <select
          v-model="status"
          aria-label="주문 상태"
          :disabled="loading"
          @change="searchOrders"
        >
          <option value="">ALL STATUS</option>

          <option
            v-for="state in statuses"
            :key="state"
            :value="state"
          >
            {{ statusLabels[state] }}
          </option>
        </select>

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
      </form>

      <div class="index-header">
        <span>ORDER INDEX</span>
        <span>{{ total }} RESULTS</span>
      </div>

      <div v-if="loading" class="empty-state">
        RETRIEVING ORDER DATA...
      </div>

      <div
        v-else-if="!orders.length"
        class="empty-state"
      >
        NO ORDERS FOUND.

        <p>주문 내역 또는 검색 결과가 없습니다.</p>
      </div>

      <div v-else class="order-list">
        <article
          v-for="order in orders"
          :key="order.id"
          class="order-row"
        >
          <div class="thumbnail">
            <img
              v-if="order.thumbnailUrl"
              :src="order.thumbnailUrl"
              :alt="order.firstItemName"
              loading="lazy"
            />

            <span v-else>NO IMG</span>
          </div>

          <div class="order-info">
            <span class="eyebrow">
              {{ order.orderNumber }}
            </span>

            <strong>
              {{ order.firstItemName }}

              <template v-if="order.itemCount > 1">
                외 {{ order.itemCount - 1 }}건
              </template>
            </strong>

            <small>
              {{ order.receiverName }} /
              {{ formatDate(order.orderedAt) }}
            </small>
          </div>

          <div class="price-info">
            <small>TOTAL</small>
            <strong>{{ money(order.totalPrice) }}</strong>
          </div>

          <div class="status-info">
            <span
              class="status-label"
              :class="order.status.toLowerCase()"
            >
              {{ order.status }}
            </span>

            <small>
              {{ statusLabels[order.status] }}
            </small>
          </div>

          <button
            :disabled="busy"
            @click="openDetail(order.id)"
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

    <!-- 주문 상세 -->
    <template v-else>

      <div class="detail-header">
        <div>
          <span class="eyebrow">
            ORDER IDENTIFICATION
          </span>

          <h2>{{ selected.orderNumber }}</h2>

          <p>{{ formatDate(selected.orderedAt) }}</p>
        </div>

        <span class="detail-status">
          {{ selected.status }}
        </span>
      </div>

      <!-- 주문 상품 -->
      <section class="panel">
        <div class="panel-heading">
          <span>01 / ORDER CONTENTS</span>
          <h2>ORDER ITEMS.</h2>
        </div>

        <article
          v-for="item in selected.items"
          :key="item.id"
          class="detail-item"
        >
          <div class="thumbnail">
            <img
              v-if="item.thumbnailUrl"
              :src="item.thumbnailUrl"
              :alt="item.productName"
            />

            <span v-else>NO IMG</span>
          </div>

          <div class="order-info">
            <strong>{{ item.productName }}</strong>

            <small>
              {{ item.color }} / {{ item.size }}
            </small>

            <small>
              {{ money(item.unitPrice) }}
              × {{ item.quantity }}
            </small>
          </div>

          <strong>{{ money(item.lineTotal) }}</strong>
        </article>

        <div class="total-panel">
          <span>TOTAL PAYMENT</span>
          <strong>{{ money(selected.totalPrice) }}</strong>
        </div>
      </section>

      <!-- 배송 정보 -->
      <section class="panel">
        <div class="panel-heading">
          <span>02 / DELIVERY INFORMATION</span>
          <h2>RECIPIENT DATA.</h2>
        </div>

        <div class="data-grid">
          <div>
            <small>RECEIVER / 수령인</small>
            <strong>{{ selected.receiverName }}</strong>
          </div>

          <div>
            <small>CONTACT / 연락처</small>
            <strong>{{ selected.phone }}</strong>
          </div>

          <div class="full-width">
            <small>ADDRESS / 배송지</small>
            <strong>{{ selected.address }}</strong>
          </div>

          <div class="full-width">
            <small>MEMO / 배송 요청사항</small>
            <strong>{{ selected.memo || '-' }}</strong>
          </div>
        </div>
      </section>

      <!-- 주문 상태 변경 -->
      <section class="panel">
        <div class="panel-heading">
          <span>03 / STATUS CONTROL</span>
          <h2>ORDER STATUS.</h2>
        </div>

        <div class="status-track">
          <div
            v-for="state in statuses"
            :key="state"
            class="track-item"
            :class="{
              current: selected.status === state
            }"
          >
            <span>{{ state }}</span>
            <small>{{ statusLabels[state] }}</small>
          </div>
        </div>

        <form
          v-if="availableStatuses.length"
          class="status-form"
          @submit.prevent="updateStatus"
        >
          <label>
            CHANGE STATUS / 주문 상태 변경

            <select
              v-model="nextStatus"
              required
              :disabled="busy"
            >
              <option value="" disabled>
                변경할 상태 선택
              </option>

              <option
                v-for="state in availableStatuses"
                :key="state"
                :value="state"
              >
                {{ statusLabels[state] }}
              </option>
            </select>
          </label>

          <button
            type="submit"
            class="primary-button"
            :disabled="busy || !nextStatus"
          >
            {{
              busy
                ? 'PROCESSING...'
                : 'UPDATE STATUS ↗'
            }}
          </button>
        </form>

        <div v-else class="closed-message">
          ORDER CLOSED.

          <p>종료된 주문은 상태를 변경할 수 없습니다.</p>
        </div>

        <p
          v-if="selected.canceledAt"
          class="canceled-info"
        >
          CANCELED AT /
          {{ formatDate(selected.canceledAt) }}
        </p>

        <ul
          v-if="selected.statusLogs.length"
          class="status-logs"
        >
          <li
            v-for="log in selected.statusLogs"
            :key="log.createdAt"
          >
            <span>
              {{ statusLabels[log.fromStatus] }}
              →
              {{ statusLabels[log.toStatus] }}
            </span>

            <span>
              {{ log.actorNickname }}
              ({{ log.actorRole === 'ADMIN' ? '관리자' : '회원' }})
            </span>

            <time>{{ formatDate(log.createdAt) }}</time>
          </li>
        </ul>
      </section>

      <button
        :disabled="busy"
        @click="backToList"
      >
        ← BACK TO ORDER INDEX
      </button>

    </template>

  </section>
</template>

<style scoped>
.orders-module {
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
  font-size: 24px;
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
input,
select {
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

input,
select {
  min-width: 0;
  width: 100%;
  padding: 13px 12px;
  font-size: 12px;
  outline: none;
}

input:focus,
select:focus {
  border-color: var(--ink);
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  min-height: 135px;
  padding: 20px;
  background: var(--panel);
  text-align: left;
}

.metric-card.active {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.metric-card strong {
  font-size: 32px;
  font-weight: 400;
  letter-spacing: -1px;
}

.metric-card small {
  font-size: 10px;
}

.filter-panel {
  display: grid;
  grid-template-columns:
    minmax(120px, 2fr)
    minmax(100px, 1fr)
    auto auto;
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

.order-row {
  display: grid;
  grid-template-columns:
    72px minmax(0, 1fr)
    110px 100px auto;
  align-items: center;
  gap: 16px;
  padding: 18px 10px;
  border-bottom: 1px solid var(--line);
}

.thumbnail {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 72px;
  height: 88px;
  background: var(--panel);
  color: var(--muted);
  font-size: 9px;
}

.thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.order-info,
.price-info,
.status-info {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}

.order-info strong {
  font-size: 14px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.order-info small,
.price-info small,
.status-info small {
  font-size: 10px;
  color: var(--muted);
}

.price-info strong {
  font-size: 13px;
  font-weight: 500;
}

.status-label {
  width: fit-content;
  padding: 7px 8px;
  border: 1px solid var(--line);
  font-size: 9px;
}

.status-label.paid {
  background: var(--dark);
  color: var(--base);
}

.status-label.shipping {
  background: var(--panel);
}

.status-label.canceled {
  border-style: dashed;
  color: var(--muted);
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
  gap: 16px;
  padding: 26px;
  margin-bottom: 18px;
  background: var(--dark);
  color: var(--base);
}

.detail-header .eyebrow,
.detail-header p {
  color: var(--line);
}

.detail-status {
  padding: 10px;
  border: 1px solid var(--line);
  font-size: 10px;
}

.panel {
  padding: 26px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--base);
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

.detail-item {
  display: grid;
  grid-template-columns:
    72px minmax(0, 1fr) auto;
  align-items: center;
  gap: 16px;
  padding: 16px 0;
  border-bottom: 1px solid var(--line);
}

.detail-item > strong {
  font-size: 13px;
  font-weight: 500;
}

.total-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 22px;
  margin-top: 20px;
  background: var(--dark);
  color: var(--base);
}

.total-panel span {
  font-size: 10px;
  letter-spacing: .5px;
}

.total-panel strong {
  font-size: 25px;
  font-weight: 400;
}

.data-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.data-grid > div {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  background: var(--panel);
}

.data-grid small {
  color: var(--muted);
  font-size: 10px;
}

.data-grid strong {
  font-size: 13px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.full-width {
  grid-column: 1 / -1;
}

.status-track {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
}

.track-item {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px 10px;
  background: var(--panel);
  border: 1px solid var(--line);
  text-align: center;
  font-size: 10px;
}

.track-item.current {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.track-item small {
  font-size: 10px;
}

.status-form {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  margin-top: 24px;
}

.status-form label {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 10px;
  font-size: 10px;
  letter-spacing: .5px;
}

.status-form button {
  min-height: 42px;
}

.closed-message {
  padding: 22px;
  margin-top: 20px;
  background: var(--panel);
  font-size: 12px;
  text-align: center;
}

.closed-message p {
  margin-top: 8px;
}

.canceled-info {
  margin-top: 18px;
}

.status-logs {
  margin-top: 18px;
  padding: 0;
  border-top: 1px solid var(--line);
  list-style: none;
}

.status-logs li {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
}

.message {
  padding: 16px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  background: var(--panel);
  font-size: 12px;
}

.message.error {
  color: #A32C2C;
  border-color: #A32C2C;
}

.message.success {
  color: #254D3C;
}

@media (max-width: 1100px) {
  .order-row {
    grid-template-columns:
      64px minmax(0, 1fr) 100px;
    gap: 12px;
  }

  .thumbnail {
    width: 64px;
    height: 80px;
  }

  .filter-panel {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .section-header,
  .detail-header {
    flex-wrap: wrap;
  }

  .metric-grid,
  .status-track {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .metric-card {
    min-height: 110px;
    padding: 14px;
  }

  .metric-card strong {
    font-size: 26px;
  }

  .panel {
    padding: 16px;
  }

  .data-grid {
    grid-template-columns: 1fr;
  }

  .status-form {
    flex-direction: column;
    align-items: stretch;
  }

  .total-panel strong {
    font-size: 20px;
  }
}
</style>

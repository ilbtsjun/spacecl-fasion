
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

type OrderStatus =
  | 'PAID'
  | 'SHIPPING'
  | 'DELIVERED'
  | 'CANCELED'

interface Order {
  id: number
  orderNumber: string
  status: OrderStatus
  totalPrice: number
  orderedAt: string
  firstItemName: string
  itemCount: number
  thumbnailUrl: string | null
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
}

interface OrderPage {
  items: Order[]
  total: number
  page: number
  pageSize: number
}

const orders = ref<Order[]>([])
const selectedStatus = ref<OrderStatus | 'ALL'>('ALL')

const expandedId = ref<number | null>(null)
const detail = ref<OrderDetail | null>(null)

const loading = ref(true)
const detailLoading = ref(false)
const canceling = ref(false)

const errorMessage = ref('')
const detailError = ref('')
const successMessage = ref('')

const page = ref(1)
const pageSize = 10
const total = ref(0)

const totalRecords = ref<number | null>(null)
const shippingCount = ref<number | null>(null)
const deliveredCount = ref<number | null>(null)

let listRequest = 0
let detailRequest = 0

const filters: {
  code: OrderStatus | 'ALL'
  label: string
}[] = [
  { code: 'ALL', label: '전체' },
  { code: 'PAID', label: '결제 완료' },
  { code: 'SHIPPING', label: '배송 중' },
  { code: 'DELIVERED', label: '배송 완료' },
  { code: 'CANCELED', label: '주문 취소' },
]

const statusLabels: Record<OrderStatus, string> = {
  PAID: '결제 완료',
  SHIPPING: '배송 중',
  DELIVERED: '배송 완료',
  CANCELED: '주문 취소',
}

function formatPrice(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString('ko-KR')
}

function formatCount(value: number | null) {
  return value === null
    ? '—'
    : String(value).padStart(2, '0')
}

function getError(error: unknown, fallback: string) {
  return isAxiosError(error)
    ? error.response?.data?.message || fallback
    : fallback
}

async function fetchSummary() {
  try {
    const [all, shipping, delivered] = await Promise.all([
      http.get<OrderPage>('/orders', {
        params: { page: 1, pageSize: 1 },
      }),
      http.get<OrderPage>('/orders', {
        params: {
          page: 1,
          pageSize: 1,
          status: 'SHIPPING',
        },
      }),
      http.get<OrderPage>('/orders', {
        params: {
          page: 1,
          pageSize: 1,
          status: 'DELIVERED',
        },
      }),
    ])

    totalRecords.value = all.data.total
    shippingCount.value = shipping.data.total
    deliveredCount.value = delivered.data.total
  } catch {
    totalRecords.value = null
    shippingCount.value = null
    deliveredCount.value = null
  }
}

async function fetchOrders() {
  const request = ++listRequest
  ++detailRequest

  loading.value = true
  errorMessage.value = ''
  expandedId.value = null
  detail.value = null

  try {
    const { data } = await http.get<OrderPage>(
      '/orders',
      {
        params: {
          page: page.value,
          pageSize,
          ...(selectedStatus.value !== 'ALL'
            ? { status: selectedStatus.value }
            : {}),
        },
      }
    )

    if (request !== listRequest) return

    orders.value = data.items
    total.value = data.total
  } catch (error) {
    if (request !== listRequest) return

    orders.value = []
    errorMessage.value = getError(
      error,
      '주문 내역을 불러오지 못했습니다.'
    )
  } finally {
    if (request === listRequest) {
      loading.value = false
    }
  }
}

function selectFilter(status: OrderStatus | 'ALL') {
  selectedStatus.value = status
  page.value = 1
  successMessage.value = ''
  fetchOrders()
}

function changePage(next: number) {
  if (
    next < 1 ||
    next > Math.ceil(total.value / pageSize)
  ) return

  page.value = next
  fetchOrders()
}

async function openDetail(id: number) {
  const request = ++detailRequest

  if (expandedId.value === id) {
    expandedId.value = null
    detail.value = null
    detailLoading.value = false
    return
  }

  expandedId.value = id
  detail.value = null
  detailLoading.value = true
  detailError.value = ''

  try {
    const { data } = await http.get<OrderDetail>(
      `/orders/${id}`
    )

    if (request === detailRequest) {
      detail.value = data
    }
  } catch (error) {
    if (request === detailRequest) {
      detailError.value = getError(
        error,
        '주문 상세 정보를 불러오지 못했습니다.'
      )
    }
  } finally {
    if (request === detailRequest) {
      detailLoading.value = false
    }
  }
}

async function cancelOrder(id: number) {
  if (
    canceling.value ||
    detail.value?.status !== 'PAID'
  ) return

  const confirmed = window.confirm(
    '주문을 취소하시겠습니까?'
  )

  if (!confirmed) return

  canceling.value = true
  detailError.value = ''
  successMessage.value = ''

  try {
    await http.post(`/orders/${id}/cancel`)

    successMessage.value =
      '주문이 정상적으로 취소되었습니다.'

    page.value = 1

    await Promise.all([
      fetchOrders(),
      fetchSummary(),
    ])
  } catch (error) {
    detailError.value = getError(
      error,
      '주문 취소에 실패했습니다.'
    )
  } finally {
    canceling.value = false
  }
}

onMounted(() => {
  fetchOrders()
  fetchSummary()
})
</script>

<template>
  <div class="order-system">

    <!-- SUMMARY -->
    <div class="summary-grid">

      <div class="summary-panel">
        <span>TOTAL RECORDS</span>
        <strong>{{ formatCount(totalRecords) }}</strong>
        <small>전체 주문</small>
      </div>

      <div class="summary-panel">
        <span>IN TRANSIT</span>
        <strong>{{ formatCount(shippingCount) }}</strong>
        <small>배송 중</small>
      </div>

      <div class="summary-panel">
        <span>DELIVERED</span>
        <strong>{{ formatCount(deliveredCount) }}</strong>
        <small>배송 완료</small>
      </div>

    </div>

    <!-- FILTERS -->
    <div class="filter-list">

      <button
        v-for="filter in filters"
        :key="filter.code"
        type="button"
        class="filter-button"
        :class="{
          selected: selectedStatus === filter.code
        }"
        :aria-pressed="selectedStatus === filter.code"
        :disabled="canceling"
        @click="selectFilter(filter.code)"
      >
        <span>{{ filter.code }}</span>
        <small>{{ filter.label }}</small>
      </button>

    </div>

    <p
      v-if="successMessage"
      class="success-message"
      role="status"
    >
      {{ successMessage }}
    </p>

    <!-- LOADING -->
    <div v-if="loading" class="empty-state">
      LOADING TRANSACTIONS...
    </div>

    <!-- ERROR -->
    <div v-else-if="errorMessage" class="empty-state">
      <p class="error-message">{{ errorMessage }}</p>

      <button
        type="button"
        class="text-button"
        @click="fetchOrders"
      >
        [ RETRY ]
      </button>
    </div>

    <!-- EMPTY -->
    <div v-else-if="!orders.length" class="empty-state">

      <svg
        viewBox="0 0 120 100"
        class="empty-diagram"
        aria-hidden="true"
      >
        <g
          fill="none"
          stroke="#858B94"
          stroke-width=".7"
        >
          <rect x="25" y="10" width="70" height="80"/>
          <path d="M25 30 H95 M25 50 H95 M25 70 H95"/>
          <path d="M45 10 V90 M75 10 V90"/>
          <path d="M15 0 V100 M105 0 V100"/>
        </g>

        <text
          x="60"
          y="55"
          font-size="15"
          fill="#15171A"
          text-anchor="middle"
        >
          00
        </text>
      </svg>

      <h3>NO TRANSACTIONS.</h3>
      <p>해당하는 주문 내역이 없습니다.</p>

      <RouterLink
        to="/"
        class="empty-link"
      >
        EXPLORE COLLECTION ↗
      </RouterLink>

    </div>

    <!-- ORDER LIST -->
    <div v-else class="order-list">

      <article
        v-for="order in orders"
        :key="order.id"
        class="order-card"
      >

        <div class="order-header">
          <div class="order-reference">
            <span>{{ formatDate(order.orderedAt) }}</span>
            <span>ORDER / {{ order.orderNumber }}</span>
          </div>

          <div class="order-status">
            <span>[ {{ order.status }} ]</span>
            <small>{{ statusLabels[order.status] }}</small>
          </div>
        </div>

        <div class="order-product">

          <div class="product-image">
            <img
              v-if="order.thumbnailUrl"
              :src="order.thumbnailUrl"
              :alt="order.firstItemName"
              @error="order.thumbnailUrl = null"
            />

            <span v-else>NO IMAGE</span>
          </div>

          <div class="product-info">
            <span class="micro-label">
              TRANSACTION / {{ order.id }}
            </span>

            <h3>{{ order.firstItemName }}</h3>

            <p v-if="order.itemCount > 1">
              외 {{ order.itemCount - 1 }}개 상품
            </p>

            <p v-else>주문 상품 1개</p>

            <strong>
              {{ formatPrice(order.totalPrice) }}
            </strong>
          </div>

        </div>

        <!-- DETAIL BUTTON -->
        <button
          type="button"
          class="detail-toggle"
          :aria-expanded="expandedId === order.id"
          :disabled="canceling"
          @click="openDetail(order.id)"
        >
          <span>TRANSACTION DETAILS / 주문 상세</span>

          <span>
            {{ expandedId === order.id ? '−' : '+' }}
          </span>
        </button>

        <!-- EXPANDED DETAIL -->
        <div
          v-if="expandedId === order.id"
          class="order-detail"
        >

          <p v-if="detailLoading" class="status-message">
            LOADING DETAILS...
          </p>

          <div v-else-if="detail">

            <h4>01 / ORDERED ITEMS</h4>

            <div
              v-for="item in detail.items"
              :key="item.id"
              class="detail-item"
            >

              <RouterLink
                :to="`/products/${item.productId}`"
                class="item-image"
              >
                <img
                  v-if="item.thumbnailUrl"
                  :src="item.thumbnailUrl"
                  :alt="item.productName"
                  @error="item.thumbnailUrl = null"
                />
                <span v-else>NO IMAGE</span>
              </RouterLink>

              <div class="item-info">
                <RouterLink :to="`/products/${item.productId}`">
                  <strong>{{ item.productName }}</strong>
                </RouterLink>

                <small>
                  {{ item.color }} / {{ item.size }}
                </small>

                <small>
                  {{ formatPrice(item.unitPrice) }}
                  × {{ item.quantity }}
                </small>
              </div>

              <span class="item-price">
                {{ formatPrice(item.lineTotal) }}
              </span>

            </div>

            <h4>02 / PAYMENT RECORD</h4>

            <div class="data-row">
              <span>ORDER NUMBER / 주문번호</span>
              <strong>{{ detail.orderNumber }}</strong>
            </div>

            <div class="data-row">
              <span>STATUS / 주문 상태</span>
              <strong>
                {{ statusLabels[detail.status] }}
              </strong>
            </div>

            <div class="data-row">
              <span>TOTAL PAYMENT / 결제금액</span>
              <strong>
                {{ formatPrice(detail.totalPrice) }}
              </strong>
            </div>

            <div
              v-if="detail.canceledAt"
              class="data-row"
            >
              <span>CANCELED AT / 취소일</span>
              <strong>
                {{ formatDate(detail.canceledAt) }}
              </strong>
            </div>

            <h4>03 / DELIVERY INFORMATION</h4>

            <div class="data-row">
              <span>RECIPIENT / 수령인</span>
              <strong>{{ detail.receiverName }}</strong>
            </div>

            <div class="data-row">
              <span>PHONE / 연락처</span>
              <strong>{{ detail.phone }}</strong>
            </div>

            <div class="data-row">
              <span>ADDRESS / 배송지</span>
              <strong>{{ detail.address }}</strong>
            </div>

            <div class="data-row">
              <span>MEMO / 배송 요청사항</span>
              <strong>{{ detail.memo || '—' }}</strong>
            </div>

            <button
              v-if="detail.status === 'PAID'"
              type="button"
              class="cancel-button"
              :disabled="canceling"
              @click="cancelOrder(detail.id)"
            >
              {{
                canceling
                  ? 'CANCELING...'
                  : '[ CANCEL ORDER / 주문 취소 ]'
              }}
            </button>

          </div>

          <p
            v-if="detailError"
            class="error-message"
            role="alert"
          >
            {{ detailError }}
          </p>

          <button
            v-if="detailError && !detail"
            type="button"
            class="text-button"
            @click="expandedId = null; openDetail(order.id)"
          >
            [ RETRY ]
          </button>

        </div>

      </article>

    </div>

    <!-- PAGINATION -->
    <div
      v-if="!loading && !errorMessage && total > pageSize"
      class="pagination"
    >
      <button
        type="button"
        :disabled="page === 1 || canceling"
        @click="changePage(page - 1)"
      >
        ← PREV
      </button>

      <span>
        {{ page }} / {{ Math.ceil(total / pageSize) }}
      </span>

      <button
        type="button"
        :disabled="
          page >= Math.ceil(total / pageSize) ||
          canceling
        "
        @click="changePage(page + 1)"
      >
        NEXT →
      </button>
    </div>

  </div>
</template>

<style scoped>
.order-system {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;

  width: 100%;
  color: var(--ink);
  font-family: Arial, 'Noto Sans KR', sans-serif;
}

.order-system * {
  box-sizing: border-box;
}

/* SUMMARY */

.summary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
  margin-bottom: 26px;
}

.summary-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  padding: 18px;
  background: var(--panel);
}

.summary-panel > span {
  color: #555B64;
  font-size: 11px;
}

.summary-panel strong {
  color: var(--ink);
  font-size: 36px;
  font-weight: 400;
  line-height: 1;
}

.summary-panel small {
  color: #555B64;
  font-size: 11px;
}

/* FILTERS */

.filter-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 24px;
}

.filter-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  border: 1px solid var(--line);
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  font-size: 11px;
  cursor: pointer;
}

.filter-button small {
  font-size: 10px;
  color: inherit;
  opacity: .8;
}

.filter-button:hover {
  border-color: var(--ink);
}

.filter-button.selected {
  background: var(--dark);
  border-color: var(--dark);
  color: #FFFFFF;
}

/* ORDER CARDS */

.order-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.order-card {
  border: 1px solid var(--line);
}

.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px;
  background: var(--panel);
}

.order-reference,
.order-status {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 11px;
  overflow-wrap: anywhere;
}

.order-status {
  flex-shrink: 0;
  text-align: right;
}

.order-status small {
  color: #555B64;
  font-size: 10px;
}

.order-product {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px;
}

.product-image {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 110px;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  background: var(--panel);
}

.product-image img,
.item-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-image span,
.item-image span {
  font-size: 9px;
  color: #555B64;
}

.product-info {
  flex: 1;
  min-width: 0;
}

.micro-label {
  font-size: 10px;
  color: #555B64;
}

.product-info h3 {
  margin: 12px 0 8px;
  color: var(--ink);
  font-size: 18px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.product-info p {
  margin: 0 0 16px;
  color: #555B64;
  font-size: 12px;
}

.product-info strong {
  font-size: 24px;
  font-weight: 400;
}

/* DETAIL */

.detail-toggle {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 46px;
  padding: 14px;
  border: none;
  border-radius: 0;
  background: var(--dark);
  color: #FFFFFF;
  font-size: 11px;
  cursor: pointer;
}

.detail-toggle:hover {
  background: #30353D;
}

.order-detail {
  padding: 20px;
}

.order-detail h4 {
  margin: 30px 0 14px;
  color: var(--ink);
  font-size: 12px;
  font-weight: 500;
}

.order-detail h4:first-child {
  margin-top: 0;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.item-image {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 65px;
  aspect-ratio: 3 / 4;
  flex-shrink: 0;
  overflow: hidden;
  background: var(--panel);
}

.item-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.item-info strong {
  font-size: 13px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.item-info a:hover {
  text-decoration: underline;
}

.item-info small {
  color: #555B64;
  font-size: 11px;
}

.item-price {
  font-size: 13px;
  white-space: nowrap;
}

.data-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.data-row > span {
  flex-shrink: 0;
  color: #555B64;
  font-size: 11px;
}

.data-row strong {
  min-width: 0;
  font-size: 12px;
  font-weight: 400;
  text-align: right;
  overflow-wrap: anywhere;
}

.cancel-button {
  width: 100%;
  margin-top: 24px;
  padding: 16px;
  border: 1px solid var(--ink);
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-size: 12px;
  cursor: pointer;
}

.cancel-button:hover {
  background: var(--dark);
  color: #FFFFFF;
}

.order-system button:disabled {
  opacity: .4;
  cursor: not-allowed;
}

/* EMPTY STATE */

.empty-state {
  padding: 45px 16px;
  border: 1px solid var(--line);
  text-align: center;
  color: #555B64;
  font-size: 12px;
}

.empty-diagram {
  display: block;
  width: 120px;
  margin: 0 auto 24px;
}

.empty-state h3 {
  margin: 0 0 12px;
  color: var(--ink);
  font-size: 24px;
  font-weight: 400;
}

.empty-link,
.text-button {
  display: inline-block;
  margin-top: 18px;
  padding: 10px 0;
  border: none;
  border-bottom: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  font-size: 11px;
  text-decoration: none;
  cursor: pointer;
}

/* PAGINATION */

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 24px;
  margin-top: 30px;
  font-size: 12px;
}

.pagination button {
  padding: 10px;
  border: 1px solid var(--line);
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-size: 11px;
  cursor: pointer;
}

.error-message {
  color: #B32626;
  font-size: 12px;
}

.success-message {
  color: #28634B;
  font-size: 12px;
}

.status-message {
  color: #555B64;
  font-size: 12px;
}

/* MOBILE */

@media (max-width: 600px) {
  .summary-panel {
    padding: 10px;
    gap: 10px;
  }

  .summary-panel > span {
    font-size: 9px;
  }

  .summary-panel strong {
    font-size: 27px;
  }

  .filter-button {
    padding: 10px;
    font-size: 10px;
  }

  .order-header {
    padding: 10px;
  }

  .order-reference,
  .order-status {
    font-size: 9px;
  }

  .order-product {
    padding: 12px;
    gap: 14px;
  }

  .product-image {
    width: 80px;
  }

  .product-info h3 {
    font-size: 14px;
  }

  .product-info strong {
    font-size: 20px;
  }

  .order-detail {
    padding: 12px;
  }

  .data-row {
    gap: 10px;
  }

  .data-row > span {
    flex-shrink: 1;
    font-size: 10px;
  }

  .item-image {
    width: 45px;
  }

  .item-price {
    font-size: 11px;
  }
}
/* 주문 내역 모서리 통일 */
.summary-panel {
  border-radius: 12px;
  overflow: hidden;
}

.order-card {
  border-radius: 14px;
  overflow: hidden;
}

.order-header {
  border-radius: 0;
}

.order-product {
  border-radius: 0;
}

.detail-toggle {
  border-radius: 0 !important;
}

.order-detail {
  border-radius: 0;
}

.product-image {
  border-radius: 8px;
  overflow: hidden;
}
</style>


<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useCheckoutStore } from '@/stores/checkout'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

interface OrderLine {
  productId: number
  productName: string
  thumbnailUrl: string | null
  color: string
  size: string
  unitPrice: number
  quantity: number
  lineTotal: number
}

interface CartLine extends OrderLine {
  id: number
  stock: number
  soldOut: boolean
}

interface ProductOption {
  id: number
  color: string
  size: string
  stock: number
  extraPrice: number
  soldOut: boolean
}

interface ProductDetail {
  id: number
  name: string
  thumbnailUrl: string | null
  finalPrice: number
  status: string
  options: ProductOption[]
}

interface OrderResult {
  id: number
  orderNumber: string
  status: string
  totalPrice: number
  receiverName: string
  phone: string
  address: string
  memo: string | null
  orderedAt: string
  items: OrderLine[]
}

interface UserInfo {
  nickname: string
  phone: string | null
  address: string | null
}

const route = useRoute()
const router = useRouter()
const checkout = useCheckoutStore()
const auth = useAuthStore()

const loading = ref(true)
const busy = ref(false)

const errorMessage = ref('')
const formError = ref('')
const profileNotice = ref('')

const orderItems = ref<OrderLine[]>([])
const orderResult = ref<OrderResult | null>(null)

const cartItemIds = ref<number[]>([])

const directItems = ref<{
  optionId: number
  quantity: number
}[]>([])

const receiverName = ref('')
const phone = ref('')
const address = ref('')
const memo = ref('')

const mode = computed(() =>
  String(route.query.mode ?? '')
)

const totalPrice = computed(() =>
  orderItems.value.reduce(
    (sum, item) => sum + item.lineTotal,
    0
  )
)

const totalQuantity = computed(() =>
  orderItems.value.reduce(
    (sum, item) => sum + item.quantity,
    0
  )
)

function money(value: number) {
  return `₩${value.toLocaleString('ko-KR')}`
}

function getError(error: unknown, fallback: string) {
  const message = isAxiosError(error)
    ? error.response?.data?.message
    : undefined

  return typeof message === 'string'
    ? message
    : fallback
}

function positiveInteger(value: number) {
  return Number.isSafeInteger(value) && value > 0
}

async function loadProfile() {
  try {
    const { data } = await http.get<UserInfo>(
      '/users/me'
    )

    phone.value = data.phone ?? ''
    address.value = data.address ?? ''
  } catch {
    profileNotice.value =
      '기존 배송 정보를 불러오지 못했습니다. 직접 입력해 주세요.'
  }
}

async function loadCartItems() {
  const rawIds = String(route.query.ids ?? '')

  const ids = [...new Set(
    rawIds.split(',').map(Number)
  )]

  if (
    !ids.length ||
    ids.length > 100 ||
    ids.some(id => !positiveInteger(id))
  ) {
    throw new Error('올바른 주문 상품을 선택해 주세요.')
  }

  const { data } = await http.get<{
    items: CartLine[]
  }>('/cart')

  const selected = data.items.filter(
    item => ids.includes(item.id)
  )

  if (selected.length !== ids.length) {
    throw new Error(
      '장바구니 상품 정보가 변경되었습니다.'
    )
  }

  if (
    selected.some(
      item =>
        item.soldOut ||
        item.stock < item.quantity ||
        item.quantity < 1 ||
        item.quantity > 99
    )
  ) {
    throw new Error(
      '품절 또는 재고 부족 상품이 포함되어 있습니다.'
    )
  }

  cartItemIds.value = ids
  directItems.value = []
  orderItems.value = selected
}

async function loadDirectItem() {
  const productId = Number(route.query.productId)
  const optionId = Number(route.query.optionId)
  const quantity = Number(route.query.quantity)

  if (
    !positiveInteger(productId) ||
    !positiveInteger(optionId) ||
    !positiveInteger(quantity) ||
    quantity > 99
  ) {
    throw new Error('올바르지 않은 구매 정보입니다.')
  }

  const { data } = await http.get<ProductDetail>(
    `/products/${productId}`
  )

  const option = data.options.find(
    item => item.id === optionId
  )

  if (
    !option ||
    option.soldOut ||
    option.stock < quantity ||
    data.status !== 'ON_SALE'
  ) {
    throw new Error(
      '현재 구매할 수 없는 상품입니다.'
    )
  }

  const unitPrice =
    data.finalPrice + option.extraPrice

  cartItemIds.value = []

  directItems.value = [{
    optionId,
    quantity,
  }]

  orderItems.value = [{
    productId: data.id,
    productName: data.name,
    thumbnailUrl: data.thumbnailUrl,
    color: option.color,
    size: option.size,
    unitPrice,
    quantity,
    lineTotal: unitPrice * quantity,
  }]
}

async function initialize() {
  loading.value = true
  errorMessage.value = ''
  formError.value = ''
  orderItems.value = []

  try {
    if (route.name === 'order-complete') {
      const id = Number(route.params.id)

      if (!Number.isSafeInteger(id) || id <= 0) {
        throw new Error('잘못된 주문번호입니다.')
      }

      const { data } = await http.get<OrderResult>(
        `/orders/${id}`
      )

      orderResult.value = data
      return
    }

    const saved = checkout.draft
    checkout.clearDraft()

    if (mode.value === 'cart') {
      await loadCartItems()
    } else if (mode.value === 'direct') {
      await loadDirectItem()
    } else {
      throw new Error(
        '주문할 상품을 먼저 선택해 주세요.'
      )
    }

    if (saved && saved.ownerId === auth.user?.id) {
      receiverName.value = saved.receiverName
      phone.value = saved.phone
      address.value = saved.address
      memo.value = saved.memo
    } else {
      await loadProfile()
    }
  } catch (error) {
    errorMessage.value = getError(
      error,
      error instanceof Error
        ? error.message
        : '주문 정보를 불러오지 못했습니다.'
    )
  } finally {
    loading.value = false
  }
}


async function placeOrder() {
  if (
    busy.value ||
    loading.value ||
    errorMessage.value ||
    !orderItems.value.length
  ) return

  formError.value = ''

  const name = receiverName.value.trim()
  const contact = phone.value.trim()
  const destination = address.value.trim()
  const deliveryMemo = memo.value.trim()

  if (!name || name.length > 20) {
    formError.value =
      '수령인 이름을 1~20자로 입력해 주세요.'
    return
  }

  if (!/^01[0-9]-?\d{3,4}-?\d{4}$/.test(contact)) {
    formError.value =
      '올바른 휴대전화 번호를 입력해 주세요.'
    return
  }

  if (!destination || destination.length > 200) {
    formError.value =
      '배송지 주소를 1~200자로 입력해 주세요.'
    return
  }

  if (deliveryMemo.length > 100) {
    formError.value =
      '배송 요청사항은 100자까지 입력 가능합니다.'
    return
  }

    if (!auth.user) return

  checkout.setDraft({
    ownerId: auth.user.id,
    cartItemIds: [...cartItemIds.value],
    directItems: directItems.value.map(item => ({ ...item })),
    receiverName: name,
    phone: contact,
    address: destination,
    memo: deliveryMemo,
    items: orderItems.value.map(item => ({ ...item })),
    totalPrice: totalPrice.value,
  })

  await router.push('/payment')
}

onMounted(initialize)
</script>

<template>
  <main class="checkout-page">

    <div class="system-header">
      <span>CoDI* / PURCHASE SYSTEM</span>
      <span>TRANSACTION INTERFACE / 005</span>
    </div>

    <nav class="breadcrumb">
      <RouterLink to="/">HOME</RouterLink>
      <span>/</span>
      <RouterLink to="/cart">CART</RouterLink>
      <span>/</span>
      <span>CHECKOUT</span>
    </nav>

    <section class="page-heading">
      <span class="eyebrow">
        MODULE 05 / TRANSACTION
      </span>

      <h1>
        {{ orderResult ? 'COMPLETE.' : 'CHECKOUT.' }}
      </h1>

      <p>
        {{
          orderResult
            ? '주문이 정상적으로 접수되었습니다.'
            : '배송 정보와 주문 상품을 확인해 주세요.'
        }}
      </p>
    </section>

    <div class="progress-track">

      <span>01 / CART</span>

      <span :class="{ active: !orderResult }">
        02 / CHECKOUT
      </span>

      <span :class="{ active: orderResult }">
        03 / COMPLETE
      </span>

    </div>

    <!-- 로딩 -->
    <div v-if="loading" class="state-panel">
      RETRIEVING ORDER DATA...
    </div>

    <!-- 주문 완료 -->
    <section
      v-else-if="orderResult"
      class="complete-section"
    >

      <div class="complete-hero">

        <svg
          viewBox="0 0 180 180"
          class="complete-graphic"
          fill="none"
        >
          <circle
            cx="90" cy="90" r="75"
            stroke="currentColor"
            stroke-width=".6"
          />

          <circle
            cx="90" cy="90" r="58"
            stroke="currentColor"
            stroke-width=".6"
            stroke-dasharray="3 5"
          />

          <path
            d="M90 15L165 90L90 165L15 90Z"
            stroke="currentColor"
            stroke-width=".6"
          />

          <path
            d="M90 0V180M0 90H180"
            stroke="currentColor"
            stroke-width=".4"
          />

          <path
            d="M61 90L81 110L121 68"
            stroke="currentColor"
            stroke-width="2"
          />
        </svg>

        <span class="eyebrow">
          TRANSACTION / CONFIRMED
        </span>

        <h2>ORDER CONFIRMED.</h2>

        <p>CoDI를 이용해 주셔서 감사합니다.</p>

        <div class="order-number">
          <span>ORDER NUMBER</span>
          <strong>{{ orderResult.orderNumber }}</strong>
        </div>

      </div>

      <div class="complete-information">

        <section class="information-block">

          <span class="eyebrow">
            01 / ORDER INFORMATION
          </span>

          <h3>ORDER DETAILS.</h3>

          <div
            v-for="(item, index) in orderResult.items"
            :key="index"
            class="order-item"
          >

            <div class="item-image">
              <img
                v-if="item.thumbnailUrl"
                :src="item.thumbnailUrl"
                :alt="item.productName"
              />

              <span v-else>NO IMAGE</span>
            </div>

            <div class="item-info">
              <strong>{{ item.productName }}</strong>

              <p>
                {{ item.color }} /
                {{ item.size }} /
                QTY {{ item.quantity }}
              </p>
            </div>

            <span>{{ money(item.lineTotal) }}</span>

          </div>

          <div class="confirmed-total">
            <span>TOTAL</span>
            <strong>
              {{ money(orderResult.totalPrice) }}
            </strong>
          </div>

        </section>

        <section class="information-block">

          <span class="eyebrow">
            02 / DESTINATION
          </span>

          <h3>DELIVERY.</h3>

          <div class="info-row">
            <span>수령인</span>
            <strong>{{ orderResult.receiverName }}</strong>
          </div>

          <div class="info-row">
            <span>연락처</span>
            <strong>{{ orderResult.phone }}</strong>
          </div>

          <div class="info-row">
            <span>배송지</span>
            <strong>{{ orderResult.address }}</strong>
          </div>

          <div class="info-row">
            <span>배송 요청사항</span>
            <strong>{{ orderResult.memo || '—' }}</strong>
          </div>

        </section>

      </div>

      <div class="complete-buttons">

        <RouterLink
          to="/mypage?tab=orders"
          class="dark-link"
        >
          MY PAGE ↗
        </RouterLink>

        <RouterLink
          to="/products"
          class="light-link"
        >
          CONTINUE SHOPPING
        </RouterLink>

      </div>

    </section>

    <!-- 조회 실패 -->
    <div
      v-else-if="errorMessage"
      class="state-panel"
    >
      <h2>ORDER NOT AVAILABLE.</h2>

      <p>{{ errorMessage }}</p>

      <RouterLink
        :to="mode === 'cart' ? '/cart' : '/products'"
        class="light-link"
      >
        RETURN ↗
      </RouterLink>
    </div>

    <!-- 주문서 -->
    <form
      v-else
      class="checkout-layout"
      @submit.prevent="placeOrder"
    >

      <div class="checkout-content">

        <section class="information-block">

          <div class="section-label">
            <span>01 / DELIVERY INFORMATION</span>
            <span>REQUIRED</span>
          </div>

          <h2>DESTINATION.</h2>

          <p
            v-if="profileNotice"
            class="notice"
          >
            {{ profileNotice }}
          </p>

          <fieldset :disabled="busy">

            <label class="form-field">
              <span>RECEIVER NAME / 수령인 *</span>

              <input
                v-model="receiverName"
                placeholder="수령인 이름"
                maxlength="20"
                autocomplete="name"
                required
              />
            </label>

            <label class="form-field">
              <span>CONTACT NUMBER / 연락처 *</span>

              <input
                v-model="phone"
                type="tel"
                placeholder="010-0000-0000"
                maxlength="13"
                autocomplete="tel"
                required
              />
            </label>

            <label class="form-field">
              <span>SHIPPING ADDRESS / 배송지 *</span>

              <textarea
                v-model="address"
                rows="3"
                maxlength="200"
                placeholder="도로명 주소 및 상세 주소"
                autocomplete="street-address"
                required
              ></textarea>
            </label>

            <label class="form-field">
              <span>DELIVERY MESSAGE / 배송 요청사항</span>

              <textarea
                v-model="memo"
                rows="3"
                maxlength="100"
                placeholder="배송 요청사항을 입력해 주세요."
              ></textarea>

              <small>{{ memo.length }} / 100</small>
            </label>

          </fieldset>

        </section>

        <section class="information-block">

          <div class="section-label">
            <span>02 / ORDER OBJECTS</span>
            <span>{{ orderItems.length }} OBJECTS</span>
          </div>

          <h2>SELECTED ITEMS.</h2>

          <article
            v-for="(item, index) in orderItems"
            :key="index"
            class="order-item"
          >

            <RouterLink
              :to="`/products/${item.productId}`"
              class="item-image"
            >
              <img
                v-if="item.thumbnailUrl"
                :src="item.thumbnailUrl"
                :alt="item.productName"
              />

              <span v-else>NO IMAGE</span>
            </RouterLink>

            <div class="item-info">

              <span class="eyebrow">
                OBJECT /
                {{ String(item.productId).padStart(6, '0') }}
              </span>

              <strong>{{ item.productName }}</strong>

              <p>
                {{ item.color }} /
                {{ item.size }}
              </p>

              <p>
                {{ money(item.unitPrice) }} /
                QTY {{ item.quantity }}
              </p>

            </div>

            <span class="item-total">
              {{ money(item.lineTotal) }}
            </span>

          </article>

        </section>

      </div>

      <!-- 주문 요약 -->
      <aside class="order-summary">

        <div class="summary-label">
          <span>03 / TRANSACTION</span>
          <span>CoDI*</span>
        </div>

        <h2>SUMMARY.</h2>

        <div class="summary-row">
          <span>구매 방식</span>

          <strong>
            {{
              mode === 'cart'
                ? '장바구니 주문'
                : '바로 구매'
            }}
          </strong>
        </div>

        <div class="summary-row">
          <span>상품 종류</span>
          <strong>{{ orderItems.length }}종</strong>
        </div>

        <div class="summary-row">
          <span>총 수량</span>
          <strong>{{ totalQuantity }}개</strong>
        </div>

        <div class="summary-row">
          <span>상품 금액</span>
          <strong>{{ money(totalPrice) }}</strong>
        </div>

        <div class="summary-total">
          <span>TOTAL / KRW</span>
          <strong>{{ money(totalPrice) }}</strong>
        </div>

        <p
          v-if="formError"
          class="form-error"
          role="alert"
        >
          {{ formError }}
        </p>

        <button
          type="submit"
          class="submit-button"
          :disabled="busy || !orderItems.length"
        >
          {{
            busy
              ? 'PROCESSING...'
              : 'PLACE ORDER ↗'
          }}
        </button>

        <p class="summary-notice">
          주문 전 상품 옵션과 배송 정보를 확인해 주세요.
          최종 금액 및 재고는 서버에서 확인됩니다.
        </p>

        <RouterLink
          v-if="!busy"
          :to="mode === 'cart' ? '/cart' : '/products'"
          class="return-link"
        >
          [ RETURN ]
        </RouterLink>

        <div class="summary-graphic">
          <svg viewBox="0 0 240 80" fill="none">
            <path
              d="M0 40H240M120 0V80"
              stroke="currentColor"
              stroke-width=".5"
            />

            <circle
              cx="120" cy="40" r="34"
              stroke="currentColor"
              stroke-width=".5"
            />

            <circle
              cx="120" cy="40" r="24"
              stroke="currentColor"
              stroke-width=".5"
            />

            <path
              d="M120 6L154 40L120 74L86 40Z"
              stroke="currentColor"
              stroke-width=".5"
            />
          </svg>

          <span>TRANSACTION SYSTEM / 005</span>
        </div>

      </aside>

    </form>

  </main>
</template>

<style scoped>
.checkout-page {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;
  --muted: #626871;

  max-width: 1440px;
  min-height: 650px;
  margin: 0 auto;
  padding: 36px 40px 80px;
  background: var(--base);
  color: var(--ink);
  box-sizing: border-box;
}

a {
  color: inherit;
  text-decoration: none;
}

button,
input,
textarea {
  font-family: inherit;
  border-radius: 0;
  box-sizing: border-box;
}

button {
  cursor: pointer;
}

button:disabled {
  opacity: .4;
  cursor: not-allowed;
}

.system-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: 1px;
}

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  padding: 24px 0;
  font-size: 10px;
  color: var(--muted);
}

.breadcrumb a:hover {
  text-decoration: underline;
}

.eyebrow {
  font-size: 10px;
  letter-spacing: 1px;
  color: var(--muted);
}

.page-heading {
  padding: 20px 0 30px;
}

.page-heading h1 {
  margin: 12px 0;
  font-size: clamp(42px, 7vw, 92px);
  font-weight: 400;
  letter-spacing: -4px;
  line-height: 1;
}

.page-heading p {
  margin: 18px 0 0;
  font-size: 13px;
  color: var(--muted);
}

.progress-track {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border: 1px solid var(--line);
  margin-bottom: 36px;
}

.progress-track span {
  padding: 16px 8px;
  text-align: center;
  color: var(--muted);
  font-size: 10px;
  letter-spacing: .6px;
}

.progress-track span + span {
  border-left: 1px solid var(--line);
}

.progress-track span.active {
  background: var(--dark);
  color: var(--base);
}

.checkout-layout {
  display: grid;
  grid-template-columns:
    minmax(0, 1fr)
    minmax(280px, 350px);
  gap: 40px;
  align-items: start;
}

.checkout-content {
  min-width: 0;
}

.information-block {
  border: 1px solid var(--line);
  padding: 28px;
  margin-bottom: 20px;
  min-width: 0;
}

.section-label {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .7px;
}

.information-block h2,
.information-block h3 {
  margin: 24px 0;
  font-size: 30px;
  font-weight: 400;
  letter-spacing: -1px;
}

fieldset {
  padding: 0;
  margin: 0;
  border: 0;
  min-width: 0;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 22px;
}

.form-field > span {
  font-size: 11px;
  letter-spacing: .4px;
}

.form-field input,
.form-field textarea {
  width: 100%;
  padding: 15px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink);
  font-size: 14px;
  outline: none;
}

.form-field input:focus,
.form-field textarea:focus {
  border-color: var(--ink);
  background: #fff;
}

.form-field textarea {
  resize: vertical;
  line-height: 1.7;
}

.form-field small {
  text-align: right;
  color: var(--muted);
  font-size: 10px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  cursor: pointer;
}

.checkbox-label input {
  width: 16px;
  height: 16px;
  accent-color: var(--dark);
}

.order-item {
  display: grid;
  grid-template-columns:
    90px
    minmax(0, 1fr)
    auto;
  gap: 18px;
  align-items: center;
  padding: 20px 0;
  border-bottom: 1px solid var(--line);
}

.order-item:last-child {
  border-bottom: 0;
}

.item-image {
  display: grid;
  place-items: center;
  width: 100%;
  aspect-ratio: 3 / 4;
  background: var(--panel);
  overflow: hidden;
  color: var(--muted);
  font-size: 9px;
}

.item-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.item-info {
  min-width: 0;
}

.item-info strong {
  display: block;
  margin: 8px 0;
  font-size: 16px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.item-info p {
  margin: 6px 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.6;
}

.item-total {
  font-size: 15px;
}

.order-summary {
  position: sticky;
  top: 24px;
  padding: 28px;
  background: var(--dark);
  color: var(--base);
}

.summary-label {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 16px;
  border-bottom: 1px solid #626871;
  color: #A9ADB4;
  font-size: 10px;
}

.order-summary h2 {
  margin: 24px 0 30px;
  font-size: 34px;
  font-weight: 400;
  letter-spacing: -1.5px;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  font-size: 12px;
}

.summary-row span {
  color: #A9ADB4;
}

.summary-row strong {
  font-weight: 400;
}

.summary-total {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 16px;
  padding: 24px 0;
  border-top: 1px solid #626871;
}

.summary-total span {
  color: #A9ADB4;
  font-size: 10px;
  letter-spacing: 1px;
}

.summary-total strong {
  font-size: 34px;
  font-weight: 400;
  letter-spacing: -1px;
  overflow-wrap: anywhere;
}

.submit-button {
  width: 100%;
  min-height: 54px;
  border: 1px solid var(--panel);
  background: var(--panel);
  color: var(--ink);
  font-size: 12px;
  letter-spacing: 1px;
}

.submit-button:hover:not(:disabled) {
  background: #fff;
}

.summary-notice {
  color: #A9ADB4;
  font-size: 11px;
  line-height: 1.8;
  margin: 16px 0;
}

.return-link {
  display: block;
  padding: 16px 0;
  border-top: 1px solid #626871;
  text-align: center;
  font-size: 10px;
  letter-spacing: .6px;
}

.summary-graphic {
  margin-top: 20px;
  color: #858B94;
  text-align: center;
}

.summary-graphic svg {
  width: 100%;
}

.summary-graphic span {
  font-size: 8px;
  letter-spacing: .7px;
}

.form-error {
  padding: 14px;
  margin-bottom: 14px;
  border: 1px solid #E5A6A6;
  color: #FFD1D1;
  font-size: 12px;
  line-height: 1.7;
}

.notice {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.7;
}

.state-panel {
  padding: 80px 20px;
  border: 1px solid var(--line);
  text-align: center;
  font-size: 12px;
}

.state-panel h2 {
  font-size: 30px;
  font-weight: 400;
}

.state-panel p {
  color: var(--muted);
  margin: 20px 0;
}

.complete-hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 20px;
  background: var(--dark);
  color: var(--base);
  text-align: center;
}

.complete-graphic {
  width: 150px;
  height: 150px;
  margin-bottom: 24px;
  color: var(--panel);
}

.complete-hero .eyebrow {
  color: #A9ADB4;
}

.complete-hero h2 {
  margin: 20px 0 8px;
  font-size: clamp(28px, 5vw, 54px);
  font-weight: 400;
  letter-spacing: -2px;
}

.complete-hero p {
  color: #A9ADB4;
  font-size: 13px;
}

.order-number {
  display: flex;
  flex-direction: column;
  gap: 12px;
  width: min(100%, 400px);
  padding: 24px 0 0;
  margin-top: 24px;
  border-top: 1px solid #626871;
}

.order-number span {
  font-size: 10px;
  color: #A9ADB4;
  letter-spacing: 1px;
}

.order-number strong {
  font-size: 22px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.complete-information {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-top: 20px;
}

.confirmed-total {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  font-size: 14px;
}

.confirmed-total strong {
  font-size: 22px;
  font-weight: 400;
}

.info-row {
  display: grid;
  grid-template-columns: 100px minmax(0, 1fr);
  gap: 12px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
  line-height: 1.7;
}

.info-row span {
  color: var(--muted);
}

.info-row strong {
  font-weight: 400;
  overflow-wrap: anywhere;
}

.complete-buttons {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 20px;
}

.dark-link,
.light-link {
  display: inline-block;
  padding: 18px 28px;
  border: 1px solid var(--line);
  font-size: 11px;
  letter-spacing: .8px;
  text-align: center;
}

.dark-link {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.light-link {
  background: var(--panel);
  color: var(--ink);
}

@media (max-width: 1000px) {
  .checkout-page {
    padding: 24px;
  }

  .checkout-layout {
    gap: 20px;
    grid-template-columns: minmax(0, 1fr) 280px;
  }

  .information-block,
  .order-summary {
    padding: 20px;
  }
}

@media (max-width: 800px) {
  .checkout-layout,
  .complete-information {
    grid-template-columns: 1fr;
  }

  .order-summary {
    position: static;
  }
}

@media (max-width: 480px) {
  .checkout-page {
    padding: 20px 16px 50px;
  }

  .system-header {
    font-size: 8px;
  }

  .progress-track span {
    font-size: 8px;
  }

  .information-block {
    padding: 16px;
  }

  .order-item {
    grid-template-columns: 65px minmax(0, 1fr);
    gap: 12px;
  }

  .order-item > span:last-child {
    grid-column: 2;
  }

  .page-heading h1 {
    letter-spacing: -2px;
  }
}
@media (min-width: 1025px) {
  .checkout-page {
    box-sizing: border-box;
    width: calc(100% - 48px);
    max-width: 960px;
    margin: 48px auto 64px;
    padding: 26px;
  }
}
/* LIQUID SILVER — WIDTH ALIGNMENT */

@media (min-width: 1025px) {
  .checkout-page {
    box-sizing: border-box;
    width: calc(100% - 48px) !important;
    max-width: 960px !important;
    margin: 48px auto 64px !important;
    padding: 26px !important;
  }
}
</style>


<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

interface CartItem {
  id: number
  productId: number
  productName: string
  thumbnailUrl: string | null
  color: string
  size: string
  unitPrice: number
  quantity: number
  lineTotal: number
  stock: number
  soldOut: boolean
  outfitId: number | null
}

interface CartResponse {
  items: CartItem[]
  totalPrice: number
  soldOutCount: number
}

const router = useRouter()

const items = ref<CartItem[]>([])
const selectedIds = ref<number[]>([])

const loading = ref(false)
const busy = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const colorLabels: Record<string, string> = {
  BLACK: '블랙',
  WHITE: '화이트',
  GRAY: '그레이',
  NAVY: '네이비',
  BLUE: '블루',
  SKYBLUE: '스카이블루',
  BEIGE: '베이지',
  BROWN: '브라운',
  KHAKI: '카키',
  GREEN: '그린',
  RED: '레드',
  PINK: '핑크',
  YELLOW: '옐로',
  PURPLE: '퍼플',
  ORANGE: '오렌지',
  IVORY: '아이보리',
}

function isAvailable(item: CartItem) {
  return (
    !item.soldOut &&
    item.stock >= item.quantity &&
    item.quantity <= 99 &&
    item.quantity >= 1
  )
}

const availableItems = computed(() =>
  items.value.filter(isAvailable)
)

const unavailableCount = computed(() =>
  items.value.filter(item => !isAvailable(item)).length
)

const selectedItems = computed(() =>
  availableItems.value.filter(
    item => selectedIds.value.includes(item.id)
  )
)

const selectedQuantity = computed(() =>
  selectedItems.value.reduce(
    (sum, item) => sum + item.quantity,
    0
  )
)

const selectedTotal = computed(() =>
  selectedItems.value.reduce(
    (sum, item) => sum + item.lineTotal,
    0
  )
)

const allSelected = computed(() =>
  availableItems.value.length > 0 &&
  availableItems.value.every(
    item => selectedIds.value.includes(item.id)
  )
)

const partiallySelected = computed(() =>
  selectedItems.value.length > 0 &&
  !allSelected.value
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

function applyCart(
  data: CartResponse,
  selectAll = false
) {
  items.value = data.items

  const availableIds = data.items
    .filter(isAvailable)
    .map(item => item.id)

  if (selectAll) {
    selectedIds.value = availableIds
  } else {
    selectedIds.value = selectedIds.value.filter(
      id => availableIds.includes(id)
    )
  }
}

async function fetchCart() {
  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const { data } = await http.get<CartResponse>(
      '/cart'
    )

    applyCart(data, true)
  } catch (error) {
    errorMessage.value = getError(
      error,
      '장바구니를 불러오지 못했습니다.'
    )
  } finally {
    loading.value = false
  }
}

function toggleAll() {
  if (busy.value) return

  selectedIds.value = allSelected.value
    ? []
    : availableItems.value.map(item => item.id)
}

function toggleItem(item: CartItem) {
  if (!isAvailable(item) || busy.value) return

  if (selectedIds.value.includes(item.id)) {
    selectedIds.value = selectedIds.value.filter(
      id => id !== item.id
    )
  } else {
    selectedIds.value = [
      ...selectedIds.value,
      item.id,
    ]
  }
}

async function updateQuantity(
  item: CartItem,
  amount: number
) {
  if (busy.value || item.soldOut) return

  const nextQuantity = item.quantity + amount

  if (
    nextQuantity < 1 ||
    nextQuantity > 99 ||
    nextQuantity > item.stock
  ) return

  busy.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const { data } = await http.patch<CartResponse>(
      `/cart/items/${item.id}`,
      {
        quantity: nextQuantity,
      }
    )

    applyCart(data)
  } catch (error) {
    errorMessage.value = getError(
      error,
      '수량을 변경하지 못했습니다.'
    )
  } finally {
    busy.value = false
  }
}

async function removeItem(item: CartItem) {
  if (busy.value) return

  const confirmed = window.confirm(
    '해당 상품을 장바구니에서 삭제하시겠습니까?'
  )

  if (!confirmed) return

  busy.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const { data } = await http.delete<CartResponse>(
      `/cart/items/${item.id}`
    )

    applyCart(data)

    successMessage.value = '상품이 삭제되었습니다.'
  } catch (error) {
    errorMessage.value = getError(
      error,
      '상품을 삭제하지 못했습니다.'
    )
  } finally {
    busy.value = false
  }
}

async function removeSelected() {
  if (busy.value || !selectedIds.value.length) return

  const ids = [...selectedIds.value]

  const confirmed = window.confirm(
    `선택한 ${ids.length}개 상품을 삭제하시겠습니까?`
  )

  if (!confirmed) return

  busy.value = true
  errorMessage.value = ''
  successMessage.value = ''

  let removed = 0

  try {
    for (const id of ids) {
      const { data } = await http.delete<CartResponse>(
        `/cart/items/${id}`
      )

      applyCart(data)
      removed++
    }

    successMessage.value =
      `${removed}개 상품이 삭제되었습니다.`
  } catch (error) {
    errorMessage.value = getError(
      error,
      '일부 상품을 삭제하지 못했습니다.'
    )

    if (removed > 0) {
      successMessage.value =
        `${removed}개 상품이 삭제되었습니다.`
    }
  } finally {
    busy.value = false
  }
}

function goCheckout() {
  if (
    busy.value ||
    !selectedItems.value.length
  ) return

  if (selectedItems.value.length > 100) {
    errorMessage.value =
      '한 번에 최대 100개 상품을 주문할 수 있습니다.'
    return
  }

  router.push({
    path: '/checkout',
    query: {
      mode: 'cart',
      ids: selectedItems.value
        .map(item => item.id)
        .join(','),
    },
  })
}

onMounted(fetchCart)
</script>

<template>
  <main class="cart-page">

    <div class="system-header">
      <span>CoDI* / PURCHASE SYSTEM</span>
      <span>CART INTERFACE / 004</span>
    </div>

    <nav class="breadcrumb">
      <RouterLink to="/">HOME</RouterLink>
      <span>/</span>
      <span>CART</span>
    </nav>

    <section class="page-heading">

      <div>
        <span class="eyebrow">
          MODULE 04 / SHOPPING BAG
        </span>

        <h1>CART.</h1>

        <p>선택한 상품과 주문 정보를 확인합니다.</p>
      </div>

      <div class="object-count">
        <span>OBJECTS</span>

        <strong>
          {{ String(items.length).padStart(2, '0') }}
        </strong>
      </div>

    </section>

    <div v-if="loading" class="state-panel">
      RETRIEVING CART DATA...
    </div>

    <template v-else>

      <div
        v-if="errorMessage"
        class="message error"
        role="alert"
      >
        <span>{{ errorMessage }}</span>

        <button
          :disabled="busy"
          @click="fetchCart"
        >
          REFRESH
        </button>
      </div>

      <div
        v-if="successMessage"
        class="message success"
        role="status"
      >
        {{ successMessage }}
      </div>

      <div
        v-if="!items.length && !errorMessage"
        class="empty-cart"
      >

        <svg
          viewBox="0 0 160 160"
          class="empty-graphic"
          fill="none"
        >
          <circle
            cx="80"
            cy="80"
            r="66"
            stroke="currentColor"
            stroke-width=".6"
          />

          <circle
            cx="80"
            cy="80"
            r="50"
            stroke="currentColor"
            stroke-width=".6"
            stroke-dasharray="3 5"
          />

          <rect
            x="39"
            y="39"
            width="82"
            height="82"
            stroke="currentColor"
            stroke-width=".6"
            transform="rotate(45 80 80)"
          />

          <path
            d="M55 65H105L112 115H48L55 65Z"
            stroke="currentColor"
          />

          <path
            d="M66 65V54C66 35 94 35 94 54V65"
            stroke="currentColor"
          />

          <path
            d="M80 0V160M0 80H160"
            stroke="currentColor"
            stroke-width=".4"
          />
        </svg>

        <span class="eyebrow">
          STATUS / EMPTY
        </span>

        <h2>NO OBJECTS.</h2>

        <p>장바구니에 담긴 상품이 없습니다.</p>

        <RouterLink
          to="/products"
          class="shop-button"
        >
          EXPLORE PRODUCTS ↗
        </RouterLink>

      </div>

      <div
        v-else-if="items.length"
        class="cart-layout"
      >

        <!-- 왼쪽 상품 목록 -->
        <section class="cart-items">

          <div class="list-heading">

            <span>01 / SELECTED OBJECTS</span>

            <span>
              {{ selectedItems.length }} /
              {{ items.length }}
            </span>

          </div>

          <div class="list-toolbar">

            <label class="select-all">

              <input
                type="checkbox"
                :checked="allSelected"
                :indeterminate="partiallySelected"
                :disabled="!availableItems.length || busy"
                @change="toggleAll"
              />

              <span>SELECT ALL</span>

            </label>

            <button
              class="text-button"
              :disabled="!selectedIds.length || busy"
              @click="removeSelected"
            >
              REMOVE SELECTED ×
            </button>

          </div>

          <article
            v-for="item in items"
            :key="item.id"
            class="cart-item"
            :class="{
              unavailable: !isAvailable(item)
            }"
          >

            <div class="item-check">

              <input
                type="checkbox"
                :checked="selectedIds.includes(item.id)"
                :disabled="!isAvailable(item) || busy"
                :aria-label="`${item.productName} 선택`"
                @change="toggleItem(item)"
              />

            </div>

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

              <div
                v-if="item.soldOut"
                class="sold-out-overlay"
              >
                SOLD OUT
              </div>

            </RouterLink>

            <div class="item-information">

              <div class="item-meta">

                <span>
                  OBJECT /
                  {{ String(item.productId).padStart(6, '0') }}
                </span>

                <span
                  v-if="item.outfitId !== null"
                  class="outfit-tag"
                >
                  OUTFIT / {{ item.outfitId }}
                </span>

              </div>

              <RouterLink
                :to="`/products/${item.productId}`"
                class="item-name"
              >
                {{ item.productName }}
              </RouterLink>

              <div class="item-options">

                <span>
                  {{ colorLabels[item.color] || item.color }}
                </span>

                <span>/</span>

                <span>{{ item.size }}</span>

              </div>

              <p class="unit-price">
                {{ money(item.unitPrice) }} / UNIT
              </p>

              <p
                v-if="item.soldOut"
                class="stock-warning"
              >
                현재 구매할 수 없는 상품입니다.
              </p>

              <p
                v-else-if="item.quantity > item.stock"
                class="stock-warning"
              >
                재고 부족 / 현재 재고 {{ item.stock }}개
              </p>

              <p
                v-else-if="item.quantity > 99"
                class="stock-warning"
              >
                주문 가능 수량은 최대 99개입니다.
              </p>

              <div class="item-bottom">

                <div class="quantity-control">

                  <button
                    aria-label="수량 감소"
                    :disabled="
                      busy ||
                      item.soldOut ||
                      item.quantity <= 1
                    "
                    @click="updateQuantity(item, -1)"
                  >
                    −
                  </button>

                  <span>
                    {{ String(item.quantity).padStart(2, '0') }}
                  </span>

                  <button
                    aria-label="수량 증가"
                    :disabled="
                      busy ||
                      item.soldOut ||
                      item.quantity >= item.stock ||
                      item.quantity >= 99
                    "
                    @click="updateQuantity(item, 1)"
                  >
                    +
                  </button>

                </div>

                <strong class="line-total">
                  {{ money(item.lineTotal) }}
                </strong>

              </div>

              <button
                class="remove-button"
                :disabled="busy"
                @click="removeItem(item)"
              >
                REMOVE ×
              </button>

            </div>

          </article>

          <div
            v-if="unavailableCount > 0"
            class="unavailable-notice"
          >

            <strong>
              UNAVAILABLE / {{ unavailableCount }}
            </strong>

            <p>
              품절 및 재고 부족 상품은 주문 대상에서 제외됩니다.
            </p>

          </div>

        </section>

        <!-- 오른쪽 주문 요약 -->
        <aside class="order-summary">

          <div class="summary-meta">
            <span>02 / ORDER SUMMARY</span>
            <span>CoDI*</span>
          </div>

          <h2>SUMMARY.</h2>

          <div class="summary-row">
            <span>선택 상품</span>
            <strong>{{ selectedItems.length }}종</strong>
          </div>

          <div class="summary-row">
            <span>총 수량</span>
            <strong>{{ selectedQuantity }}개</strong>
          </div>

          <div class="summary-row">
            <span>상품 금액</span>
            <strong>{{ money(selectedTotal) }}</strong>
          </div>

          <div class="summary-total">

            <span>TOTAL / KRW</span>

            <strong>{{ money(selectedTotal) }}</strong>

          </div>

          <!-- 다음 단계에서 주문 페이지 연결 -->
          <button
            class="checkout-button"
            :disabled="!selectedItems.length || busy"
            @click="goCheckout"
            >
            CHECKOUT ↗
          </button>

          <p class="summary-notice">
            최종 주문 금액과 재고는 주문 시 서버에서 확인됩니다.
          </p>

          <RouterLink
            to="/products"
            class="continue-link"
          >
            [ CONTINUE SHOPPING ]
          </RouterLink>

          <div class="summary-graphic">

            <svg
              viewBox="0 0 240 70"
              fill="none"
            >
              <path
                d="M0 35H240M120 0V70"
                stroke="currentColor"
                stroke-width=".5"
              />

              <circle
                cx="120"
                cy="35"
                r="30"
                stroke="currentColor"
                stroke-width=".5"
              />

              <circle
                cx="120"
                cy="35"
                r="21"
                stroke="currentColor"
                stroke-width=".5"
              />

              <path
                d="M120 5L150 35L120 65L90 35Z"
                stroke="currentColor"
                stroke-width=".5"
              />

              <path
                d="M10 25V45M230 25V45M30 30V40M210 30V40"
                stroke="currentColor"
                stroke-width=".5"
              />
            </svg>

            <span>TRANSACTION INTERFACE / 004</span>

          </div>

        </aside>

      </div>

    </template>

    <footer class="cart-footer">

      <RouterLink to="/products">
        [ PRODUCT INDEX ]
      </RouterLink>

      <RouterLink to="/">
        [ HOME ]
      </RouterLink>

    </footer>

  </main>
</template>

<style scoped>
.cart-page {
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

button {
  font-family: inherit;
  border-radius: 0;
  cursor: pointer;
}

button:disabled {
  opacity: .35;
  cursor: not-allowed;
}

.system-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: 1.2px;
}

.breadcrumb {
  display: flex;
  gap: 12px;
  padding: 24px 0;
  color: var(--muted);
  font-size: 10px;
  letter-spacing: .8px;
}

.breadcrumb a:hover {
  text-decoration: underline;
}

.page-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  padding: 20px 0 32px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 32px;
}

.eyebrow {
  color: var(--muted);
  font-size: 10px;
  letter-spacing: 1px;
}

.page-heading h1 {
  margin: 12px 0;
  font-size: clamp(48px, 7vw, 92px);
  font-weight: 400;
  line-height: .95;
  letter-spacing: -4px;
}

.page-heading p {
  margin: 16px 0 0;
  color: var(--muted);
  font-size: 13px;
}

.object-count {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.object-count span {
  font-size: 10px;
  letter-spacing: 1px;
  color: var(--muted);
}

.object-count strong {
  font-size: 42px;
  font-weight: 400;
  letter-spacing: -2px;
}

.cart-layout {
  display: grid;
  grid-template-columns:
    minmax(0, 1fr)
    minmax(280px, 350px);
  gap: 40px;
  align-items: start;
}

.cart-items {
  min-width: 0;
}

.list-heading {
  display: flex;
  justify-content: space-between;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .8px;
}

.list-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
}

.select-all {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 10px;
  letter-spacing: .5px;
  cursor: pointer;
}

input[type='checkbox'] {
  width: 16px;
  height: 16px;
  accent-color: var(--dark);
  cursor: pointer;
}

input[type='checkbox']:disabled {
  cursor: not-allowed;
}

.text-button {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
  letter-spacing: .4px;
}

.text-button:hover:not(:disabled) {
  color: var(--ink);
  text-decoration: underline;
}

.cart-item {
  display: grid;
  grid-template-columns:
    22px
    130px
    minmax(0, 1fr);
  gap: 20px;
  padding: 24px 0;
  border-bottom: 1px solid var(--line);
}

.item-check {
  padding-top: 3px;
}

.item-image {
  position: relative;
  display: grid;
  place-items: center;
  align-self: start;
  width: 100%;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  background: var(--panel);
  color: var(--muted);
  font-size: 9px;
}

.item-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  transition: transform .3s;
}

.item-image:hover img {
  transform: scale(1.04);
}

.sold-out-overlay {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgba(24, 27, 32, .65);
  color: #fff;
  font-size: 12px;
  letter-spacing: 1px;
}

.item-information {
  min-width: 0;
}

.item-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 9px;
  letter-spacing: .6px;
}

.outfit-tag {
  padding: 4px 6px;
  border: 1px solid var(--line);
}

.item-name {
  display: block;
  margin-bottom: 10px;
  font-size: 19px;
  font-weight: 400;
  line-height: 1.4;
  letter-spacing: -.5px;
  overflow-wrap: anywhere;
}

.item-name:hover {
  text-decoration: underline;
}

.item-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--muted);
  font-size: 12px;
}

.unit-price {
  margin: 10px 0 18px;
  color: var(--muted);
  font-size: 11px;
}

.item-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.quantity-control {
  display: flex;
  align-items: center;
  border: 1px solid var(--line);
}

.quantity-control button {
  width: 32px;
  height: 32px;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-size: 16px;
}

.quantity-control button:hover:not(:disabled) {
  background: var(--panel);
}

.quantity-control span {
  min-width: 35px;
  text-align: center;
  font-size: 12px;
}

.line-total {
  font-size: 18px;
  font-weight: 400;
  letter-spacing: -.5px;
}

.remove-button {
  padding: 0;
  margin-top: 18px;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 9px;
  letter-spacing: .6px;
}

.remove-button:hover:not(:disabled) {
  text-decoration: underline;
}

.stock-warning {
  margin: 10px 0;
  color: #A32C2C;
  font-size: 11px;
  line-height: 1.6;
}

.unavailable-notice {
  padding: 18px;
  margin-top: 20px;
  border: 1px solid var(--line);
  background: var(--panel);
}

.unavailable-notice strong {
  font-size: 10px;
  font-weight: 500;
  letter-spacing: .7px;
}

.unavailable-notice p {
  margin: 10px 0 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}

.order-summary {
  position: sticky;
  top: 24px;
  padding: 28px;
  background: var(--dark);
  color: var(--base);
  box-sizing: border-box;
}

.summary-meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 16px;
  border-bottom: 1px solid #626871;
  color: #A9ADB4;
  font-size: 9px;
  letter-spacing: .7px;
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
  font-size: clamp(26px, 3vw, 34px);
  font-weight: 400;
  letter-spacing: -1px;
  overflow-wrap: anywhere;
}

.checkout-button {
  width: 100%;
  min-height: 52px;
  padding: 12px;
  border: 1px solid var(--panel);
  background: var(--panel);
  color: var(--ink);
  font-size: 12px;
  letter-spacing: 1px;
}

.checkout-button:hover:not(:disabled) {
  background: #fff;
}

.summary-notice {
  margin: 14px 0;
  color: #A9ADB4;
  font-size: 10px;
  line-height: 1.8;
}

.continue-link {
  display: block;
  margin-top: 24px;
  padding: 16px 0;
  border-top: 1px solid #626871;
  text-align: center;
  font-size: 10px;
  letter-spacing: .5px;
}

.continue-link:hover {
  text-decoration: underline;
}

.summary-graphic {
  margin-top: 16px;
  color: #858B94;
  text-align: center;
}

.summary-graphic svg {
  width: 100%;
  height: auto;
}

.summary-graphic span {
  display: block;
  margin-top: 10px;
  font-size: 8px;
  letter-spacing: .8px;
}

.empty-cart {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 70px 20px;
  border: 1px solid var(--line);
  text-align: center;
}

.empty-graphic {
  width: 140px;
  height: 140px;
  margin-bottom: 28px;
  color: var(--muted);
}

.empty-cart h2 {
  margin: 16px 0;
  font-size: 42px;
  font-weight: 400;
  letter-spacing: -2px;
}

.empty-cart p {
  color: var(--muted);
  font-size: 13px;
}

.shop-button {
  display: inline-block;
  margin-top: 24px;
  padding: 16px 30px;
  background: var(--dark);
  color: var(--base);
  font-size: 11px;
  letter-spacing: 1px;
}

.state-panel {
  padding: 100px 20px;
  border: 1px solid var(--line);
  text-align: center;
  color: var(--muted);
  font-size: 12px;
  letter-spacing: .8px;
}

.message {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px;
  margin-bottom: 20px;
  border: 1px solid var(--line);
  font-size: 12px;
  line-height: 1.7;
}

.message.error {
  border-color: #A32C2C;
  color: #A32C2C;
}

.message.success {
  background: var(--panel);
}

.message button {
  padding: 8px 12px;
  border: 1px solid currentColor;
  background: transparent;
  color: inherit;
  font-size: 10px;
}

.cart-footer {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 48px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .7px;
}

.cart-footer a:hover {
  text-decoration: underline;
}

@media (max-width: 1100px) {
  .cart-page {
    padding: 30px 24px 60px;
  }

  .cart-layout {
    grid-template-columns:
      minmax(0, 1fr)
      280px;
    gap: 24px;
  }

  .cart-item {
    grid-template-columns:
      18px
      100px
      minmax(0, 1fr);
    gap: 12px;
  }

  .order-summary {
    padding: 20px;
  }
}

@media (max-width: 800px) {
  .cart-layout {
    grid-template-columns: 1fr;
  }

  .order-summary {
    position: static;
  }
}

@media (max-width: 480px) {
  .cart-page {
    padding: 20px 16px 50px;
  }

  .system-header {
    font-size: 8px;
  }

  .page-heading h1 {
    font-size: 56px;
  }

  .cart-item {
    grid-template-columns:
      16px
      76px
      minmax(0, 1fr);
    gap: 10px;
  }

  .item-name {
    font-size: 15px;
  }

  .line-total {
    font-size: 15px;
  }

  .quantity-control button {
    width: 26px;
  }

  .quantity-control span {
    min-width: 28px;
  }
}
/* Compact cart layout */
@media (min-width: 1025px) {
  .cart-page {
    width: calc(100% - 48px);
    max-width: 960px;
    margin-left: auto;
    margin-right: auto;
    padding-left: 26px;
    padding-right: 26px;
    box-sizing: border-box;
  }
}
</style>

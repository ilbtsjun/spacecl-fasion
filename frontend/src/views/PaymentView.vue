
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter, onBeforeRouteLeave } from 'vue-router'
import { useCheckoutStore } from '@/stores/checkout'
import { http } from '@/api/http'
import { isAxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const checkout = useCheckoutStore()

const auth = useAuthStore()

const draft = computed(() =>
  checkout.draft?.ownerId === auth.user?.id
    ? checkout.draft
    : null
)

const busy = ref(false)
const uncertain = ref(false)
const errorMessage = ref('')
const completedId = ref<number | null>(null)

onBeforeRouteLeave(() => !busy.value)

async function pay() {
  const data = draft.value

  if (
    !data ||
    busy.value ||
    uncertain.value ||
    completedId.value !== null
  ) return

  if (!window.confirm(
    '시연용 주문을 등록하시겠습니까? 실제 결제는 발생하지 않습니다.'
  )) return

  busy.value = true
  errorMessage.value = ''

  try {
    const result = await http.post<{ id: number }>('/orders', {
      receiverName: data.receiverName,
      phone: data.phone,
      address: data.address,
      memo: data.memo || null,
      expectedTotal: data.totalPrice,
      ...(data.cartItemIds.length
        ? { cartItemIds: data.cartItemIds }
        : { items: data.directItems }),
    })

    completedId.value = result.data.id
    checkout.clearDraft()

  } catch (error) {
    const status = isAxiosError(error)
      ? error.response?.status
      : undefined

    uncertain.value = !status || status >= 500

    const message = isAxiosError(error)
      ? error.response?.data?.message
      : undefined

    errorMessage.value = uncertain.value
      ? '주문 내역을 확인한 후 다시 진행해 주세요.'
      : typeof message === 'string'
        ? message
        : '주문 등록에 실패했습니다.'

  } finally {
    busy.value = false
  }

  if (completedId.value !== null) {
    await router.replace(
      `/order-complete/${completedId.value}`
    )
  }
}

const methods = [
  {
    id: 'card',
    name: '신용카드 / 체크카드',
    label: 'CREDIT / DEBIT CARD',
    number: '01',
  },
  {
    id: 'easy',
    name: '간편결제',
    label: 'QUICK PAYMENT',
    number: '02',
  },
  {
    id: 'bank',
    name: '계좌이체',
    label: 'BANK TRANSFER',
    number: '03',
  },
]

const selectedMethod = ref('card')

const methodName = computed(() =>
  methods.find(
    method => method.id === selectedMethod.value
  )?.name ?? ''
)

const totalQuantity = computed(() =>
  draft.value?.items.reduce(
    (sum, item) => sum + item.quantity,
    0
  ) ?? 0
)

function money(value: number) {
  return `₩${value.toLocaleString('ko-KR')}`
}

function goBack() {
  router.back()
}

onMounted(() => {
  window.scrollTo({ top: 0 })
})
</script>

<template>
  <main class="payment-page">

    <div class="system-header">
      <span>CoDI* / PURCHASE SYSTEM</span>
      <span>TRANSACTION INTERFACE / 006</span>
    </div>

    <nav class="breadcrumb">
      <RouterLink to="/">HOME</RouterLink>
      <span>/</span>
      <RouterLink to="/cart">CART</RouterLink>
      <span>/</span>
      <span>PAYMENT</span>
    </nav>

    <section class="page-heading">
      <span class="eyebrow">
        MODULE 06 / PAYMENT
      </span>

      <h1>PAYMENT.</h1>

      <p>결제 수단과 최종 구매 정보를 확인합니다.</p>
    </section>

    <div class="progress-track">
      <span>01 / CART</span>
      <span>02 / CHECKOUT</span>
      <span class="active">03 / PAYMENT</span>
    </div>

    <!-- 결제 정보가 없는 경우 -->
    <section v-if="!draft" class="empty-state">

      <span class="eyebrow">
        STATUS / NO TRANSACTION
      </span>

      <h2>NO PAYMENT DATA.</h2>

      <p>
        결제 정보가 없습니다.
        상품을 다시 선택해 주세요.
      </p>

      <RouterLink
        to="/cart"
        class="dark-link"
      >
        RETURN TO CART ↗
      </RouterLink>

    </section>

    <div v-else class="payment-layout">

      <div class="payment-content">

        <!-- 결제 수단 -->
        <section class="information-block">

          <div class="section-label">
            <span>01 / PAYMENT METHOD</span>
            <span>SELECT ONE</span>
          </div>

          <h2>SELECT METHOD.</h2>

          <div class="method-list">

            <label
              v-for="method in methods"
              :key="method.id"
              class="method-card"
              :class="{
                selected: selectedMethod === method.id
              }"
            >

              <input
                v-model="selectedMethod"
                type="radio"
                name="payment-method"
                :value="method.id"
              />

              <div class="method-icon">

                <svg
                  v-if="method.id === 'card'"
                  viewBox="0 0 40 40"
                  fill="none"
                >
                  <rect
                    x="3" y="9"
                    width="34" height="23"
                    stroke="currentColor"
                  />

                  <path
                    d="M3 16H37M8 25H17"
                    stroke="currentColor"
                  />
                </svg>

                <svg
                  v-else-if="method.id === 'easy'"
                  viewBox="0 0 40 40"
                  fill="none"
                >
                  <rect
                    x="10" y="3"
                    width="20" height="34"
                    stroke="currentColor"
                  />

                  <path
                    d="M10 9H30M17 32H23"
                    stroke="currentColor"
                  />

                  <path
                    d="M20 13L15 21H21L19 27L26 18H20Z"
                    stroke="currentColor"
                  />
                </svg>

                <svg
                  v-else
                  viewBox="0 0 40 40"
                  fill="none"
                >
                  <path
                    d="M3 14L20 4L37 14Z
                       M7 18V31
                       M16 18V31
                       M24 18V31
                       M33 18V31
                       M3 35H37"
                    stroke="currentColor"
                  />
                </svg>

              </div>

              <div class="method-info">
                <span>
                  METHOD / {{ method.number }}
                </span>

                <strong>{{ method.name }}</strong>

                <small>{{ method.label }}</small>
              </div>

              <span class="radio-indicator"></span>

            </label>

          </div>

          <p class="notice">
            결제 수단 선택은 시연용입니다.
            실제 금융정보는 입력하거나 수집하지 않습니다.
          </p>

        </section>

        <!-- 배송 정보 -->
        <section class="information-block">

          <div class="section-label">
            <span>02 / DELIVERY INFORMATION</span>
            <button
              class="text-button"
              @click="goBack"
            >
              EDIT ↗
            </button>
          </div>

          <h2>DESTINATION.</h2>

          <div class="info-row">
            <span>수령인</span>
            <strong>{{ draft.receiverName }}</strong>
          </div>

          <div class="info-row">
            <span>연락처</span>
            <strong>{{ draft.phone }}</strong>
          </div>

          <div class="info-row">
            <span>배송지</span>
            <strong>{{ draft.address }}</strong>
          </div>

          <div class="info-row">
            <span>배송 요청사항</span>
            <strong>{{ draft.memo || '—' }}</strong>
          </div>

        </section>

        <!-- 주문 상품 -->
        <section class="information-block">

          <div class="section-label">
            <span>03 / ORDER OBJECTS</span>

            <span>
              {{ draft.items.length }} OBJECTS
            </span>
          </div>

          <h2>SELECTED ITEMS.</h2>

          <article
            v-for="(item, index) in draft.items"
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

      <!-- 결제 금액 -->
      <aside class="payment-summary">

        <div class="summary-label">
          <span>04 / FINAL TRANSACTION</span>
          <span>CoDI*</span>
        </div>

        <h2>TOTAL.</h2>

        <div class="summary-row">
          <span>상품 종류</span>
          <strong>{{ draft.items.length }}종</strong>
        </div>

        <div class="summary-row">
          <span>총 수량</span>
          <strong>{{ totalQuantity }}개</strong>
        </div>

        <div class="summary-row">
          <span>결제 수단</span>
          <strong>{{ methodName }}</strong>
        </div>

        <div class="summary-row">
          <span>상품 금액</span>
          <strong>{{ money(draft.totalPrice) }}</strong>
        </div>

        <div class="summary-total">

          <span>PAYMENT AMOUNT / KRW</span>

          <strong>
            {{ money(draft.totalPrice) }}
          </strong>

        </div>

        <button
            class="payment-button"
            type="button"
            :disabled="busy || uncertain || completedId !== null"
            @click="pay"
            >
            {{ busy ? 'PROCESSING...' : 'DEMO PAY NOW' }}
        </button>

        <p v-if="errorMessage" role="alert">
            {{ errorMessage }}
        </p>

        <RouterLink v-if="uncertain" to="/mypage?tab=orders">
            주문 내역 확인 ↗
        </RouterLink>

        <div class="payment-notice">

          <span>SYSTEM / DEMO MODE</span>

          <p>
            현재 실제 결제는 지원하지 않습니다.
            시연용 주문이 등록되며 실제 금액은 청구되지 않습니다.
          </p>

        </div>

        <button
          class="return-button"
          @click="goBack"
        >
          [ BACK TO CHECKOUT ]
        </button>

        <div class="summary-graphic">

          <svg
            viewBox="0 0 240 100"
            fill="none"
          >
            <circle
              cx="120" cy="50" r="40"
              stroke="currentColor"
              stroke-width=".6"
            />

            <circle
              cx="120" cy="50" r="29"
              stroke="currentColor"
              stroke-width=".6"
              stroke-dasharray="3 4"
            />

            <path
              d="M120 10L160 50L120 90L80 50Z"
              stroke="currentColor"
              stroke-width=".6"
            />

            <path
              d="M0 50H240M120 0V100"
              stroke="currentColor"
              stroke-width=".5"
            />

            <rect
              x="105" y="43"
              width="30" height="20"
              stroke="currentColor"
            />

            <path
              d="M111 43V36C111 24 129 24 129 36V43"
              stroke="currentColor"
            />
          </svg>

          <span>
            SECURE TRANSACTION INTERFACE / 006
          </span>

        </div>

      </aside>

    </div>

    <footer class="page-footer">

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
.payment-page {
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
  color: var(--muted);
  font-size: 10px;
}

.eyebrow {
  color: var(--muted);
  font-size: 10px;
  letter-spacing: 1px;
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
  margin-top: 18px;
  color: var(--muted);
  font-size: 13px;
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

.progress-track .active {
  background: var(--dark);
  color: var(--base);
}

.payment-layout {
  display: grid;
  grid-template-columns:
    minmax(0, 1fr)
    minmax(280px, 350px);
  gap: 40px;
  align-items: start;
}

.payment-content {
  min-width: 0;
}

.information-block {
  padding: 28px;
  margin-bottom: 20px;
  border: 1px solid var(--line);
}

.section-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .7px;
}

.information-block h2 {
  margin: 24px 0;
  font-size: 30px;
  font-weight: 400;
  letter-spacing: -1px;
}

.method-list {
  display: grid;
  gap: 8px;
}

.method-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 22px;
  border: 1px solid var(--line);
  cursor: pointer;
  transition: background .2s;
}

.method-card:hover,
.method-card.selected {
  background: var(--panel);
}

.method-card.selected {
  border-color: var(--ink);
}

.method-card input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}

.method-card:focus-within {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.method-icon {
  flex: 0 0 40px;
  width: 40px;
  height: 40px;
}

.method-icon svg {
  width: 100%;
  height: 100%;
}

.method-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 8px;
}

.method-info span,
.method-info small {
  color: var(--muted);
  font-size: 9px;
  letter-spacing: .6px;
}

.method-info strong {
  font-size: 15px;
  font-weight: 400;
}

.radio-indicator {
  display: grid;
  place-items: center;
  width: 16px;
  height: 16px;
  border: 1px solid var(--ink);
  border-radius: 50%;
}

.method-card.selected .radio-indicator::after {
  content: '';
  width: 8px;
  height: 8px;
  background: var(--dark);
  border-radius: 50%;
}

.notice {
  margin: 18px 0 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.8;
}

.text-button {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
}

.info-row {
  display: grid;
  grid-template-columns: 100px minmax(0, 1fr);
  gap: 16px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
  font-size: 13px;
  line-height: 1.7;
}

.info-row span {
  color: var(--muted);
}

.info-row strong {
  font-weight: 400;
  overflow-wrap: anywhere;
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
}

.item-total {
  font-size: 15px;
}

.payment-summary {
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

.payment-summary h2 {
  margin: 24px 0 30px;
  font-size: 40px;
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
  text-align: right;
}

.summary-total {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 24px 0;
  margin-top: 16px;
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

.payment-button {
  width: 100%;
  min-height: 54px;
  border: 1px solid #A9ADB4;
  background: #DFE3E8;
  color: #15171A;
  font-size: 12px;
  letter-spacing: 1px;
  cursor: pointer;
  transition: background 0.3s, color 0.3s;
}

.payment-button:hover:not(:disabled) {
  background: #B2B8C1;
}

.payment-button:disabled {
  background: #626871;
  color: #DFE3E8;
  cursor: not-allowed;
  opacity: 0.6;
}

.payment-notice {
  margin-top: 20px;
  padding: 16px 0;
  border-bottom: 1px solid #626871;
}

.payment-notice span {
  font-size: 10px;
  letter-spacing: .7px;
}

.payment-notice p {
  color: #A9ADB4;
  font-size: 11px;
  line-height: 1.8;
}

.return-button {
  width: 100%;
  padding: 18px 0;
  border: 0;
  background: transparent;
  color: var(--base);
  font-size: 10px;
  letter-spacing: .7px;
}

.return-button:hover {
  text-decoration: underline;
}

.summary-graphic {
  margin-top: 16px;
  color: #858B94;
  text-align: center;
}

.summary-graphic svg {
  width: 100%;
}

.summary-graphic span {
  font-size: 8px;
  letter-spacing: .6px;
}

.empty-state {
  padding: 80px 20px;
  border: 1px solid var(--line);
  text-align: center;
}

.empty-state h2 {
  font-size: 36px;
  font-weight: 400;
}

.empty-state p {
  color: var(--muted);
  font-size: 13px;
}

.dark-link {
  display: inline-block;
  margin-top: 24px;
  padding: 18px 28px;
  background: var(--dark);
  color: var(--base);
  font-size: 11px;
}

.page-footer {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 24px;
  margin-top: 40px;
  border-top: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .7px;
}

@media (max-width: 1000px) {
  .payment-page {
    padding: 24px;
  }

  .payment-layout {
    gap: 20px;
    grid-template-columns:
      minmax(0, 1fr) 280px;
  }

  .information-block,
  .payment-summary {
    padding: 20px;
  }
}

@media (max-width: 800px) {
  .payment-layout {
    grid-template-columns: 1fr;
  }

  .payment-summary {
    position: static;
  }
}

@media (max-width: 480px) {
  .payment-page {
    padding: 20px 16px 50px;
  }

  .system-header,
  .progress-track span {
    font-size: 8px;
  }

  .method-card {
    padding: 16px;
    gap: 12px;
  }

  .information-block {
    padding: 16px;
  }

  .order-item {
    grid-template-columns:
      65px minmax(0, 1fr);
    gap: 12px;
  }

  .item-total {
    grid-column: 2;
  }
}
/* LIQUID SILVER — WIDTH ALIGNMENT */

@media (min-width: 1025px) {
  .payment-page {
    box-sizing: border-box;
    width: calc(100% - 48px) !important;
    max-width: 960px !important;
    margin: 48px auto 64px !important;
    padding: 26px !important;
  }
}
</style>

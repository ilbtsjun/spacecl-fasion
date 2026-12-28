
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useRouter } from 'vue-router'

interface Product {
  id: number
  name: string
  brand: string
  finalPrice: number
  thumbnailUrl: string | null
}

interface OutfitItem {
  slot: string
  product: Product
}

interface OutfitSummary {
  id: number
  title: string
  occasion: string
  budget: number
  totalPrice: number
  thumbnailUrl: string | null
  createdAt: string
}

interface OutfitDetail {
  id: number
  title: string
  occasion: string
  budget: number
  totalPrice: number
  createdAt: string
  items: OutfitItem[]
}

interface OutfitPage {
  items: OutfitSummary[]
  total: number
  page: number
  pageSize: number
}

const outfits = ref<OutfitSummary[]>([])
const outfitPreviews = ref<Record<number, OutfitItem[]>>({})

let previewRequest = 0

async function loadOutfitPreviews(list: OutfitSummary[]) {
  const request = ++previewRequest

  outfitPreviews.value = {}

  await Promise.allSettled(
    list.map(async outfit => {
      const { data } = await http.get<OutfitDetail>(
        `/outfits/${outfit.id}`
      )

      if (request === previewRequest) {
        outfitPreviews.value[outfit.id] = data.items
      }
    })
  )
}
const detail = ref<OutfitDetail | null>(null)

const loading = ref(true)
const detailLoading = ref(false)
const deleting = ref(false)

const selectedId = ref<number | null>(null)

const errorMessage = ref('')
const detailError = ref('')
const successMessage = ref('')

const page = ref(1)
const pageSize = 8
const total = ref(0)

let detailRequest = 0

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

const occasionNames: Record<string, string> = {
  DAILY: '일상',
  DATE: '데이트',
  WORK: '출근',
  TRAVEL: '여행',
}

const slotNames: Record<string, string> = {
  TOP: '상의',
  BOTTOM: '하의',
  OUTER: '아우터',
  SHOES: '신발',
}

function formatPrice(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString('ko-KR')
}

function formatIndex(value: number) {
  return String(value).padStart(3, '0')
}

function getError(error: unknown, fallback: string) {
  return isAxiosError(error)
    ? error.response?.data?.message || fallback
    : fallback
}

// 저장한 코디 목록 조회
async function fetchOutfits() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<OutfitPage>(
      '/outfits',
      {
        params: {
          page: page.value,
          pageSize,
        },
      }
    )

    outfits.value = data.items
    total.value = data.total
    void loadOutfitPreviews(data.items)

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchOutfits()
    }
  } catch (error) {
    errorMessage.value = getError(
      error,
      '저장한 코디를 불러오지 못했습니다.'
    )
  } finally {
    loading.value = false
  }
}

// 코디 상세 조회
async function openDetail(id: number) {
  if (deleting.value) return

  const request = ++detailRequest

  selectedId.value = id
  detail.value = null
  detailLoading.value = true
  detailError.value = ''
  successMessage.value = ''

  window.scrollTo({
    top: 0,
    behavior: 'smooth',
  })

  try {
    const { data } = await http.get<OutfitDetail>(
      `/outfits/${id}`
    )

    if (request === detailRequest) {
      detail.value = data
    }
  } catch (error) {
    if (request === detailRequest) {
      detailError.value = getError(
        error,
        '코디 상세 정보를 불러오지 못했습니다.'
      )
    }
  } finally {
    if (request === detailRequest) {
      detailLoading.value = false
    }
  }
}

// ARCHIVE 목록으로 돌아가기
function closeDetail() {
  if (deleting.value) return

  ++detailRequest

  selectedId.value = null
  detail.value = null
  detailLoading.value = false
  detailError.value = ''

  window.scrollTo({
    top: 0,
    behavior: 'smooth',
  })
}

// 저장한 코디 삭제
async function deleteOutfit(id: number) {
  if (deleting.value) return

  const confirmed = window.confirm(
    '저장한 코디를 삭제하시겠습니까?'
  )

  if (!confirmed) return

  deleting.value = true
  detailError.value = ''

  try {
    await http.delete(`/outfits/${id}`)

    deleting.value = false
    closeDetail()

    successMessage.value =
      '저장한 코디가 삭제되었습니다.'

    await fetchOutfits()
  } catch (error) {
    detailError.value = getError(
      error,
      '코디 삭제에 실패했습니다.'
    )
  } finally {
    deleting.value = false
  }
}

// 페이지 이동
async function changePage(next: number) {
  if (
    loading.value ||
    next < 1 ||
    next > totalPages.value
  ) return

  page.value = next

  await fetchOutfits()

  window.scrollTo({
    top: 0,
    behavior: 'smooth',
  })
}


const router = useRouter()

interface PurchaseOption {
  id: number
  color: string
  size: string
  stock: number
  extraPrice: number
  soldOut: boolean
}

interface PurchaseProduct {
  id: number
  finalPrice: number
  status: string
  options: PurchaseOption[]
}

const purchaseProducts = ref<Record<number, PurchaseProduct>>({})
const selectedColors = ref<Record<number, string>>({})
const selectedOptions = ref<Record<number, number>>({})

const optionsLoading = ref(false)
const addingToCart = ref(false)
const cartError = ref('')

let optionsRequest = 0

async function loadPurchaseOptions() {
  const request = ++optionsRequest

  purchaseProducts.value = {}
  selectedColors.value = {}
  selectedOptions.value = {}
  cartError.value = ''
  optionsLoading.value = false

  const current = detail.value
  if (!current) return

  optionsLoading.value = true

  try {
    const products = await Promise.all(
      current.items.map(async (item) => {
        const { data } = await http.get<PurchaseProduct>(
          `/products/${item.product.id}`
        )
        return data
      })
    )

    if (request !== optionsRequest) return

    purchaseProducts.value = Object.fromEntries(
      products.map(product => [product.id, product])
    )
  } catch (error) {
    if (request === optionsRequest) {
      cartError.value = getError(
        error,
        '상품 옵션을 불러오지 못했습니다.'
      )
    }
  } finally {
    if (request === optionsRequest) {
      optionsLoading.value = false
    }
  }
}

function availableOptions(productId: number) {
  const product = purchaseProducts.value[productId]

  if (!product || product.status !== 'ON_SALE') {
    return []
  }

  return product.options.filter(
    option => !option.soldOut && option.stock > 0
  )
}

function availableColors(productId: number) {
  return [...new Set(
    availableOptions(productId).map(option => option.color)
  )]
}

function availableSizes(productId: number) {
  return availableOptions(productId).filter(
    option => option.color === selectedColors.value[productId]
  )
}

function changeColor(productId: number) {
  delete selectedOptions.value[productId]
  cartError.value = ''
}

function getSelectedOption(productId: number) {
  return availableSizes(productId).find(
    option => option.id === selectedOptions.value[productId]
  )
}

function itemPrice(productId: number, fallback: number) {
  const basePrice =
    purchaseProducts.value[productId]?.finalPrice ?? fallback

  return basePrice +
    (getSelectedOption(productId)?.extraPrice ?? 0)
}

const configuredCount = computed(() =>
  detail.value?.items.filter(
    item => getSelectedOption(item.product.id)
  ).length ?? 0
)

const purchaseTotal = computed(() =>
  detail.value?.items.reduce(
    (sum, item) => sum + itemPrice(
      item.product.id,
      item.product.finalPrice
    ),
    0
  ) ?? 0
)

const configurationProgress = computed(() => {
  const count = detail.value?.items.length ?? 0
  return count ? configuredCount.value / count * 100 : 0
})

const canAddOutfit = computed(() =>
  !!detail.value?.items.length &&
  configuredCount.value === detail.value.items.length &&
  !optionsLoading.value &&
  !addingToCart.value &&
  !deleting.value
)

async function addOutfitToCart() {
  if (!detail.value || !canAddOutfit.value) return

  const outfitId = detail.value.id

  const optionIds = detail.value.items.map(
    item => getSelectedOption(item.product.id)!.id
  )

  addingToCart.value = true
  cartError.value = ''

  try {
    await http.post(`/cart/outfits/${outfitId}`, {
      optionIds,
    })

    await router.push('/cart')
  } catch (error) {
    cartError.value = getError(
      error,
      '장바구니에 담지 못했습니다.'
    )
  } finally {
    addingToCart.value = false
  }
}

watch(detail, loadPurchaseOptions)

onMounted(fetchOutfits)
</script>

<template>
  <div class="archive-system">

    <!-- COLLECTION INDEX -->
    <div class="collection-index">

      <div class="collection-number">
        <span>COLLECTION INDEX</span>

        <strong>
          {{ loading || errorMessage
            ? '—'
            : formatIndex(total) }}
        </strong>

        <small>PERSONAL OUTFIT RECORDS</small>
      </div>

      <svg
        viewBox="0 0 140 100"
        class="collection-diagram"
        aria-hidden="true"
      >
        <g
          fill="none"
          stroke="#A9ADB4"
          stroke-width=".7"
        >
          <rect x="25" y="8" width="65" height="65"/>
          <rect x="33" y="16" width="65" height="65"/>
          <rect x="41" y="24" width="65" height="65"/>
          <path d="M0 50 H140 M70 0 V100"/>
          <circle cx="70" cy="50" r="30"/>
        </g>

        <circle
          cx="70"
          cy="50"
          r="3"
          fill="#F4F5F7"
        />

        <text
          x="110"
          y="94"
          font-size="8"
          fill="#A9ADB4"
        >
          A.04
        </text>
      </svg>

    </div>

    <p
      v-if="successMessage"
      class="success-message"
      role="status"
    >
      {{ successMessage }}
    </p>

    <!-- ARCHIVE LIST -->
    <template v-if="selectedId === null">

      <div class="section-label">
        <span>01 / SAVED COLLECTION</span>
        <span>CURATED BY YOU</span>
      </div>

      <div v-if="loading" class="empty-state">
        LOADING COLLECTION...
      </div>

      <div
        v-else-if="errorMessage"
        class="empty-state"
      >
        <p class="error-message">
          {{ errorMessage }}
        </p>

        <button
          type="button"
          class="text-button"
          @click="fetchOutfits"
        >
          [ RETRY ]
        </button>
      </div>

      <!-- EMPTY ARCHIVE -->
      <div
        v-else-if="!outfits.length"
        class="empty-state"
      >

        <svg
          viewBox="0 0 120 120"
          class="empty-diagram"
          aria-hidden="true"
        >
          <g
            fill="none"
            stroke="#858B94"
            stroke-width=".7"
          >
            <rect x="20" y="20" width="70" height="70"/>
            <rect x="30" y="30" width="70" height="70"/>
            <path d="M60 0 V120 M0 60 H120"/>
            <circle cx="60" cy="60" r="30"/>
          </g>

          <text
            x="60"
            y="64"
            font-size="13"
            fill="#15171A"
            text-anchor="middle"
          >
            000
          </text>
        </svg>

        <h3>ARCHIVE EMPTY.</h3>

        <p>아직 저장한 코디가 없습니다.</p>

        <RouterLink
          to="/"
          class="text-button"
        >
          EXPLORE STYLING ↗
        </RouterLink>

      </div>

      <!-- OUTFIT GRID -->
      <div v-else class="archive-grid">

        <article
          v-for="outfit in outfits"
          :key="outfit.id"
          class="archive-card"
        >

          <div class="card-header">
            <span>
              LOOK / {{ formatIndex(outfit.id) }}
            </span>

            <span>{{ outfit.occasion }}</span>
          </div>

          <button
            type="button"
            class="cover-image"
            :aria-label="outfit.title + ' 상세 보기'"
            @click="openDetail(outfit.id)"
          >
            <div
              v-if="outfitPreviews[outfit.id]?.length"
              class="look-preview"
            >
              <div
                v-for="item in outfitPreviews[outfit.id]"
                :key="item.slot"
                class="preview-item"
              >
                <img
                  v-if="item.product.thumbnailUrl"
                  :src="item.product.thumbnailUrl"
                  :alt="item.product.name"
                  loading="lazy"
                  @error="item.product.thumbnailUrl = null"
                />
                <span v-else>NO IMAGE</span>
              </div>
            </div>

            <img
              v-else-if="outfit.thumbnailUrl"
              :src="outfit.thumbnailUrl"
              :alt="outfit.title"
              loading="lazy"
              @error="outfit.thumbnailUrl = null"
            />

            <span v-else>NO IMAGE</span>
          </button>

          <div class="card-info">

            <span class="micro-label">
              {{ formatDate(outfit.createdAt) }}
            </span>

            <h3>{{ outfit.title }}</h3>

            <small>
              {{
                occasionNames[outfit.occasion]
                || outfit.occasion
              }}
            </small>

            <div class="card-price">
              <span>TOTAL VALUE</span>

              <strong>
                {{ formatPrice(outfit.totalPrice) }}
              </strong>
            </div>

          </div>

          <button
            type="button"
            class="primary-button"
            @click="openDetail(outfit.id)"
          >
            <span>VIEW LOOK</span>
            <span>↗</span>
          </button>

        </article>

      </div>

      <!-- PAGINATION -->
      <div
        v-if="!loading && !errorMessage && totalPages > 1"
        class="pagination"
      >
        <button
          type="button"
          :disabled="page === 1"
          @click="changePage(page - 1)"
        >
          ← PREV
        </button>

        <span>{{ page }} / {{ totalPages }}</span>

        <button
          type="button"
          :disabled="page === totalPages"
          @click="changePage(page + 1)"
        >
          NEXT →
        </button>
      </div>

    </template>

    <!-- OUTFIT DETAIL -->
    <template v-else>

      <button
        type="button"
        class="text-button back-link"
        :disabled="deleting"
        @click="closeDetail"
      >
        ← BACK TO ARCHIVE
      </button>

      <div
        v-if="detailLoading"
        class="empty-state"
      >
        LOADING LOOK...
      </div>

      <template v-else-if="detail">

        <div class="look-heading">

          <span>
            LOOK / {{ formatIndex(detail.id) }}
          </span>

          <h3>{{ detail.title }}</h3>

          <div class="look-meta">
            <span>
              {{ detail.occasion }} /
              {{
                occasionNames[detail.occasion]
                || detail.occasion
              }}
            </span>

            <span>
              {{ formatDate(detail.createdAt) }}
            </span>
          </div>

        </div>

        <div class="section-label">
          <span>01 / OUTFIT COMPONENTS</span>
          <span>
            {{ formatIndex(detail.items.length) }} ITEMS
          </span>
        </div>

        
        <div class="assembly-system">

        <div class="assembly-header">
            <span>CoDI* / CONFIGURATION UNIT</span>
            <span>SYS.04</span>
        </div>

        <h2>ASSEMBLE.</h2>


        <p v-if="optionsLoading" class="assembly-message">
            LOADING PRODUCT OPTIONS...
        </p>

        <div class="assembly-grid">

            <article
            v-for="(item, index) in detail.items"
            :key="item.slot"
            class="outfit-module"
            >
            <div class="module-header">
                <span>{{ item.slot }}</span>
            </div>

            <RouterLink
                :to="`/products/${item.product.id}`"
                class="module-image"
            >
                <img
                v-if="item.product.thumbnailUrl"
                :src="item.product.thumbnailUrl"
                :alt="item.product.name"
                @error="item.product.thumbnailUrl = null"
                />
                <span v-else>NO IMAGE</span>
            </RouterLink>

            <div class="module-product">
                <small>{{ item.product.brand }}</small>
                <h4>
                <RouterLink :to="`/products/${item.product.id}`">
                    {{ item.product.name }}
                </RouterLink>
                </h4>
                <p>
                {{ formatPrice(
                    itemPrice(
                    item.product.id,
                    item.product.finalPrice
                    )
                ) }}
                </p>
            </div>

            <div class="module-option">
                <label :for="'color-' + item.product.id">
                COLOR
                </label>

                <select
                :id="'color-' + item.product.id"
                v-model="selectedColors[item.product.id]"
                :disabled="
                    optionsLoading ||
                    addingToCart ||
                    deleting ||
                    !availableColors(item.product.id).length
                "
                @change="changeColor(item.product.id)"
                >
                <option disabled value="">
                    SELECT +
                </option>

                <option
                    v-for="color in availableColors(item.product.id)"
                    :key="color"
                    :value="color"
                >
                    {{ color }}
                </option>
                </select>
            </div>

            <div class="module-option">
                <label :for="'size-' + item.product.id">
                SIZE
                </label>

                <select
                :id="'size-' + item.product.id"
                v-model="selectedOptions[item.product.id]"
                :disabled="
                    optionsLoading ||
                    addingToCart ||
                    deleting ||
                    !selectedColors[item.product.id]
                "
                >
                <option disabled :value="undefined">
                    SELECT +
                </option>

                <option
                    v-for="option in availableSizes(item.product.id)"
                    :key="option.id"
                    :value="option.id"
                >
                    {{ option.size }}
                    {{ option.extraPrice
                    ? '(+' + formatPrice(option.extraPrice) + ')'
                    : '' }}
                </option>
                </select>
            </div>

            <p
                v-if="getSelectedOption(item.product.id)"
                class="module-status"
            >
                CONFIGURED /
                재고 {{ getSelectedOption(item.product.id)?.stock }}개
            </p>

            <p
                v-else-if="
                !optionsLoading &&
                purchaseProducts[item.product.id] &&
                !availableOptions(item.product.id).length
                "
                class="module-status"
            >
                UNAVAILABLE / 구매 불가
            </p>

            <p v-else class="module-status">
                PENDING / 옵션 선택 필요
            </p>

            </article>

            <article class="outfit-module summary-module">

            <div class="module-header">
                <span>
                MODULE
                {{ String(detail.items.length + 1).padStart(2, '0') }}
                </span>
                <span>SUMMARY</span>
            </div>

            <svg
                class="summary-diagram"
                viewBox="0 0 180 130"
                aria-hidden="true"
            >
                <g fill="none" stroke="#858B94" stroke-width=".7">
                <circle cx="90" cy="65" r="49"/>
                <circle cx="90" cy="65" r="36"/>
                <circle cx="90" cy="65" r="25"/>
                <rect x="54" y="29" width="72" height="72"/>
                <path
                    d="M90 16 L139 65 L90 114 L41 65 Z
                    M0 65 H180 M90 0 V130"
                />
                </g>

                <circle
                cx="90"
                cy="65"
                r="49"
                fill="none"
                stroke="#15171A"
                stroke-width="2"
                stroke-dasharray="308"
                :stroke-dashoffset="
                    308 * (1 - configurationProgress / 100)
                "
                transform="rotate(-90 90 65)"
                />

                <circle cx="90" cy="65" r="3" fill="#15171A"/>
            </svg>

            <div class="module-header">
                <span>
                {{ configuredCount }} /
                {{ detail.items.length }} CONFIGURED
                </span>
            </div>

            <div class="configuration-track">
                <div
                :style="{ width: configurationProgress + '%' }"
                />
            </div>

            <div class="summary-price">
                <span>TOTAL VALUE</span>
                <strong>{{ formatPrice(purchaseTotal) }}</strong>
            </div>

            <button
                type="button"
                class="assembly-cart-button"
                :disabled="!canAddOutfit"
                @click="addOutfitToCart"
            >
                {{ addingToCart ? 'PROCESSING...' : 'ADD TO CART' }}
                <span>↗</span>
            </button>

            <p class="module-status">
                모든 상품의 옵션을 선택해 주세요.
            </p>

            </article>

        </div>

        <div v-if="cartError" class="assembly-error" role="alert">
            {{ cartError }}

            <button
            v-if="!addingToCart"
            type="button"
            @click="loadPurchaseOptions"
            >
            [ REFRESH OPTIONS ]
            </button>
        </div>

        </div>


        <div class="section-label budget-label">
          <span>02 / BUDGET ANALYSIS</span>
        </div>

        <div class="budget-panel">

          <div class="budget-row">
            <span>SET BUDGET / 설정 예산</span>
            <strong>
              {{ formatPrice(detail.budget) }}
            </strong>
          </div>

          <div class="budget-row">
            <span>TOTAL VALUE / 총 상품 금액</span>
            <strong>
              {{ formatPrice(purchaseTotal) }}
            </strong>
          </div>

          <div class="budget-row remaining">
            <span>REMAINING / 남은 예산</span>
            <strong>
              {{ formatPrice(detail.budget - purchaseTotal) }}
            </strong>
          </div>

          <div class="budget-track">
            <div
              class="budget-fill"
              :style="{
                width: Math.min(
                  100,
                  Math.max(
                    0,
                    detail.budget > 0
                      ? detail.totalPrice / detail.budget * 100
                      : 0
                  )
                ) + '%'
              }"
            />
          </div>

        </div>

        <button
          type="button"
          class="delete-button"
          :disabled="deleting || addingToCart"
          @click="deleteOutfit(detail.id)"
        >
          {{
            deleting
              ? 'DELETING...'
              : '[ REMOVE FROM ARCHIVE / 코디 삭제 ]'
          }}
        </button>

        <button
          type="button"
          class="primary-button return-button"
          :disabled="deleting || addingToCart"
          @click="closeDetail"
        >
          <span>← BACK TO ARCHIVE</span>
          <span>목록으로 돌아가기</span>
        </button>

      </template>

      <p
        v-if="detailError"
        class="error-message"
        role="alert"
      >
        {{ detailError }}
      </p>

      <button
        v-if="detailError && !detail && selectedId !== null"
        type="button"
        class="text-button"
        @click="openDetail(selectedId)"
      >
        [ RETRY ]
      </button>

    </template>

  </div>
</template>

<style scoped>
.archive-system {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;

  width: 100%;
  color: var(--ink);
  font-family: Arial, 'Noto Sans KR', sans-serif;
}

.archive-system * {
  box-sizing: border-box;
}

/* COLLECTION INDEX */

.collection-index {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding: 24px;
  margin-bottom: 28px;
  background: var(--dark);
  color: var(--base);
}

.collection-number {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.collection-number span {
  font-size: 11px;
  color: var(--panel);
}

.collection-number strong {
  font-size: 56px;
  font-weight: 400;
  line-height: 1;
}

.collection-number small {
  color: var(--line);
  font-size: 10px;
}

.collection-diagram {
  width: 140px;
  max-width: 35%;
}

/* SECTION LABEL */

.section-label {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  color: #555B64;
}

/* ARCHIVE GRID */

.archive-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.archive-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  border: 1px solid var(--line);
  background: var(--base);
}

.card-header {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 12px;
  background: var(--panel);
  color: var(--ink);
  font-size: 10px;
}

.cover-image {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  aspect-ratio: 3 / 4;
  padding: 0;
  border: none;
  border-radius: 0;
  background: var(--panel);
  overflow: hidden;
  cursor: pointer;
}

.cover-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform .4s ease;
}

.cover-image:hover img {
  transform: scale(1.035);
}

.image-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 15px;
  color: #555B64;
  font-size: 10px;
}

.image-placeholder svg {
  width: 100px;
}

.card-info {
  flex: 1;
  padding: 18px;
}

.micro-label {
  color: #555B64;
  font-size: 10px;
}

.card-info h3 {
  margin: 14px 0 8px;
  color: var(--ink);
  font-size: 20px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.card-info small {
  color: #555B64;
  font-size: 11px;
}

.card-price {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.card-price span {
  font-size: 10px;
  color: #555B64;
}

.card-price strong {
  font-size: 24px;
  font-weight: 400;
}

.primary-button {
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

.primary-button:hover {
  background: #30353D;
}

/* LOOK DETAIL */

.back-link {
  margin-bottom: 24px;
}

.look-heading {
  margin-bottom: 30px;
}

.look-heading > span {
  font-size: 11px;
  color: #555B64;
}

.look-heading h3 {
  margin: 14px 0 18px;
  color: var(--ink);
  font-size: 32px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.look-meta {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  color: #555B64;
  font-size: 11px;
}

.component-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.component-card {
  min-width: 0;
  border: 1px solid var(--line);
}

.component-image {
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 3 / 4;
  background: var(--panel);
  overflow: hidden;
}

.component-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.component-image > span {
  font-size: 10px;
  color: #555B64;
}

.component-info {
  padding: 12px;
}

.component-info h4 {
  margin: 10px 0 16px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.component-info strong {
  font-size: 15px;
  font-weight: 400;
}

/* BUDGET ANALYSIS */

.budget-label {
  margin-top: 36px;
}

.budget-panel {
  padding: 20px;
  background: var(--panel);
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
}

.budget-row span {
  font-size: 11px;
  color: #555B64;
}

.budget-row strong {
  font-size: 20px;
  font-weight: 400;
}

.budget-row.remaining {
  border-bottom: none;
}

.budget-track {
  height: 5px;
  margin-top: 10px;
  background: var(--line);
}

.budget-fill {
  height: 100%;
  background: var(--dark);
  transition: width .4s ease;
}

/* ACTIONS */

.delete-button {
  width: 100%;
  margin-top: 24px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-size: 11px;
  cursor: pointer;
}

.delete-button:hover {
  border-color: #B32626;
  color: #B32626;
}

.return-button {
  margin-top: 8px;
}

.text-button {
  display: inline-block;
  padding: 10px 0;
  border: none;
  border-bottom: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  font-size: 11px;
  text-decoration: none;
  cursor: pointer;
}

.archive-system button:disabled {
  opacity: .4;
  cursor: not-allowed;
}

/* EMPTY STATE */

.empty-state {
  padding: 45px 20px;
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
  margin: 0 0 14px;
  color: var(--ink);
  font-size: 24px;
  font-weight: 400;
}

.empty-state .text-button {
  margin-top: 20px;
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

/* MOBILE */

@media (max-width: 600px) {
  .collection-index {
    padding: 18px;
  }

  .collection-number strong {
    font-size: 42px;
  }

  .collection-number small {
    font-size: 8px;
  }

  .section-label {
    font-size: 9px;
  }

  .card-header {
    padding: 8px;
    font-size: 9px;
  }

  .card-info {
    padding: 12px;
  }

  .card-info h3 {
    font-size: 15px;
  }

  .card-price strong {
    font-size: 18px;
  }

  .component-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .look-heading h3 {
    font-size: 25px;
  }

  .budget-panel {
    padding: 14px;
  }

  .budget-row span {
    font-size: 10px;
  }

  .budget-row strong {
    font-size: 16px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .cover-image img,
  .budget-fill {
    transition: none;
  }
}

.assembly-system {
  background: #c5cad1;
  color: #15171a;
  padding: 28px;
  margin-bottom: 28px;
}

.assembly-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid #858b94;
  color: #454950;
  font-size: 10px;
  letter-spacing: 1.5px;
}

.assembly-system h2 {
  margin: 24px 0 8px;
  font-size: clamp(36px, 6vw, 68px);
  font-weight: 800;
  letter-spacing: -0.06em;
  line-height: 1;
}

.assembly-subtitle {
  margin: 0 0 28px;
  color: #454950;
  font-size: 10px;
  letter-spacing: 1.5px;
}

.assembly-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.outfit-module {
  min-width: 0;
  padding: 20px;
  background: #e5e8ec;
  border: 1px solid #a9adb4;
  display: flex;
  flex-direction: column;
  transition:
    background-color 0.3s ease,
    border-color 0.3s ease;
}

/* 마우스 오버 효과 */
.outfit-module:hover,
.outfit-module:focus-within {
  background: #b2b8c1;
  border-color: #626871;
}

.module-header {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  font-size: 10px;
  letter-spacing: 1px;
  color: #454950;
}

.module-image {
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  margin: 18px 0;
}

.module-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.module-image > span {
  font-size: 10px;
  color: #626871;
}

.module-product {
  flex: 1;
}

.module-product small {
  font-size: 10px;
  color: #454950;
  letter-spacing: 1px;
}

.module-product h4 {
  margin: 8px 0;
  font-size: 16px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.module-product a:hover {
  text-decoration: underline;
}

.module-product p {
  margin: 0 0 20px;
  font-size: 14px;
}

.module-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 44px;
  border-top: 1px solid #a9adb4;
}

.module-option label {
  font-size: 10px;
  letter-spacing: 1px;
}

.module-option select {
  width: 65%;
  min-width: 0;
  padding: 10px 4px;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #15171a;
  font-size: 12px;
  cursor: pointer;
}

.module-option select:disabled {
  color: #626871;
  cursor: not-allowed;
}

.module-status {
  margin: 14px 0 0;
  font-size: 10px;
  color: #454950;
  line-height: 1.6;
}

.summary-module {
  background: #dfe3e8;
  justify-content: space-between;
}

.summary-module:hover,
.summary-module:focus-within {
  background: #b2b8c1;
  border-color: #626871;
}

.summary-diagram {
  display: block;
  width: 100%;
  max-width: 260px;
  margin: 24px auto;
}

.configuration-track {
  height: 3px;
  margin: 14px 0 20px;
  background: #a9adb4;
}

.configuration-track > div {
  height: 100%;
  background: #181b20;
  transition: width 0.3s ease;
}

.summary-price {
  padding: 18px 0;
  border-top: 1px solid #a9adb4;
}

.summary-price span {
  display: block;
  font-size: 10px;
  letter-spacing: 1.5px;
  color: #454950;
}

.summary-price strong {
  display: block;
  margin-top: 10px;
  font-size: clamp(22px, 3vw, 34px);
  font-weight: 500;
  letter-spacing: -1px;
}

.assembly-cart-button {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px;
  border: 1px solid #181b20;
  border-radius: 0;
  background: #181b20;
  color: #f4f5f7;
  font-size: 11px;
  letter-spacing: 1.5px;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.assembly-cart-button:hover:not(:disabled) {
  background: #454950;
}

.assembly-cart-button:disabled {
  background: #a9adb4;
  border-color: #a9adb4;
  color: #454950;
  cursor: not-allowed;
}

.assembly-message,
.assembly-error {
  padding: 14px;
  font-size: 12px;
  line-height: 1.7;
}

.assembly-error {
  color: #922b2b;
  background: #e5e8ec;
  margin-top: 14px;
}

.assembly-error button {
  display: block;
  margin-top: 10px;
  padding: 6px 0;
  border: none;
  background: transparent;
  cursor: pointer;
}

@media (max-width: 600px) {
  .assembly-system {
    padding: 16px;
  }

  .assembly-grid {
    grid-template-columns: 1fr;
  }

  .outfit-module {
    padding: 16px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .outfit-module,
  .configuration-track > div,
  .assembly-cart-button {
    transition: none;
  }
}
/* MY LOOKS — SILVER COLLECTION */

.collection-index {
  display: none;
}

.archive-grid {
  grid-template-columns: 1fr;
  gap: 18px;
}

.archive-card {
  padding: 18px;
  border: 1px solid #C5CAD1;
  border-radius: 18px;
  background: #DFE3E8;
  overflow: hidden;
  transition: border-color .25s ease;
}

.archive-card:hover {
  border-color: #858B94;
}

.card-header {
  padding: 0 0 14px;
  background: transparent;
  font-size: 11px;
}

.cover-image {
  aspect-ratio: auto;
  height: 220px;
  background: #E9EBEE;
  border-radius: 12px;
}

.look-preview {
  display: flex;
  width: 100%;
  height: 100%;
  gap: 6px;
}

.preview-item {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #FFFFFF;
  border-radius: 10px;
  overflow: hidden;
}

.cover-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.cover-image:hover img {
  transform: none;
}

.card-info {
  padding: 18px 0;
}

.card-info h3 {
  font-size: 22px;
  font-weight: 600;
  margin: 8px 0;
}

.card-price {
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  padding-top: 14px;
}

.card-price strong {
  font-size: 23px;
  font-weight: 600;
}

.archive-card .primary-button {
  border-radius: 10px;
  padding: 14px 18px;
}

.archive-system > .section-label {
  display: none;
}

.empty-state {
  border-radius: 16px;
}

.assembly-system,
.outfit-module,
.assembly-cart-button,
.budget-panel,
.delete-button {
  border-radius: 14px;
}

@media (max-width: 600px) {
  .archive-card {
    padding: 12px;
  }

  .cover-image {
    height: 145px;
  }

  .card-info h3 {
    font-size: 18px;
  }
}
</style>

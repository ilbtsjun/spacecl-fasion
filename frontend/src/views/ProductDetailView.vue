
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

interface ProductImage {
  id: number
  imageUrl: string
  sortOrder: number
}

interface ProductOption {
  id: number
  color: string
  size: string
  stock: number
  extraPrice: number
  soldOut: boolean
}

interface Measurement {
  size: string
  shoulder: number | null
  chest: number | null
  waist: number | null
  length: number | null
}

interface ProductDetail {
  id: number
  name: string
  brand: string
  price: number
  salePrice: number | null
  finalPrice: number
  thumbnailUrl: string | null
  status: string
  description: string
  category: {
    id: number
    name: string
    slot: string
  }
  images: ProductImage[]
  options: ProductOption[]
  measurements: Measurement[]
  styleTags: {
    id: number
    name: string
  }[]
}

interface FitResult {
  slot: string
  bestSize: string | null
  message: string
}

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const product = ref<ProductDetail | null>(null)

const loading = ref(false)
const busy = ref(false)
const fitLoading = ref(false)

const errorMessage = ref('')
const actionError = ref('')
const successMessage = ref('')

const selectedImage = ref(0)
const selectedColor = ref('')
const selectedSize = ref('')
const quantity = ref(1)

const fitResult = ref<FitResult | null>(null)
const bodyInfoMessage = ref('')

const colorMap: Record<string, string> = {
  BLACK: '#181B20',
  WHITE: '#FFFFFF',
  GRAY: '#858B94',
  NAVY: '#25334A',
  BLUE: '#315D9A',
  SKYBLUE: '#A7C8DF',
  BEIGE: '#D5C5AD',
  BROWN: '#795844',
  KHAKI: '#777B58',
  GREEN: '#41684D',
  RED: '#A83A3A',
  PINK: '#DCA7B4',
  YELLOW: '#E1CB66',
  PURPLE: '#78638D',
  ORANGE: '#D88A4C',
  IVORY: '#F3EFE4',
}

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

const gallery = computed(() => {
  if (!product.value) return []

  const images = [...product.value.images]
    .sort((a, b) => a.sortOrder - b.sortOrder)
    .map(image => image.imageUrl)
    .filter(Boolean)

  if (!images.length && product.value.thumbnailUrl) {
    images.push(product.value.thumbnailUrl)
  }

  return [...new Set(images)]
})

const colors = computed(() =>
  [...new Set(
    product.value?.options.map(option => option.color) ?? []
  )]
)

const sizes = computed(() =>
  [...new Set(
    product.value?.options
      .filter(option => option.color === selectedColor.value)
      .map(option => option.size) ?? []
  )]
)

const selectedOption = computed(() =>
  product.value?.options.find(
    option =>
      option.color === selectedColor.value &&
      option.size === selectedSize.value
  ) ?? null
)

const maxQuantity = computed(() => {
  if (!selectedOption.value) return 0

  return Math.min(
    selectedOption.value.stock,
    99
  )
})

const unitPrice = computed(() =>
  (product.value?.finalPrice ?? 0) +
  (selectedOption.value?.extraPrice ?? 0)
)

const totalPrice = computed(() =>
  unitPrice.value * quantity.value
)

const discountRate = computed(() => {
  if (
    !product.value ||
    !product.value.salePrice ||
    product.value.price <= 0
  ) return 0

  return Math.round(
    (1 - product.value.finalPrice / product.value.price) * 100
  )
})

const canPurchase = computed(() =>
  product.value?.status === 'ON_SALE' &&
  selectedOption.value !== null &&
  !selectedOption.value.soldOut &&
  maxQuantity.value >= quantity.value &&
  quantity.value >= 1 &&
  !busy.value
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

function colorAvailable(color: string) {
  return product.value?.options.some(
    option =>
      option.color === color &&
      !option.soldOut &&
      option.stock > 0
  ) ?? false
}

function sizeAvailable(size: string) {
  return product.value?.options.some(
    option =>
      option.color === selectedColor.value &&
      option.size === size &&
      !option.soldOut &&
      option.stock > 0
  ) ?? false
}

function selectColor(color: string) {
  selectedColor.value = color
  selectedSize.value = ''
  quantity.value = 1

  actionError.value = ''
  successMessage.value = ''
}

function selectSize(size: string) {
  if (!sizeAvailable(size)) return

  selectedSize.value = size
  quantity.value = 1

  actionError.value = ''
  successMessage.value = ''
}

function changeQuantity(amount: number) {
  const next = quantity.value + amount

  if (next < 1 || next > maxQuantity.value) return

  quantity.value = next
}

function changeImage(amount: number) {
  if (!gallery.value.length) return

  selectedImage.value =
    (selectedImage.value + amount + gallery.value.length) %
    gallery.value.length
}

watch(
  () => route.params.id,
  async (id, _, onCleanup) => {
    const controller = new AbortController()

    onCleanup(() => controller.abort())

    product.value = null
    loading.value = true
    errorMessage.value = ''
    actionError.value = ''
    successMessage.value = ''

    selectedImage.value = 0
    selectedColor.value = ''
    selectedSize.value = ''
    quantity.value = 1
    fitResult.value = null
    bodyInfoMessage.value = ''

    try {
      const productId = Number(id)

      if (!Number.isInteger(productId) || productId <= 0) {
        errorMessage.value = '올바르지 않은 상품 번호입니다.'
        return
      }

      const { data } = await http.get<ProductDetail>(
        `/products/${productId}`,
        {
          signal: controller.signal,
        }
      )

      if (controller.signal.aborted) return

      product.value = data

      const firstAvailable = data.options.find(
        option => !option.soldOut && option.stock > 0
      )

      selectedColor.value =
        firstAvailable?.color ??
        data.options[0]?.color ??
        ''

      window.scrollTo({ top: 0 })
    } catch (error) {
      if (!controller.signal.aborted) {
        errorMessage.value = getError(
          error,
          '상품 정보를 불러오지 못했습니다.'
        )
      }
    } finally {
      if (!controller.signal.aborted) {
        loading.value = false
      }
    }
  },
  { immediate: true }
)

async function checkFit() {
  if (!product.value || fitLoading.value) return

  actionError.value = ''

  if (!auth.isLoggedIn) {
    actionError.value =
      '로그인 후 맞춤 사이즈를 확인할 수 있습니다.'
    return
  }

  fitLoading.value = true
  fitResult.value = null
  bodyInfoMessage.value = ''

  const productId = product.value.id

  try {
    const { data } = await http.get<FitResult>(
      `/products/${productId}/fit`
    )

    if (product.value?.id === productId) {
      fitResult.value = data
    }
  } catch (error) {
    if (product.value?.id === productId) {
      const message = getError(
        error,
        '사이즈 추천을 불러오지 못했습니다.'
      )

      if (
        isAxiosError(error) &&
        error.response?.data?.code === 'NO_BODY_INFO'
      ) {
        bodyInfoMessage.value = message
      } else {
        actionError.value = message
      }
    }
  } finally {
    fitLoading.value = false
  }
}

async function addToCart() {
  if (!canPurchase.value || !selectedOption.value) return

  actionError.value = ''
  successMessage.value = ''

  if (!auth.isLoggedIn) {
    const confirmed = window.confirm(
      '로그인이 필요한 기능입니다. 로그인하시겠습니까?'
    )

    if (confirmed) {
      await router.push('/login')
    }

    return
  }

  busy.value = true

  const productId = product.value?.id

  try {
    await http.post('/cart/items', {
      optionId: selectedOption.value.id,
      quantity: quantity.value,
    })

    if (product.value?.id === productId) {
      successMessage.value =
        '상품이 장바구니에 추가되었습니다.'
    }
  } catch (error) {
    if (product.value?.id === productId) {
      actionError.value = getError(
        error,
        '장바구니에 상품을 추가하지 못했습니다.'
      )
    }
  } finally {
    busy.value = false
  }
}

async function buyNow() {
  if (
    !canPurchase.value ||
    !product.value ||
    !selectedOption.value
  ) return

  if (!auth.isLoggedIn) {
    const confirmed = window.confirm(
      '로그인이 필요한 기능입니다. 로그인하시겠습니까?'
    )

    if (confirmed) {
      await router.push('/login')
    }

    return
  }

  await router.push({
    path: '/checkout',
    query: {
      mode: 'direct',
      productId: product.value.id,
      optionId: selectedOption.value.id,
      quantity: quantity.value,
    },
  })
}
</script>

<template>
  <main class="detail-page">

    <div class="system-header">
      <span>CoDI* / PRODUCT SYSTEM</span>
      <span>OBJECT INTERFACE / 003</span>
    </div>

    <nav class="breadcrumb">
      <RouterLink to="/">HOME</RouterLink>
      <span>/</span>
      <RouterLink to="/products">PRODUCTS</RouterLink>

      <template v-if="product">
        <span>/</span>

        <RouterLink
          :to="{
            path: '/products',
            query: { categoryId: product.category.id }
          }"
        >
          {{ product.category.name }}
        </RouterLink>
      </template>
    </nav>

    <div v-if="loading" class="state-panel">
      RETRIEVING PRODUCT DATA...
    </div>

    <div v-else-if="errorMessage" class="state-panel">
      <h1>OBJECT NOT AVAILABLE.</h1>

      <p>{{ errorMessage }}</p>

      <RouterLink to="/products" class="back-link">
        ← PRODUCT INDEX
      </RouterLink>
    </div>

    <template v-else-if="product">

      <section class="product-layout">

        <!-- 상품 이미지 -->
        <div class="gallery-section">

          <div class="main-image">

            <img
              v-if="gallery[selectedImage]"
              :src="gallery[selectedImage]"
              :alt="product.name"
            />

            <div v-else class="image-placeholder">
              IMAGE NOT AVAILABLE.
            </div>

            <span class="image-index">
              OBJECT /
              {{ String(product.id).padStart(6, '0') }}
            </span>

            <template v-if="gallery.length > 1">
              <button
                class="image-arrow previous"
                aria-label="이전 이미지"
                @click="changeImage(-1)"
              >
                ←
              </button>

              <button
                class="image-arrow next"
                aria-label="다음 이미지"
                @click="changeImage(1)"
              >
                →
              </button>
            </template>

          </div>

          <div
            v-if="gallery.length > 1"
            class="thumbnail-list"
          >
            <button
              v-for="(image, index) in gallery"
              :key="image"
              class="thumbnail"
              :class="{ selected: selectedImage === index }"
              :aria-label="`상품 이미지 ${index + 1}`"
              :aria-pressed="selectedImage === index"
              @click="selectedImage = index"
            >
              <img :src="image" :alt="product.name" />
            </button>
          </div>

          <div class="gallery-caption">
            <span>PRODUCT DOCUMENTATION</span>

            <span v-if="gallery.length">
              {{ String(selectedImage + 1).padStart(2, '0') }}
              /
              {{ String(gallery.length).padStart(2, '0') }}
            </span>
          </div>

        </div>

        <!-- 상품 구매 정보 -->
        <div class="purchase-section">

          <div class="product-meta">
            <span>
              OBJECT /
              {{ String(product.id).padStart(6, '0') }}
            </span>

            <span
              class="product-status"
              :class="{ available: product.status === 'ON_SALE' }"
            >
              {{
                product.status === 'ON_SALE'
                  ? 'AVAILABLE'
                  : 'UNAVAILABLE'
              }}
            </span>
          </div>

          <p class="brand">{{ product.brand }}</p>

          <h1>{{ product.name }}</h1>

          <div class="price-section">

            <div
              v-if="product.salePrice !== null"
              class="original-price"
            >
              <span>{{ money(product.price) }}</span>

              <strong v-if="discountRate > 0">
                {{ discountRate }}% OFF
              </strong>
            </div>

            <div class="final-price">
              {{ money(product.finalPrice) }}
            </div>

          </div>

          <div
            v-if="product.styleTags.length"
            class="style-tags"
          >
            <span
              v-for="tag in product.styleTags"
              :key="tag.id"
            >
              # {{ tag.name }}
            </span>
          </div>

          <!-- 색상 선택 -->
          <section class="option-section">

            <div class="option-heading">
              <span>01 / COLOR</span>

              <span>
                {{
                  colorLabels[selectedColor] ||
                  selectedColor ||
                  'SELECT COLOR'
                }}
              </span>
            </div>

            <div class="color-list">

              <button
                v-for="color in colors"
                :key="color"
                class="color-button"
                :class="{
                  selected: selectedColor === color,
                  unavailable: !colorAvailable(color)
                }"
                :disabled="busy"
                :aria-pressed="selectedColor === color"
                :aria-label="colorLabels[color] || color"
                @click="selectColor(color)"
              >
                <span
                  class="color-swatch"
                  :style="{
                    backgroundColor:
                      colorMap[color] || '#A9ADB4'
                  }"
                ></span>

                <small>{{ color }}</small>
              </button>

            </div>

            <p v-if="!colors.length" class="muted">
              등록된 색상 옵션이 없습니다.
            </p>

          </section>

          <!-- 사이즈 선택 -->
          <section class="option-section">

            <div class="option-heading">
              <span>02 / SIZE</span>
              <span>{{ selectedSize || 'SELECT SIZE' }}</span>
            </div>

            <div class="size-list">

              <button
                v-for="size in sizes"
                :key="size"
                :disabled="!sizeAvailable(size) || busy"
                :class="{
                  selected: selectedSize === size
                }"
                :aria-pressed="selectedSize === size"
                @click="selectSize(size)"
              >
                {{ size }}
              </button>

            </div>

            <p v-if="!sizes.length" class="muted">
              선택 가능한 사이즈가 없습니다.
            </p>

            <div v-if="selectedOption" class="stock-info">

              <span>
                STOCK / {{ selectedOption.stock }}
              </span>

              <span v-if="selectedOption.extraPrice > 0">
                OPTION + {{ money(selectedOption.extraPrice) }}
              </span>

            </div>

          </section>

          <!-- 맞춤 사이즈 추천 -->
          <section class="fit-panel">

            <div>
              <span class="eyebrow">PERSONAL FIT ANALYSIS</span>

              <h3>FIND YOUR FIT.</h3>

              <p>등록한 신체 정보를 기반으로 사이즈를 확인합니다.</p>
            </div>

            <button
              :disabled="fitLoading"
              @click="checkFit"
            >
              {{ fitLoading ? 'ANALYZING...' : 'CHECK FIT ↗' }}
            </button>

            <div v-if="fitResult" class="fit-result">

              <strong v-if="fitResult.bestSize">
                RECOMMENDED SIZE / {{ fitResult.bestSize }}
              </strong>

              <p>{{ fitResult.message }}</p>

            </div>

            <div v-if="bodyInfoMessage" class="fit-result" role="alert">
              <p>{{ bodyInfoMessage }}</p>

              <RouterLink to="/mypage?tab=profile" class="fit-link">
                신체 정보 입력하기 ↗
              </RouterLink>
            </div>

          </section>

          <!-- 수량 -->
          <section class="quantity-section">

            <span>03 / QUANTITY</span>

            <div class="quantity-control">

              <button
                aria-label="수량 감소"
                :disabled="quantity <= 1 || busy"
                @click="changeQuantity(-1)"
              >
                −
              </button>

              <span>
                {{ String(quantity).padStart(2, '0') }}
              </span>

              <button
                aria-label="수량 증가"
                :disabled="
                  quantity >= maxQuantity ||
                  busy
                "
                @click="changeQuantity(1)"
              >
                +
              </button>

            </div>

          </section>

          <div class="total-section">
            <span>TOTAL PRICE</span>
            <strong>{{ money(totalPrice) }}</strong>
          </div>

          <p
            v-if="actionError"
            class="error-message"
            role="alert"
          >
            {{ actionError }}
          </p>

          <div
            v-if="successMessage"
            class="success-message cart-success"
            role="status"
            >
            <span>{{ successMessage }}</span>

            <RouterLink to="/cart">
                VIEW CART ↗
            </RouterLink>
          </div>

          <div class="purchase-buttons">

            <button
              class="cart-button"
              :disabled="!canPurchase"
              @click="addToCart"
            >
              {{ busy ? 'PROCESSING...' : 'ADD TO CART' }}
            </button>

            <!-- 주문 페이지 구현 후 연결 -->
            <button
                class="buy-button"
                :disabled="!canPurchase"
                @click="buyNow"
                >
                BUY NOW
            </button>

          </div>

          <p
            v-if="product.status !== 'ON_SALE'"
            class="purchase-notice"
          >
            현재 구매할 수 없는 상품입니다.
          </p>

          <p
            v-else-if="!selectedOption"
            class="purchase-notice"
          >
            색상과 사이즈를 선택해 주세요.
          </p>

        </div>

      </section>

      <!-- 상품 설명 및 실측 정보 -->
      <section class="information-section">

        <details open>

          <summary>
            <span>01 / DESCRIPTION</span>
            <span class="expand-icon"></span>
          </summary>

          <div class="information-content">

            <h2>PRODUCT DETAILS.</h2>

            <p class="description">
              {{
                product.description ||
                '등록된 상품 설명이 없습니다.'
              }}
            </p>

          </div>

        </details>

        <details>

          <summary>
            <span>02 / SIZE SPECIFICATION</span>
            <span class="expand-icon"></span>
          </summary>

          <div class="information-content">

            <h2>MEASUREMENTS.</h2>

            <div
              v-if="product.measurements.length"
              class="measurement-wrapper"
            >
              <table>

                <thead>
                  <tr>
                    <th>SIZE</th>
                    <th>어깨</th>
                    <th>가슴</th>
                    <th>허리</th>
                    <th>길이</th>
                  </tr>
                </thead>

                <tbody>
                  <tr
                    v-for="(item, index) in product.measurements"
                    :key="`${item.size}-${index}`"
                    :class="{
                      current: item.size === selectedSize
                    }"
                  >
                    <td>{{ item.size }}</td>
                    <td>{{ item.shoulder ?? '—' }}</td>
                    <td>{{ item.chest ?? '—' }}</td>
                    <td>{{ item.waist ?? '—' }}</td>
                    <td>{{ item.length ?? '—' }}</td>
                  </tr>
                </tbody>

              </table>
            </div>

            <p v-else class="muted">
              등록된 실측 정보가 없습니다.
            </p>

          </div>

        </details>

      </section>

      <div class="detail-footer">

        <RouterLink to="/products">
          [ PRODUCT INDEX ]
        </RouterLink>

        <RouterLink to="/">
          [ HOME ]
        </RouterLink>

      </div>

    </template>

  </main>
</template>

<style scoped>
.detail-page {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;
  --muted: #626871;

  max-width: 1440px;
  margin: 0 auto;
  padding: 36px 40px 80px;
  background: var(--base);
  color: var(--ink);
  box-sizing: border-box;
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
  flex-wrap: wrap;
  gap: 12px;
  padding: 24px 0;
  font-size: 10px;
  letter-spacing: .7px;
  color: var(--muted);
}

a {
  color: inherit;
  text-decoration: none;
}

a:hover {
  text-decoration: underline;
}

button {
  box-sizing: border-box;
  border: 1px solid var(--line);
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  font-family: inherit;
  cursor: pointer;
  transition: background .2s;
}

button:hover {
  background: var(--panel);
}

button:disabled {
  opacity: .35;
  cursor: not-allowed;
}

.product-layout {
  display: grid;
  grid-template-columns:
    minmax(0, 1.2fr)
    minmax(0, .8fr);
  gap: 56px;
  align-items: start;
}

.gallery-section,
.purchase-section {
  min-width: 0;
}

.main-image {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 5;
  overflow: hidden;
  background: var(--panel);
}

.main-image > img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.image-placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 1px;
}

.image-index {
  position: absolute;
  top: 16px;
  left: 16px;
  padding: 8px;
  background: var(--base);
  font-size: 9px;
  letter-spacing: 1px;
}

.image-arrow {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 36px;
  height: 42px;
  background: var(--base);
}

.previous {
  left: 10px;
}

.next {
  right: 10px;
}

.thumbnail-list {
  display: flex;
  gap: 6px;
  margin-top: 8px;
  overflow-x: auto;
}

.thumbnail {
  flex: 0 0 85px;
  padding: 0;
  aspect-ratio: 4 / 5;
  background: var(--panel);
  overflow: hidden;
}

.thumbnail.selected {
  border: 2px solid var(--ink);
}

.thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.gallery-caption {
  display: flex;
  justify-content: space-between;
  padding: 16px 0;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
  font-size: 10px;
  letter-spacing: .8px;
}

.product-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .8px;
}

.product-status {
  padding: 7px 10px;
  background: var(--panel);
  color: var(--muted);
  font-size: 9px;
}

.product-status.available {
  background: var(--dark);
  color: var(--base);
}

.brand {
  margin: 24px 0 10px;
  color: var(--muted);
  font-size: 12px;
  letter-spacing: 1.4px;
}

h1 {
  margin: 0;
  font-size: clamp(26px, 3vw, 44px);
  line-height: 1.2;
  font-weight: 400;
  letter-spacing: -1.5px;
  overflow-wrap: anywhere;
}

.price-section {
  margin: 24px 0;
}

.original-price {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  font-size: 13px;
}

.original-price span {
  text-decoration: line-through;
  color: var(--muted);
}

.original-price strong {
  font-size: 11px;
  font-weight: 500;
}

.final-price {
  font-size: 28px;
  font-weight: 400;
  letter-spacing: -1px;
}

.style-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 24px;
}

.style-tags span {
  padding: 6px 8px;
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 10px;
}

.option-section {
  padding: 20px 0;
  border-top: 1px solid var(--line);
}

.option-heading {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 16px;
  font-size: 10px;
  letter-spacing: .6px;
}

.option-heading span:last-child {
  color: var(--muted);
}

.color-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.color-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  min-width: 66px;
  padding: 9px 6px;
}

.color-button.selected {
  border-color: var(--ink);
  background: var(--panel);
}

.color-button.unavailable {
  opacity: .45;
}

.color-swatch {
  width: 28px;
  height: 28px;
  border: 1px solid var(--line);
}

.color-button small {
  font-size: 8px;
}

.size-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.size-list button {
  flex: 1 0 48px;
  min-height: 44px;
  padding: 10px;
  font-size: 12px;
}

.size-list button.selected {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.size-list button:disabled {
  text-decoration: line-through;
}

.stock-info {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-top: 12px;
  color: var(--muted);
  font-size: 10px;
}

.fit-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 14px;
  padding: 18px;
  margin: 6px 0 22px;
  background: var(--panel);
  border: 1px solid var(--line);
}

.eyebrow {
  color: var(--muted);
  font-size: 9px;
  letter-spacing: .8px;
}

.fit-panel h3 {
  margin: 9px 0;
  font-size: 18px;
  font-weight: 400;
}

.fit-panel p {
  margin: 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.7;
}

.fit-panel button {
  padding: 12px;
  background: var(--dark);
  color: var(--base);
  font-size: 9px;
}

.fit-result {
  grid-column: 1 / -1;
  padding-top: 14px;
  border-top: 1px solid var(--line);
}

.fit-result strong {
  display: block;
  margin-bottom: 8px;
  font-size: 12px;
}

.fit-link {
  display: inline-block;
  margin-top: 8px;
  font-size: 12px;
  text-decoration: underline;
}

.quantity-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 0;
  border-top: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: .6px;
}

.quantity-control {
  display: flex;
  align-items: center;
  border: 1px solid var(--line);
}

.quantity-control button {
  width: 34px;
  height: 34px;
  border: 0;
  font-size: 16px;
}

.quantity-control span {
  min-width: 36px;
  text-align: center;
  font-size: 12px;
}

.total-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 22px 0;
  border-top: 1px solid var(--line);
}

.total-section > span {
  font-size: 10px;
  letter-spacing: .8px;
}

.total-section strong {
  font-size: 25px;
  font-weight: 400;
  letter-spacing: -1px;
}

.purchase-buttons {
  display: grid;
  gap: 5px;
}

.purchase-buttons button {
  width: 100%;
  min-height: 52px;
  font-size: 12px;
  letter-spacing: 1px;
}

.cart-button {
  background: var(--panel);
}

.buy-button {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.purchase-notice,
.muted {
  margin: 12px 0 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.7;
}

.error-message,
.success-message {
  padding: 12px;
  margin: 0 0 12px;
  border: 1px solid var(--line);
  font-size: 12px;
  line-height: 1.6;
}

.error-message {
  color: #A32C2C;
  border-color: #A32C2C;
}

.success-message {
  background: var(--panel);
}

.information-section {
  margin-top: 60px;
}

.information-section details {
  border-top: 1px solid var(--line);
}

.information-section details:last-child {
  border-bottom: 1px solid var(--line);
}

.information-section summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 22px 0;
  font-size: 12px;
  letter-spacing: 1px;
  cursor: pointer;
  list-style: none;
}

summary::-webkit-details-marker {
  display: none;
}

.expand-icon::before {
  content: '+';
  font-size: 18px;
}

details[open] .expand-icon::before {
  content: '−';
}

.information-content {
  padding: 10px 0 30px;
}

.information-content h2 {
  margin: 0 0 20px;
  font-size: 26px;
  font-weight: 400;
  letter-spacing: -.8px;
}

.description {
  color: var(--muted);
  font-size: 14px;
  line-height: 1.9;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.measurement-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

th,
td {
  padding: 16px 10px;
  border: 1px solid var(--line);
  text-align: center;
}

th {
  background: var(--panel);
  font-weight: 400;
}

tr.current {
  background: var(--dark);
  color: var(--base);
}

.detail-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 40px;
  font-size: 11px;
  letter-spacing: .8px;
}

.state-panel {
  padding: 100px 20px;
  text-align: center;
  border: 1px solid var(--line);
  font-size: 12px;
}

.state-panel p {
  color: var(--muted);
  line-height: 1.7;
}

.back-link {
  display: inline-block;
  margin-top: 24px;
  padding: 14px;
  border: 1px solid var(--line);
}

@media (max-width: 1000px) {
  .detail-page {
    padding: 24px;
  }

  .product-layout {
    gap: 28px;
  }
}

@media (max-width: 760px) {
  .detail-page {
    padding: 20px 16px 60px;
  }

  .product-layout {
    grid-template-columns: 1fr;
    gap: 30px;
  }

  .system-header {
    font-size: 8px;
  }

  .information-section {
    margin-top: 36px;
  }
}
.cart-success {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.cart-success a {
  font-size: 10px;
  letter-spacing: .5px;
  text-decoration: underline;
}
@media (min-width: 1025px) {
  .detail-page {
    box-sizing: border-box;
    width: calc(100% - 48px);
    max-width: 1160px;
    margin: 48px auto 64px;
    padding: 26px;
  }
}
</style>

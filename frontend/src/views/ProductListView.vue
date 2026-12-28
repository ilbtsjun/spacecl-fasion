<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import ProductCard from '@/components/ProductCard.vue'
import ProductSkeleton from '@/components/ProductSkeleton.vue'

interface Product {
  id: number
  name: string
  brand: string | null
  finalPrice: number
  thumbnailUrl: string | null
  status: string
}

interface ProductPage {
  items: Product[]
  total: number
  page: number
  pageSize: number
}

const route = useRoute()
const router = useRouter()

const products = ref<Product[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const error = ref('')
const filtersOpen = ref(false)

const activeFilterCount = computed(() =>
  ['brand', 'minPrice', 'maxPrice', 'color', 'size']
    .filter(key => Boolean(route.query[key])).length
)
const retryCount = ref(0)

function retryProducts() {
  retryCount.value++
}

const filters = reactive({
  brand: '',
  minPrice: '',
  maxPrice: '',
  color: '',
  size: '',
  sort: 'new',
})

const keyword = computed(() =>
  String(route.query.keyword ?? '')
)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize.value))
)

// 상품 목록 API 요청
watch(
  [() => route.query, retryCount],
  async ([query], _, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())

    loading.value = true
    error.value = ''

    filters.brand = String(query.brand ?? '')
    filters.minPrice = String(query.minPrice ?? '')
    filters.maxPrice = String(query.maxPrice ?? '')
    filters.color = String(query.color ?? '')
    filters.size = String(query.size ?? '')
    filters.sort = String(query.sort ?? 'new')

    try {
      const { data } = await http.get<ProductPage>(
        '/products',
        {
          signal: controller.signal,
          params: {
            categoryId: query.categoryId || undefined,
            keyword: query.keyword || undefined,
            brand: filters.brand || undefined,
            minPrice: filters.minPrice || undefined,
            maxPrice: filters.maxPrice || undefined,
            color: filters.color || undefined,
            size: filters.size || undefined,
            sort: filters.sort,
            page: query.page || 1,
            pageSize: 20,
          },
        }
      )

      if (controller.signal.aborted) return

      products.value = data.items
      total.value = data.total
      page.value = data.page
      pageSize.value = data.pageSize
    } catch (e) {
      if (!controller.signal.aborted) {
        error.value =
          isAxiosError(e) && e.response?.status === 422
            ? e.response.data.message
            : '상품을 불러오지 못했습니다.'
      }
    } finally {
      if (!controller.signal.aborted) {
        loading.value = false
      }
    }
  },
  { immediate: true }
)

// 필터 적용
function applyFilters() {
  const min = filters.minPrice
  const max = filters.maxPrice

  if (
    min !== '' &&
    max !== '' &&
    Number(min) > Number(max)
  ) {
    alert('최소 가격은 최대 가격보다 클 수 없습니다.')
    return
  }

  router.push({
    path: '/products',
    query: {
      categoryId: route.query.categoryId,
      keyword: route.query.keyword,
      brand: filters.brand || undefined,
      minPrice: filters.minPrice || undefined,
      maxPrice: filters.maxPrice || undefined,
      color: filters.color || undefined,
      size: filters.size || undefined,
      sort: filters.sort,
      page: 1,
    },
  })
}

// 필터 초기화
function resetFilters() {
  Object.assign(filters, {
    brand: '',
    minPrice: '',
    maxPrice: '',
    color: '',
    size: '',
    sort: 'new',
  })

  router.push({
    path: '/products',
    query: {
      categoryId: route.query.categoryId,
      keyword: route.query.keyword,
    },
  })
}

// 페이지 이동
function changePage(nextPage: number) {
  if (nextPage < 1 || nextPage > totalPages.value) return

  router.push({
    path: '/products',
    query: {
      ...route.query,
      page: nextPage,
    },
  })
}
const bannerCategories = ref<{ id: number; name: string }[]>([])

async function loadBannerCategories() {
  try {
    const { data } = await http.get<{ id: number; name: string }[]>('/categories')
    bannerCategories.value = data
  } catch {
    bannerCategories.value = []
  }
}

const selectedCategoryName = computed(() => {
  return bannerCategories.value.find(
    category => String(category.id) === String(route.query.categoryId)
  )?.name || ''
})

const categoryEnglishNames: Record<string, string> = {
  '상의': 'TOP',
  '하의': 'BOTTOM',
  '아우터': 'OUTER',
  '신발': 'SHOES',
  '가방': 'BAG',
  '액세서리': 'ACCESSORIES',
  '악세사리': 'ACCESSORIES',
  '기타': 'ETC'
}

const bannerTitle = computed(() => {
  if (keyword.value) return 'SEARCH RESULTS.'
  if (!route.query.categoryId) return 'ALL PRODUCTS.'

  const name = selectedCategoryName.value

  return name
    ? `${categoryEnglishNames[name] || name.toUpperCase()}.`
    : 'COLLECTION.'
})

const bannerSubtitle = computed(() => {
  if (keyword.value) return `'${keyword.value}' 검색 결과`
  if (!route.query.categoryId) return '전체 상품'

  return selectedCategoryName.value || '카테고리 상품'
})

loadBannerCategories()
function formatFilterPrice(value: string) {
  if (!value) return ''
  return Number(value).toLocaleString('ko-KR')
}

function updateFilterPrice(
  key: 'minPrice' | 'maxPrice',
  event: Event
) {
  const input = event.target as HTMLInputElement
  const digits = input.value.replace(/[^0-9]/g, '')

  filters[key] = digits
    ? String(Number(digits))
    : ''

  input.value = formatFilterPrice(filters[key])
}

function stepFilterPrice(
  key: 'minPrice' | 'maxPrice',
  amount: number
) {
  const current = Number(filters[key]) || 0
  filters[key] = String(Math.max(0, current + amount))
}
</script>

<template>
  <section class="product-list">
    <div class="collection-banner">
      <div class="collection-top">
        <span>SYSTEM 004 / COLLECTION</span>
        <strong>CoDI*</strong>
      </div>

      <div class="collection-title">
        <h1>{{ bannerTitle }}</h1>
        <span class="collection-arrow">↗</span>
      </div>

      <div class="collection-bottom">
        <span>{{ bannerSubtitle }}</span>
        <span>THE COMPLETE INDEX.</span>
      </div>
    </div>


    <!-- 상품 필터 -->
    <div class="filter-toggle-row">
      <button
        type="button"
        class="filter-toggle"
        :aria-expanded="filtersOpen"
        aria-controls="product-filters"
        @click="filtersOpen = !filtersOpen"
      >
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none">
        <path
          d="M3 6H21M6 12H18M10 18H14"
          stroke="currentColor"
          stroke-width="1.5"
        />
      </svg>

      필터
      <span v-if="activeFilterCount">
        ({{ activeFilterCount }})
      </span>
      <span>{{ filtersOpen ? '−' : '+' }}</span>
      </button>
    </div>

    <form
      v-show="filtersOpen"
      id="product-filters"
      class="filters"
      @submit.prevent="applyFilters"
    >
      <input
        v-model="filters.brand"
        placeholder="브랜드"
        aria-label="브랜드"
        maxlength="50"
      />

      <div
        v-for="field in (['minPrice', 'maxPrice'] as const)"
        :key="field"
        class="price-filter"
      >
        <input
          type="text"
          inputmode="numeric"
          :value="formatFilterPrice(filters[field])"
          :placeholder="field === 'minPrice' ? '최소 가격' : '최대 가격'"
          :aria-label="field === 'minPrice' ? '최소 가격' : '최대 가격'"
          @input="updateFilterPrice(field, $event)"
          @keydown.up.prevent="stepFilterPrice(field, 1000)"
          @keydown.down.prevent="stepFilterPrice(field, -1000)"
        />

        <div class="price-arrows">
          <button
            type="button"
            aria-label="1,000원 증가"
            @click="stepFilterPrice(field, 1000)"
          >▴</button>

          <button
            type="button"
            aria-label="1,000원 감소"
            @click="stepFilterPrice(field, -1000)"
          >▾</button>
        </div>
      </div>

      <input
        v-model="filters.color"
        placeholder="색상"
        aria-label="색상"
      />

      <input
        v-model="filters.size"
        placeholder="사이즈"
        aria-label="사이즈"
        maxlength="10"
      />

      <button type="submit">필터 적용</button>

      <button type="button" @click="resetFilters">
        초기화
      </button>
    </form>

    <!-- 상품 수 및 정렬 -->
    <div class="list-toolbar">
      <p>전체 {{ total }}개 상품</p>

      <select
        v-model="filters.sort"
        aria-label="상품 정렬"
        @change="applyFilters"
      >
        <option value="new">최신순</option>
        <option value="popular">인기순</option>
        <option value="price_asc">낮은 가격순</option>
        <option value="price_desc">높은 가격순</option>
      </select>
    </div>

    <!-- 상품 목록 -->
    <div
      v-if="loading"
      class="product-grid"
      role="status"
      aria-label="상품을 불러오는 중입니다."
    >
      <ProductSkeleton
        v-for="n in 10"
        :key="n"
      />
    </div>

    <div v-else-if="error" class="list-state" role="alert">
      <span class="state-label">CoDI* / SYSTEM MESSAGE</span>
      <h2>UNABLE TO LOAD.</h2>
      <p>{{ error }}</p>

      <button
        type="button"
        class="state-button"
        @click="retryProducts"
      >
        다시 시도 ↗
      </button>
    </div>

    <div
      v-else-if="products.length === 0"
      class="list-state"
    >
      <span class="state-label">CoDI* / PRODUCT INDEX</span>
      <h2>NO RESULTS.</h2>
      <p>검색 조건에 맞는 상품이 없습니다.</p>

      <RouterLink to="/products" class="state-button">
        전체 상품 보기 ↗
      </RouterLink>
    </div>

    <div v-else class="product-grid">
      <div
        v-for="product in products"
        :key="product.id"
      >
        <RouterLink
          :to="`/products/${product.id}`"
          class="product-link"
        >
          <ProductCard
            :name="product.name"
            :brand="product.brand ?? undefined"
            :price="product.finalPrice"
            :image-url="product.thumbnailUrl ?? undefined"
          />
        </RouterLink>

        <span
          v-if="product.status === 'SOLD_OUT'"
          class="sold-out"
        >
          품절
        </span>
      </div>
    </div>

    <!-- 페이지네이션 -->
    <div
      v-if="!loading && !error && totalPages > 1"
      class="pagination"
    >
      <button
        :disabled="page === 1"
        @click="changePage(page - 1)"
      >
        이전
      </button>

      <button
        v-for="num in totalPages"
        :key="num"
        :class="{ active: page === num }"
        @click="changePage(num)"
      >
        {{ num }}
      </button>

      <button
        :disabled="page === totalPages"
        @click="changePage(page + 1)"
      >
        다음
      </button>
    </div>
  </section>
</template>

<style scoped>
.product-list {
  max-width: 1440px;
  margin: 0 auto;
  padding: 64px 32px 100px;
  color: #111;
}

.list-heading {
  margin-bottom: 32px;
}

.list-heading h1 {
  font-size: 42px;
  font-weight: 800;
  letter-spacing: -2px;
  margin: 0 0 8px;
}

.list-heading p {
  color: #777;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding: 20px 0;
  border-top: 1px solid #ddd;
  border-bottom: 1px solid #ddd;
}

.filters input {
  width: 130px;
  min-width: 0;
  padding: 10px;
  border: 1px solid #ddd;
  background: #fff;
  color: #111;
}

.filters button {
  padding: 10px 18px;
  background: #111;
  color: #fff;
  border: 1px solid #111;
  cursor: pointer;
}

.filters button[type='button'] {
  background: #fff;
  color: #111;
}

.list-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 28px 0;
}

.list-toolbar select {
  padding: 10px;
  border: 1px solid #ddd;
  color: #111;
  background: #fff;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 36px 20px;
}

.sold-out {
  display: inline-block;
  margin-top: 8px;
  font-size: 12px;
  color: #888;
}

.message {
  padding: 100px 0;
  text-align: center;
  color: #777;
}

.pagination {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 60px;
}

.pagination button {
  min-width: 36px;
  height: 36px;
  border: 1px solid #ddd;
  background: #fff;
  color: #111;
  cursor: pointer;
}

.pagination button.active {
  background: #111;
  color: #fff;
  border-color: #111;
}

.pagination button:disabled {
  opacity: 0.3;
  cursor: default;
}

@media (max-width: 1024px) {
  .product-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .product-list {
    padding: 32px 16px 60px;
  }

  .product-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.product-link {
  display: block;
  color: inherit;
  text-decoration: none;
  cursor: pointer;
}

/* SYSTEM 004 / EDITORIAL COLLECTION */

.product-list {
  box-sizing: border-box;
  width: calc(100% - 64px);
  max-width: 1440px;
  margin: 48px auto 80px;
  padding: 28px 28px 64px;
  background: #F4F5F7;
  color: #15171A;
}

.list-heading {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 200px;
  padding: 32px;
  margin-bottom: 24px;
  overflow: hidden;
  background:
    linear-gradient(
      90deg,
      #DFE3E8 0%,
      #DFE3E8 30%,
      transparent 85%
    ),
    linear-gradient(
      145deg,
      #C5CAD1 10%,
      #F4F5F7 42%,
      #BFC5CD 43%,
      #E5E8EC 65%,
      #C5CAD1 66%,
      #F4F5F7 100%
    );
}

.heading-content {
  position: relative;
  z-index: 1;
  min-width: 0;
}

.system-label {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
  font-size: 11px;
  letter-spacing: 1.5px;
}

.system-label::after {
  content: '';
  width: 100px;
  height: 1px;
  background: #626871;
}

.list-heading h1 {
  margin: 0 0 14px;
  font-size: clamp(32px, 5vw, 64px);
  font-weight: 700;
  letter-spacing: -.055em;
  line-height: 1.05;
}

.list-heading p {
  margin: 0;
  color: #626871;
  font-size: 14px;
  overflow-wrap: anywhere;
}

/* 필터 */

.filter-toggle-row {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
}

.filter-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-width: 120px;
  min-height: 40px;
  padding: 8px 18px;
  border: 1px solid #A9ADB4;
  border-radius: 30px;
  background: transparent;
  color: #15171A;
  font-size: 13px;
  cursor: pointer;
  transition: background-color .2s, border-color .2s;
}

.filter-toggle:hover {
  background: #DFE3E8;
  border-color: #626871;
}

.filters {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
  padding: 24px;
  border: 1px solid #A9ADB4;
  background: #DFE3E8;
}

.filters input {
  box-sizing: border-box;
  width: 100%;
  height: 46px;
  padding: 12px;
  border: 1px solid #A9ADB4;
  border-radius: 0;
  background: #F4F5F7;
  color: #15171A;
  font-size: 13px;
}

.filters button {
  min-height: 44px;
  border-radius: 0;
  background: #181B20;
  color: #fff;
  transition: background-color .2s;
}

.filters button:hover {
  background: #30353D;
}

.filters button[type='button'] {
  border-color: #A9ADB4;
  background: transparent;
  color: #15171A;
}

.filters button[type='button']:hover {
  background: #F4F5F7;
}

/* 상품 수 및 정렬 */

.list-toolbar {
  margin: 0 0 28px;
  padding: 12px 0 20px;
  border-bottom: 1px solid #A9ADB4;
}

.list-toolbar p {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
}

.list-toolbar select {
  padding: 10px 14px;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: #15171A;
  font-size: 13px;
  cursor: pointer;
}

/* 상품 그리드 */

.product-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 24px 12px;
}

.product-grid > div {
  position: relative;
  min-width: 0;
}

.product-link {
  height: 100%;
}

.product-link :deep(.product-card) {
  box-sizing: border-box;
  height: 100%;
  border: 1px solid #CDD1D6;
  background: #F4F5F7;
  transition: border-color .2s, background-color .2s;
}

.product-link:hover :deep(.product-card) {
  border-color: #626871;
  background: #DFE3E8;
}

.product-link :deep(.product-image) {
  background: #E5E8EC;
  border-bottom: 1px solid #CDD1D6;
}

.product-link :deep(.product-image img) {
  transform: none;
  transition: none;
}

.product-link :deep(.product-info) {
  padding: 14px;
}

.product-link :deep(.product-brand) {
  margin: 0 0 7px;
  color: #626871;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: .6px;
  text-transform: uppercase;
}

.product-link :deep(.product-name) {
  margin: 0 0 10px;
  font-size: 13px;
  line-height: 1.5;
  min-height: 39px;
}

.product-link :deep(.product-price) {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -.5px;
}

.sold-out {
  position: absolute;
  top: 10px;
  left: 10px;
  margin: 0;
  padding: 6px 10px;
  background: #181B20;
  color: #fff;
  font-size: 11px;
  pointer-events: none;
}

.pagination button {
  border-color: #A9ADB4;
  border-radius: 0;
  background: transparent;
}

.pagination button:hover:not(:disabled):not(.active) {
  background: #DFE3E8;
}

.pagination button.active {
  background: #181B20;
  color: #fff;
}

.product-list button:focus-visible,
.product-list input:focus-visible,
.product-list select:focus-visible,
.product-list a:focus-visible {
  outline: 2px solid #626871;
  outline-offset: 3px;
}

@media (max-width: 1024px) {
  .product-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .filters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .product-list {
    width: calc(100% - 24px);
    margin: 24px auto 48px;
    padding: 12px 12px 40px;
  }

  .list-heading {
    min-height: 150px;
    padding: 20px;
  }

  .system-label {
    font-size: 9px;
    gap: 10px;
  }

  .system-label::after {
    width: 40px;
  }

  .product-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px 8px;
  }

  .filters {
    padding: 12px;
    gap: 8px;
  }

  .product-link :deep(.product-info) {
    padding: 10px;
  }

  .product-link :deep(.product-price) {
    font-size: 14px;
  }
}
.collection-banner {
  background: #181B20 !important;
  background-image: none !important;
  color: #F4F5F7 !important;
  padding: 28px 36px;
  margin-bottom: 32px;
  border: none;
}

.collection-banner::before,
.collection-banner::after {
  display: none !important;
}

.collection-banner h1 {
  color: #F4F5F7 !important;
  font-size: clamp(30px, 5vw, 76px);
  font-weight: 700;
  letter-spacing: -0.055em;
}

.collection-top,
.collection-bottom,
.collection-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.collection-top {
  font-size: 12px;
  letter-spacing: 1.5px;
}

.collection-top strong {
  font-size: 24px;
}

.collection-title {
  padding: 32px 0 28px;
}

.collection-arrow {
  color: #A9ADB4;
  font-size: 42px;
}

.collection-bottom {
  border-top: 1px solid #626871;
  padding-top: 18px;
  font-size: 12px;
}

.collection-top span,
.collection-bottom span:last-child {
  color: #A9ADB4;
}
/* Compact product collection */
@media (min-width: 1025px) {
  .product-list {
    box-sizing: border-box;
    width: calc(100% - 48px);
    max-width: 1160px;
    margin: 48px auto 64px;
    padding: 26px;
  }

  .collection-banner {
    padding: 24px 28px;
    margin-bottom: 26px;
  }

  .collection-banner h1 {
    font-size: clamp(30px, 4vw, 60px);
  }

  .collection-title {
    padding: 26px 0 22px;
  }

  .collection-arrow {
    font-size: 36px;
  }
}
.price-filter {
  position: relative;
  min-width: 0;
}

.filters .price-filter input {
  box-sizing: border-box;
  width: 100%;
  height: 100%;
  padding-right: 36px;
}

.price-arrows {
  position: absolute;
  top: 50%;
  right: 10px;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
}

.filters .price-arrows button[type="button"] {
  width: 20px;
  height: 12px;
  min-height: 0;
  padding: 0;
  margin: 0;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #626871;
  font-size: 12px;
  line-height: 12px;
  cursor: pointer;
}

.filters .price-arrows button[type="button"]:hover {
  background: transparent;
  color: #15171A;
}
.filters .price-arrows button[type="button"] {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 16px;
  font-size: 0;
  color: #626871;
  background: transparent;
}

.price-arrows button::before {
  content: '';
  display: block;
  width: 6px;
  height: 6px;
  border-top: 1.5px solid currentColor;
  border-right: 1.5px solid currentColor;
}

.price-arrows button:first-child::before {
  transform: translateY(2px) rotate(-45deg);
}

.price-arrows button:last-child::before {
  transform: translateY(-2px) rotate(135deg);
}

.price-arrows {
  right: 12px;
  gap: 2px;
}
.product-list {
  border-radius: 24px;
}
.list-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  padding: 40px 20px;
  background: #f4f5f7;
  border: 1px solid #a9adb4;
  text-align: center;
}

.state-label {
  font-size: 10px;
  letter-spacing: 2px;
  color: #626871;
}

.list-state h2 {
  margin: 20px 0 12px;
  font-size: clamp(28px, 4vw, 42px);
  font-weight: 800;
  letter-spacing: -1.5px;
  color: #181b20;
}

.list-state p {
  font-size: 14px;
  color: #626871;
}

.state-button {
  display: inline-block;
  margin-top: 28px;
  padding: 14px 28px;
  background: #181b20;
  border: 1px solid #181b20;
  color: #f4f5f7;
  font-size: 12px;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.3s, color 0.3s;
}

.state-button:hover {
  background: #dfe3e8;
  color: #181b20;
}
</style>
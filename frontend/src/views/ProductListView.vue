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
</script>

<template>
  <section class="product-list">
    <div class="list-heading">
      <h1>PRODUCTS.</h1>

      <p v-if="keyword">
        '{{ keyword }}' 검색 결과
      </p>
      <p v-else>상품 목록</p>
    </div>

    <!-- 상품 필터 -->
    <form class="filters" @submit.prevent="applyFilters">
      <input
        v-model="filters.brand"
        placeholder="브랜드"
        aria-label="브랜드"
        maxlength="50"
      />

      <input
        v-model="filters.minPrice"
        type="number"
        min="0"
        placeholder="최소 가격"
        aria-label="최소 가격"
      />

      <input
        v-model="filters.maxPrice"
        type="number"
        min="0"
        placeholder="최대 가격"
        aria-label="최대 가격"
      />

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
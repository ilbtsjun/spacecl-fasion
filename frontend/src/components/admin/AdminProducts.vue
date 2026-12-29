
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

type Status = 'ON_SALE' | 'SOLD_OUT' | 'HIDDEN'
type Gender = 'M' | 'F' | 'U'

interface Product {
  id: number
  name: string
  brand: string
  categoryName: string
  price: number
  salePrice: number | null
  status: Status
  thumbnailUrl: string | null
  totalStock: number
  createdAt: string
}

interface Category {
  id: number
  name: string
  children?: Category[]
}

interface Tag {
  id: number
  name: string
}

interface ProductOption {
  id: number
  color: string
  size: string
  stock: number
  extraPrice: number
  soldOut: boolean
}

interface ProductImage {
  id: number
  imageUrl: string
  sortOrder: number
}

interface ProductDetail {
  id: number
  name: string
  brand: string
  gender: Gender
  price: number
  salePrice: number | null
  description: string
  status: Status
  category: Category
  images: ProductImage[]
  options: ProductOption[]
  styleTags: Tag[]
}

interface ProductPage {
  items: Product[]
  total: number
  page: number
  pageSize: number
}

interface ProductForm {
  categoryId: number | ''
  name: string
  brand: string
  gender: Gender
  description: string
  price: number | ''
  salePrice: number | ''
  styleTagIds: number[]
}

const products = ref<Product[]>([])
const categories = ref<Category[]>([])
const tags = ref<Tag[]>([])

const loading = ref(false)
const busy = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const keyword = ref('')
const status = ref<Status | ''>('')
const categoryFilter = ref<number | ''>('')

const page = ref(1)
const pageSize = 10
const total = ref(0)

const totals = ref({
  all: 0,
  onSale: 0,
  soldOut: 0,
  hidden: 0,
})

const mode = ref<'list' | 'create' | 'edit'>('list')
const selected = ref<ProductDetail | null>(null)
const imageFile = ref<File | null>(null)
const imageInput = ref<HTMLInputElement | null>(null)

const statusLabels: Record<Status, string> = {
  ON_SALE: '판매 중',
  SOLD_OUT: '품절',
  HIDDEN: '숨김',
}

const colors = [
  'BLACK', 'WHITE', 'GRAY', 'NAVY',
  'BLUE', 'SKYBLUE', 'BEIGE', 'BROWN',
  'KHAKI', 'GREEN', 'RED', 'PINK',
  'YELLOW', 'PURPLE', 'ORANGE', 'IVORY',
]

function emptyForm(): ProductForm {
  return {
    categoryId: '',
    name: '',
    brand: '',
    gender: 'U',
    description: '',
    price: '',
    salePrice: '',
    styleTagIds: [],
  }
}

const form = ref<ProductForm>(emptyForm())

const newOption = ref({
  color: 'BLACK',
  size: '',
  stock: 0,
  extraPrice: 0,
})

function flattenCategories(
  items: Category[],
  prefix = '',
): Category[] {
  return items.flatMap(item => {
    const name = prefix + item.name

    return [
      { id: item.id, name },
      ...flattenCategories(
        item.children ?? [],
        name + ' / ',
      ),
    ]
  })
}

const categoryOptions = computed(() =>
  flattenCategories(categories.value)
)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

const metrics = computed(() => [
  { label: 'TOTAL', value: totals.value.all },
  { label: 'ON SALE', value: totals.value.onSale },
  { label: 'SOLD OUT', value: totals.value.soldOut },
  { label: 'HIDDEN', value: totals.value.hidden },
])

function money(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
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
          : '요청에 실패했습니다. 입력값을 확인해 주세요.'
      )
  } else {
    errorMessage.value = '작업을 처리하지 못했습니다.'
  }
}

async function fetchProducts() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<ProductPage>(
      '/admin/products',
      {
        params: {
          page: page.value,
          pageSize,
          keyword: keyword.value.trim() || undefined,
          status: status.value || undefined,
          categoryId: categoryFilter.value || undefined,
        },
      },
    )

    products.value = data.items
    total.value = data.total

    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await fetchProducts()
    }
  } catch (error) {
    products.value = []
    total.value = 0
    showError(error)
  } finally {
    loading.value = false
  }
}

async function fetchTotals() {
  const states = [
    undefined,
    'ON_SALE',
    'SOLD_OUT',
    'HIDDEN',
  ] as const

  const results = await Promise.all(
    states.map(state =>
      http.get<ProductPage>('/admin/products', {
        params: {
          page: 1,
          pageSize: 1,
          status: state,
        },
      })
    )
  )

  totals.value = {
    all: results[0]?.data.total ?? 0,
    onSale: results[1]?.data.total ?? 0,
    soldOut: results[2]?.data.total ?? 0,
    hidden: results[3]?.data.total ?? 0,
  }
}

async function loadReferences() {
  const [categoryResult, tagResult] =
    await Promise.all([
      http.get<Category[]>('/categories'),
      http.get<Tag[]>('/style-tags'),
    ])

  categories.value = categoryResult.data
  tags.value = tagResult.data
}

async function initialize() {
  try {
    await Promise.all([
      loadReferences(),
      fetchTotals(),
      fetchProducts(),
    ])
  } catch (error) {
    showError(error)
  }
}

function searchProducts() {
  page.value = 1
  fetchProducts()
}

function resetFilters() {
  keyword.value = ''
  status.value = ''
  categoryFilter.value = ''
  searchProducts()
}

function changePage(next: number) {
  if (next < 1 || next > totalPages.value) return

  page.value = next
  fetchProducts()
}

function openCreate() {
  clearMessages()

  selected.value = null
  form.value = emptyForm()
  imageFile.value = null
  mode.value = 'create'

  window.scrollTo({ top: 0 })
}

const savedStock = new Map<number, number>()

function applyDetail(data: ProductDetail) {
  selected.value = data
  data.options.forEach(o => savedStock.set(o.id, o.stock))

  form.value = {
    categoryId: data.category.id,
    name: data.name,
    brand: data.brand,
    gender: data.gender,
    description: data.description,
    price: data.price,
    salePrice: data.salePrice ?? '',
    styleTagIds: data.styleTags.map(tag => tag.id),
  }
}

async function openEdit(id: number) {
  if (busy.value) return

  clearMessages()
  busy.value = true

  try {
    const { data } = await http.get<ProductDetail>(
      `/admin/products/${id}`,
    )

    applyDetail(data)
    imageFile.value = null
    mode.value = 'edit'

    window.scrollTo({ top: 0 })
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function backToList() {
  if (busy.value) return

  clearMessages()
  mode.value = 'list'
  selected.value = null
  imageFile.value = null

  await fetchProducts()

  try {
    await fetchTotals()
  } catch (error) {
    showError(error)
  }

  window.scrollTo({ top: 0 })
}

function toggleTag(id: number) {
  const ids = form.value.styleTagIds

  if (ids.includes(id)) {
    form.value.styleTagIds =
      ids.filter(item => item !== id)
  } else if (ids.length < 5) {
    ids.push(id)
  }
}

function validInteger(value: unknown) {
  return (
    typeof value === 'number' &&
    Number.isInteger(value) &&
    value >= 0
  )
}

async function saveProduct() {
  if (busy.value) return

  clearMessages()

  const f = form.value

  if (
    !f.categoryId ||
    !f.name.trim() ||
    !f.brand.trim() ||
    !f.gender
  ) {
    errorMessage.value =
      '상품명, 브랜드, 카테고리, 성별을 확인해 주세요.'
    return
  }

  if (!validInteger(f.price)) {
    errorMessage.value = '정가를 올바르게 입력해 주세요.'
    return
  }

  if (
    f.salePrice !== '' &&
    (
      !validInteger(f.salePrice) ||
      Number(f.salePrice) >= Number(f.price)
    )
  ) {
    errorMessage.value =
      '할인가는 정가보다 낮은 금액이어야 합니다.'
    return
  }

  const payload = {
    categoryId: f.categoryId,
    name: f.name.trim(),
    brand: f.brand.trim(),
    gender: f.gender,
    description: f.description,
    price: Number(f.price),
    salePrice:
      f.salePrice === '' ? null : Number(f.salePrice),
    styleTagIds: f.styleTagIds,
  }

  busy.value = true

  try {
    const response = selected.value
      ? await http.put<ProductDetail>(
          `/admin/products/${selected.value.id}`,
          payload,
        )
      : await http.post<ProductDetail>(
          '/admin/products',
          payload,
        )

    applyDetail(response.data)

    mode.value = 'edit'
    successMessage.value = '상품 정보가 저장되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function hideProduct() {
  if (!selected.value || busy.value) return

  if (
    !window.confirm(
      '이 상품을 쇼핑몰에서 숨김 처리하시겠습니까?',
    )
  ) return

  clearMessages()
  busy.value = true

  try {
    await http.delete(
      `/admin/products/${selected.value.id}`,
    )

    selected.value.status = 'HIDDEN'
    successMessage.value = '상품이 숨김 처리되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function showProduct() {
  if (!selected.value || busy.value) return

  if (
    !window.confirm(
      '이 상품을 쇼핑몰에 다시 표시하시겠습니까?',
    )
  ) return

  clearMessages()
  busy.value = true

  try {
    const { data } = await http.post<ProductDetail>(
      `/admin/products/${selected.value.id}/show`,
    )

    selected.value.status = data.status
    successMessage.value =
      data.status === 'SOLD_OUT'
        ? '숨김이 해제되었습니다. 재고가 없어 품절로 표시됩니다.'
        : '숨김이 해제되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

function selectImage(event: Event) {
  const input = event.target as HTMLInputElement

  imageFile.value = input.files?.[0] ?? null
}

async function uploadImage() {
  if (
    !selected.value ||
    !imageFile.value ||
    busy.value
  ) return

  clearMessages()
  busy.value = true

  const data = new FormData()
  data.append('file', imageFile.value)

  try {
    const response = await http.post<ProductImage>(
      `/admin/products/${selected.value.id}/images`,
      data,
    )

    selected.value.images.push(response.data)

    imageFile.value = null

    if (imageInput.value) {
      imageInput.value.value = ''
    }

    successMessage.value = '이미지가 등록되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function deleteImage(id: number) {
  if (!selected.value || busy.value) return

  if (
    !window.confirm(
      '이 이미지를 삭제하시겠습니까? 되돌릴 수 없습니다.',
    )
  ) return

  clearMessages()
  busy.value = true

  try {
    await http.delete(
      `/admin/products/${selected.value.id}/images/${id}`,
    )

    selected.value.images = selected.value.images.filter(
      image => image.id !== id,
    )

    successMessage.value = '이미지가 삭제되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function addOption() {
  if (!selected.value || busy.value) return

  clearMessages()

  const option = newOption.value

  if (
    !option.size.trim() ||
    !validInteger(option.stock) ||
    !validInteger(option.extraPrice)
  ) {
    errorMessage.value =
      '사이즈, 재고, 추가 금액을 확인해 주세요.'
    return
  }

  busy.value = true

  try {
    const { data } = await http.post<ProductOption>(
      `/admin/products/${selected.value.id}/options`,
      {
        ...option,
        size: option.size.trim(),
      },
    )

    selected.value.options.push(data)
    savedStock.set(data.id, data.stock)

    newOption.value = {
      color: 'BLACK',
      size: '',
      stock: 0,
      extraPrice: 0,
    }

    successMessage.value = '상품 옵션이 추가되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

async function updateOption(option: ProductOption) {
  if (busy.value) return

  clearMessages()

  if (
    !validInteger(option.stock) ||
    !validInteger(option.extraPrice)
  ) {
    errorMessage.value =
      '재고와 추가 금액은 0 이상의 정수여야 합니다.'
    return
  }

  busy.value = true

  try {
    const { data } = await http.patch<ProductOption>(
      `/admin/options/${option.id}`,
      {
        extraPrice: option.extraPrice,
        ...(option.stock !== savedStock.get(option.id) && {
          stock: option.stock,
          expectedStock: savedStock.get(option.id),
        }),
      },
    )

    Object.assign(option, data)
    savedStock.set(data.id, data.stock)

    successMessage.value = '재고 정보가 저장되었습니다.'
  } catch (error) {
    showError(error)
  } finally {
    busy.value = false
  }
}

onMounted(initialize)
</script>

<template>
  <section class="products-module">

    <header class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 02 / INVENTORY CONTROL
        </span>

        <h1>PRODUCTS.</h1>

        <p>상품 등록 및 재고 관리</p>
      </div>

      <button
        v-if="mode === 'list'"
        class="primary-button"
        :disabled="busy || loading"
        @click="openCreate"
      >
        + NEW PRODUCT
      </button>

      <button
        v-else
        :disabled="busy"
        @click="backToList"
      >
        ← PRODUCT INDEX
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

    <!-- 상품 목록 -->
    <template v-if="mode === 'list'">

      <div class="metric-grid">
        <article
          v-for="metric in metrics"
          :key="metric.label"
          class="metric-card"
        >
          <span>{{ metric.label }}</span>

          <strong>
            {{ String(metric.value).padStart(3, '0') }}
          </strong>
        </article>
      </div>

      <form
        class="filter-panel"
        @submit.prevent="searchProducts"
      >
        <input
          v-model="keyword"
          maxlength="50"
          placeholder="상품명 / 브랜드 검색"
          aria-label="상품 검색"
        />

        <select
          v-model="categoryFilter"
          aria-label="카테고리"
          :disabled="loading"
          @change="searchProducts"
        >
          <option value="">ALL CATEGORY</option>

          <option
            v-for="category in categoryOptions"
            :key="category.id"
            :value="category.id"
          >
            {{ category.name }}
          </option>
        </select>

        <select
          v-model="status"
          aria-label="판매 상태"
          :disabled="loading"
          @change="searchProducts"
        >
          <option value="">ALL STATUS</option>
          <option value="ON_SALE">판매 중</option>
          <option value="SOLD_OUT">품절</option>
          <option value="HIDDEN">숨김</option>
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
        <span>PRODUCT INDEX</span>
        <span>{{ total }} RESULTS</span>
      </div>

      <div v-if="loading" class="empty-state">
        RETRIEVING PRODUCT DATA...
      </div>

      <div
        v-else-if="!products.length"
        class="empty-state"
      >
        NO PRODUCTS FOUND.

        <p>등록된 상품 또는 검색 결과가 없습니다.</p>
      </div>

      <div v-else class="product-list">

        <article
          v-for="product in products"
          :key="product.id"
          class="product-row"
        >
          <div class="thumbnail">
            <img
              v-if="product.thumbnailUrl"
              :src="product.thumbnailUrl"
              :alt="product.name"
              loading="lazy"
            />

            <span v-else>NO IMG</span>
          </div>

          <div class="product-info">
            <span class="eyebrow">
              PRODUCT /
              {{ String(product.id).padStart(4, '0') }}
            </span>

            <strong>{{ product.name }}</strong>

            <small>
              {{ product.brand }} /
              {{ product.categoryName }}
            </small>
          </div>

          <div class="price-info">
            <del v-if="product.salePrice !== null">
              {{ money(product.price) }}
            </del>

            <strong>
              {{ money(product.salePrice ?? product.price) }}
            </strong>
          </div>

          <div class="stock-info">
            <small>STOCK</small>
            <strong>{{ product.totalStock }}</strong>
          </div>

          <div class="status-info">
            <span
              class="status-label"
              :class="product.status.toLowerCase()"
            >
              {{ product.status }}
            </span>

            <small>
              {{ statusLabels[product.status] }}
            </small>
          </div>

          <button
            :disabled="busy"
            @click="openEdit(product.id)"
          >
            EDIT ↗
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

    <!-- 상품 등록 및 수정 -->
    <template v-else>

      <div class="editor-title">
        <span class="eyebrow">
          PRODUCT CONFIGURATION
        </span>

        <h2>
          {{
            mode === 'create'
              ? 'NEW PRODUCT.'
              : `PRODUCT / ${selected?.id}`
          }}
        </h2>

        <span v-if="selected">
          STATUS / {{ selected.status }}
        </span>
      </div>

      <form
        class="panel"
        @submit.prevent="saveProduct"
      >
        <div class="panel-heading">
          <span>01 / BASIC INFORMATION</span>
          <h2>PRODUCT DATA.</h2>
        </div>

        <div class="form-grid">

          <label>
            PRODUCT NAME / 상품명
            <input
              v-model="form.name"
              required
              maxlength="100"
            />
          </label>

          <label>
            BRAND / 브랜드
            <input
              v-model="form.brand"
              required
              maxlength="50"
            />
          </label>

          <label>
            CATEGORY / 카테고리
            <select
              v-model="form.categoryId"
              required
            >
              <option value="" disabled>
                카테고리 선택
              </option>

              <option
                v-for="category in categoryOptions"
                :key="category.id"
                :value="category.id"
              >
                {{ category.name }}
              </option>
            </select>
          </label>

          <label>
            GENDER / 성별
            <select v-model="form.gender" required>
              <option value="U">UNISEX / 공용</option>
              <option value="M">MEN / 남성</option>
              <option value="F">WOMEN / 여성</option>
            </select>
          </label>

          <label>
            PRICE / 정가
            <input
              v-model.number="form.price"
              type="number"
              min="0"
              step="1"
              required
            />
          </label>

          <label>
            SALE PRICE / 할인가
            <input
              v-model.number="form.salePrice"
              type="number"
              min="0"
              step="1"
              placeholder="할인 없으면 비워두기"
            />
          </label>

          <label class="full-width">
            DESCRIPTION / 상품 설명
            <textarea
              v-model="form.description"
              maxlength="2000"
              rows="6"
            />
          </label>

        </div>

        <div class="tag-section">
          <div class="tag-heading">
            <span>STYLE TAGS / 스타일 태그</span>
            <span>{{ form.styleTagIds.length }} / 5</span>
          </div>

          <div class="tag-grid">
            <button
              v-for="tag in tags"
              :key="tag.id"
              type="button"
              :class="{
                active: form.styleTagIds.includes(tag.id)
              }"
              :disabled="
                form.styleTagIds.length >= 5 &&
                !form.styleTagIds.includes(tag.id)
              "
              @click="toggleTag(tag.id)"
            >
              {{ tag.name }}
            </button>
          </div>
        </div>

        <button
          type="submit"
          class="primary-button full-button"
          :disabled="busy"
        >
          {{ busy ? 'PROCESSING...' : 'SAVE PRODUCT ↗' }}
        </button>
      </form>

      <div v-if="!selected" class="empty-state">
        SAVE PRODUCT DATA FIRST.

        <p>
          상품 기본 정보를 저장하면 이미지와 옵션을
          추가할 수 있습니다.
        </p>
      </div>

      <template v-if="selected">

        <!-- 이미지 관리 -->
        <section class="panel">
          <div class="panel-heading">
            <span>02 / VISUAL ASSETS</span>
            <h2>PRODUCT IMAGES.</h2>
          </div>

          <div class="image-grid">

            <div
              v-for="image in selected.images"
              :key="image.id"
              class="image-card"
            >
              <img
                :src="image.imageUrl"
                :alt="selected.name"
              />

              <span>
                IMAGE / {{ image.id }}
              </span>

              <button
                :disabled="busy"
                :aria-label="`이미지 ${image.id} 삭제`"
                @click="deleteImage(image.id)"
              >
                DELETE
              </button>
            </div>

            <div
              v-if="!selected.images.length"
              class="image-placeholder"
            >
              NO IMAGE
            </div>

          </div>

          <div class="upload-panel">
            <input
              ref="imageInput"
              type="file"
              accept="image/*"
              :disabled="busy"
              @change="selectImage"
            />

            <button
              class="primary-button"
              :disabled="!imageFile || busy"
              @click="uploadImage"
            >
              UPLOAD ↗
            </button>
          </div>
        </section>

        <!-- 옵션 및 재고 관리 -->
        <section class="panel">
          <div class="panel-heading">
            <span>03 / STOCK CONTROL</span>
            <h2>OPTIONS & INVENTORY.</h2>
          </div>

          <div
            v-if="!selected.options.length"
            class="empty-state"
          >
            NO OPTIONS REGISTERED.
          </div>

          <div v-else class="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>COLOR</th>
                  <th>SIZE</th>
                  <th>STOCK</th>
                  <th>EXTRA PRICE</th>
                  <th>STATUS</th>
                  <th>ACTION</th>
                </tr>
              </thead>

              <tbody>
                <tr
                  v-for="option in selected.options"
                  :key="option.id"
                >
                  <td>{{ option.color }}</td>
                  <td>{{ option.size }}</td>

                  <td>
                    <input
                      v-model.number="option.stock"
                      type="number"
                      min="0"
                      step="1"
                      aria-label="재고 수량"
                    />
                  </td>

                  <td>
                    <input
                      v-model.number="option.extraPrice"
                      type="number"
                      min="0"
                      step="1"
                      aria-label="추가 금액"
                    />
                  </td>

                  <td>
                    {{
                      option.soldOut
                        ? 'SOLD OUT'
                        : 'AVAILABLE'
                    }}
                  </td>

                  <td>
                    <button
                      :disabled="busy"
                      @click="updateOption(option)"
                    >
                      SAVE
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <form
            class="option-form"
            @submit.prevent="addOption"
          >
            <span class="eyebrow">
              + ADD NEW OPTION
            </span>

            <div class="form-grid">
              <label>
                COLOR / 색상

                <select v-model="newOption.color">
                  <option
                    v-for="color in colors"
                    :key="color"
                    :value="color"
                  >
                    {{ color }}
                  </option>
                </select>
              </label>

              <label>
                SIZE / 사이즈

                <input
                  v-model="newOption.size"
                  maxlength="10"
                  placeholder="S / M / L / 240"
                  required
                />
              </label>

              <label>
                STOCK / 재고

                <input
                  v-model.number="newOption.stock"
                  type="number"
                  min="0"
                  step="1"
                  required
                />
              </label>

              <label>
                EXTRA PRICE / 추가 금액

                <input
                  v-model.number="newOption.extraPrice"
                  type="number"
                  min="0"
                  step="1"
                  required
                />
              </label>
            </div>

            <button
              class="primary-button full-button"
              type="submit"
              :disabled="busy"
            >
              ADD OPTION ↗
            </button>
          </form>
        </section>

        <!-- 상품 숨김 -->
        <section class="visibility-panel">
          <div>
            <span class="eyebrow">
              04 / VISIBILITY CONTROL
            </span>

            <h2>PRODUCT VISIBILITY.</h2>

            <p>
              {{
                selected.status === 'HIDDEN'
                  ? '숨긴 상품을 쇼핑몰에 다시 표시합니다.'
                  : '상품을 삭제하지 않고 쇼핑몰에서 숨김 처리합니다.'
              }}
            </p>
          </div>

          <button
            v-if="selected.status === 'HIDDEN'"
            :disabled="busy"
            @click="showProduct"
          >
            SHOW PRODUCT
          </button>

          <button
            v-else
            :disabled="busy"
            @click="hideProduct"
          >
            HIDE PRODUCT
          </button>
        </section>

      </template>

      <div class="editor-footer">
        <button
          :disabled="busy"
          @click="backToList"
        >
          ← BACK TO PRODUCT INDEX
        </button>
      </div>

    </template>

  </section>
</template>

<style scoped>
.products-module {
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
  color: var(--muted);
  font-size: 10px;
  letter-spacing: 1px;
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
}

p {
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}

button,
input,
select,
textarea {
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

.primary-button,
button.active {
  background: var(--dark);
  color: var(--base);
  border-color: var(--dark);
}

.primary-button:hover,
button.active:hover {
  background: #353940;
}

input,
select,
textarea {
  min-width: 0;
  width: 100%;
  padding: 13px 12px;
  font-size: 12px;
  outline: none;
}

input:focus,
select:focus,
textarea:focus {
  border-color: var(--ink);
}

textarea {
  resize: vertical;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 125px;
  padding: 20px;
  background: var(--panel);
  border: 1px solid var(--line);
}

.metric-card span {
  font-size: 10px;
  letter-spacing: .8px;
}

.metric-card strong {
  margin-top: 20px;
  font-size: 32px;
  font-weight: 400;
  letter-spacing: -1px;
}

.filter-panel {
  display: grid;
  grid-template-columns:
    minmax(120px, 2fr)
    minmax(100px, 1fr)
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

.product-row {
  display: grid;
  grid-template-columns:
    72px minmax(0, 1fr) 110px
    65px 90px auto;
  align-items: center;
  gap: 15px;
  padding: 18px 10px;
  border-bottom: 1px solid var(--line);
}

.thumbnail {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 72px;
  height: 88px;
  background: var(--panel);
  font-size: 9px;
  color: var(--muted);
}

.thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-info,
.price-info,
.stock-info,
.status-info {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}

.product-info strong {
  font-size: 14px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.product-info small,
.status-info small,
.stock-info small {
  color: var(--muted);
  font-size: 10px;
}

.price-info strong {
  font-size: 13px;
  font-weight: 500;
}

.price-info del {
  color: var(--muted);
  font-size: 10px;
}

.stock-info strong {
  font-size: 20px;
  font-weight: 400;
}

.status-label {
  width: fit-content;
  padding: 6px 8px;
  border: 1px solid var(--line);
  font-size: 9px;
}

.status-label.on_sale {
  background: var(--dark);
  color: var(--base);
}

.status-label.sold_out {
  background: var(--panel);
}

.status-label.hidden {
  color: var(--muted);
  border-style: dashed;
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

.editor-title {
  padding: 24px;
  margin-bottom: 16px;
  background: var(--dark);
  color: var(--base);
}

.editor-title .eyebrow {
  color: var(--line);
}

.editor-title > span:last-child {
  font-size: 10px;
}

.panel {
  margin-bottom: 18px;
  padding: 26px;
  border: 1px solid var(--line);
  background: var(--base);
}

.panel-heading {
  padding-bottom: 18px;
  margin-bottom: 24px;
  border-bottom: 1px solid var(--line);
}

.panel-heading > span {
  font-size: 10px;
  color: var(--muted);
  letter-spacing: 1px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 22px 16px;
}

.form-grid label {
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 10px;
  letter-spacing: .5px;
}

.full-width {
  grid-column: 1 / -1;
}

.tag-section {
  margin-top: 28px;
}

.tag-heading {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  font-size: 10px;
}

.tag-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.full-button {
  width: 100%;
  min-height: 48px;
  margin-top: 26px;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.image-card {
  border: 1px solid var(--line);
  background: var(--panel);
}

.image-card img {
  display: block;
  width: 100%;
  aspect-ratio: 3 / 4;
  object-fit: cover;
}

.image-card span {
  display: block;
  padding: 10px;
  font-size: 9px;
}

.image-card button {
  width: 100%;
}

.image-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 150px;
  background: var(--panel);
  font-size: 10px;
  color: var(--muted);
}

.upload-panel {
  display: flex;
  gap: 8px;
  margin-top: 20px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  text-align: left;
}

th {
  background: var(--panel);
  font-size: 10px;
  font-weight: 400;
}

td {
  font-size: 12px;
}

th,
td {
  padding: 12px 10px;
  border-bottom: 1px solid var(--line);
}

td input {
  min-width: 70px;
  max-width: 110px;
}

.option-form {
  margin-top: 24px;
  padding: 20px;
  background: var(--panel);
}

.option-form .form-grid {
  margin-top: 20px;
}

.visibility-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding: 26px;
  background: var(--panel);
  border: 1px solid var(--line);
}

.editor-footer {
  margin-top: 24px;
  padding-bottom: 20px;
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
  .filter-panel {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .filter-panel > input {
    grid-column: 1 / -1;
  }

  .product-row {
    grid-template-columns: 64px minmax(0, 1fr) 90px;
    gap: 12px;
  }

  .thumbnail {
    width: 64px;
    height: 80px;
  }

  .stock-info {
    grid-column: 1;
  }
}

@media (max-width: 600px) {
  .section-header {
    flex-wrap: wrap;
  }

  .metric-grid,
  .image-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .metric-card {
    padding: 14px;
    min-height: 100px;
  }

  .metric-card strong {
    font-size: 26px;
  }

  .panel {
    padding: 16px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .visibility-panel,
  .upload-panel {
    flex-direction: column;
    align-items: stretch;
  }

  .product-row {
    gap: 8px;
  }
}
</style>

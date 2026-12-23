
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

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

            <img
              v-if="outfit.thumbnailUrl"
              :src="outfit.thumbnailUrl"
              :alt="outfit.title"
              loading="lazy"
              @error="outfit.thumbnailUrl = null"
            />

            <div v-else class="image-placeholder">
              <svg viewBox="0 0 100 100">
                <g
                  fill="none"
                  stroke="#858B94"
                  stroke-width=".7"
                >
                  <rect x="20" y="20" width="60" height="60"/>
                  <path d="M0 50 H100 M50 0 V100"/>
                  <circle cx="50" cy="50" r="35"/>
                  <path d="M50 15 L85 50 L50 85 L15 50 Z"/>
                </g>
              </svg>

              <span>NO IMAGE</span>
            </div>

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

        <div class="component-grid">

          <article
            v-for="item in detail.items"
            :key="item.slot"
            class="component-card"
          >

            <div class="card-header">
              <span>{{ item.slot }}</span>

              <span>
                {{ slotNames[item.slot] || item.slot }}
              </span>
            </div>

            <div class="component-image">

              <img
                v-if="item.product.thumbnailUrl"
                :src="item.product.thumbnailUrl"
                :alt="item.product.name"
                @error="item.product.thumbnailUrl = null"
              />

              <span v-else>NO IMAGE</span>

            </div>

            <div class="component-info">

              <span class="micro-label">
                {{ item.product.brand }}
              </span>

              <h4>{{ item.product.name }}</h4>

              <strong>
                {{ formatPrice(item.product.finalPrice) }}
              </strong>

            </div>

          </article>

        </div>

        <div class="section-label budget-label">
          <span>02 / BUDGET ANALYSIS</span>
          <span>FINANCIAL PARAMETERS</span>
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
              {{ formatPrice(detail.totalPrice) }}
            </strong>
          </div>

          <div class="budget-row remaining">
            <span>REMAINING / 남은 예산</span>
            <strong>
              {{
                formatPrice(
                  detail.budget - detail.totalPrice
                )
              }}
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
          :disabled="deleting"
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
          :disabled="deleting"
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
</style>

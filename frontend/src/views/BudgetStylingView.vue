<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { http } from '../api/http'
import ProductCard from '../components/ProductCard.vue'

interface Option {
  code: string
  label: string
}

interface StylingOptions {
  occasions: Option[]
  budgetMin: number
  budgetMax: number
}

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

interface OutfitResult {
  occasion: string
  budget: number
  totalPrice: number
  items: OutfitItem[]
}

const options = ref<StylingOptions | null>(null)
const budget = ref<number | ''>(150000)
const occasion = ref('')
const gender = ref('')
const includeOuter = ref(false)

const result = ref<OutfitResult | null>(null)
const loading = ref(false)
const error = ref('')

const replacementSlot = ref('')
const candidates = ref<Product[]>([])
const replacing = ref(false)
const replacementError = ref('')

const builtGender = ref<string | null>(null)
const builtIncludeOuter = ref(false)

const slotNames: Record<string, string> = {
  TOP: '상의',
  BOTTOM: '하의',
  OUTER: '아우터',
  SHOES: '신발',
}

function formatPrice(price: number) {
  return price.toLocaleString('ko-KR') + '원'
}

// 코디 선택지 조회
async function fetchOptions() {
  try {
    const { data } = await http.get<StylingOptions>(
      '/outfits/options'
    )

    options.value = data
    occasion.value = data.occasions[0]?.code ?? ''
    budget.value = Math.min(
      data.budgetMax,
      Math.max(data.budgetMin, 150000)
    )
  } catch {
    error.value = '코디 선택지를 불러오지 못했습니다.'
  }
}

// 예산 코디 추천
async function buildOutfit() {
  if (!options.value || loading.value) return

  error.value = ''

  if (
    typeof budget.value !== 'number' ||
    !Number.isInteger(budget.value) ||
    budget.value < options.value.budgetMin ||
    budget.value > options.value.budgetMax
  ) {
    error.value = '예산 범위를 확인해 주세요.'
    return
  }

  if (replacing.value) return

    loading.value = true
    result.value = null
    replacementSlot.value = ''
    candidates.value = []
    replacementError.value = ''

    builtGender.value = gender.value || null
    builtIncludeOuter.value = includeOuter.value

  try {
    const { data } = await http.post<OutfitResult>(
      '/outfits/build',
      {
        budget: budget.value,
        occasion: occasion.value,
        includeOuter: includeOuter.value,
        gender: gender.value || null,
      }
    )

    result.value = data
  } catch {
    error.value =
      '코디를 구성하지 못했습니다. 예산이나 조건을 변경하거나 서버 연결을 확인해 주세요.'
  } finally {
    loading.value = false
  }
}

// 상품 교체 후보 조회
async function fetchCandidates(slot: string) {
  if (!result.value || loading.value || replacing.value) return

  replacementSlot.value = slot
  candidates.value = []
  replacementError.value = ''
  replacing.value = true

  try {
    const { data } = await http.post<Product[]>(
      '/outfits/replace',
      {
        budget: result.value.budget,
        occasion: result.value.occasion,
        includeOuter: builtIncludeOuter.value,
        gender: builtGender.value,
        slot,
        productIds: result.value.items.map(
          item => item.product.id
        ),
      }
    )

    candidates.value = data
  } catch {
    replacementError.value =
      '교체 상품을 불러오지 못했습니다.'
  } finally {
    replacing.value = false
  }
}

// 선택한 상품으로 교체
function replaceProduct(product: Product) {
  if (!result.value || replacing.value || loading.value) return

  const item = result.value.items.find(
    item => item.slot === replacementSlot.value
  )

  if (!item) return

  const newTotal =
    result.value.totalPrice -
    item.product.finalPrice +
    product.finalPrice

  if (newTotal > result.value.budget) {
    replacementError.value = '설정한 예산을 초과합니다.'
    return
  }

  item.product = product
  result.value.totalPrice = newTotal

  closeCandidates()
}

function closeCandidates() {
  if (replacing.value) return

  replacementSlot.value = ''
  candidates.value = []
  replacementError.value = ''
}

onMounted(fetchOptions)
</script>

<template>
  <main class="budget-page container">

    <section class="page-heading">
      <h1>BUDGET STYLING.</h1>
      <p>당신의 예산에 맞는 스타일을 완성해 보세요.</p>
    </section>

    <form
      v-if="options"
      class="styling-form"
      @submit.prevent="buildOutfit"
    >
      <div class="form-group">
        <label for="budget">예산</label>

        <input
          id="budget"
          v-model.number="budget"
          type="number"
          :min="options.budgetMin"
          :max="options.budgetMax"
          step="1"
          required
        />

        <small>
          {{ formatPrice(options.budgetMin) }}
          ~ {{ formatPrice(options.budgetMax) }}
        </small>
      </div>

      <div class="form-group">
        <label for="occasion">어떤 상황에 입으시나요?</label>

        <select id="occasion" v-model="occasion" required>
          <option
            v-for="item in options.occasions"
            :key="item.code"
            :value="item.code"
          >
            {{ item.label }}
          </option>
        </select>
      </div>

      <div class="form-group">
        <label for="gender">성별</label>

        <select id="gender" v-model="gender">
          <option value="">전체</option>
          <option value="M">남성</option>
          <option value="F">여성</option>
        </select>
      </div>

      <label class="checkbox">
        <input
          v-model="includeOuter"
          type="checkbox"
        />
        아우터 포함
      </label>

      <button
        class="primary-button"
        type="submit"
        :disabled="loading"
      >
        {{ loading ? '코디 구성 중...' : '코디 추천받기' }}
      </button>
    </form>

    <p v-else-if="!error">
      선택지를 불러오는 중입니다.
    </p>

    <p v-if="error" class="error-message">
      {{ error }}
    </p>

    <section v-if="result" class="result-section">

      <div class="result-heading">
        <h2>YOUR OUTFIT.</h2>
        <p>추천 코디</p>
      </div>

      <div class="outfit-grid">
        <div
          v-for="item in result.items"
          :key="item.slot"
        >
          <p class="slot-name">
            {{ slotNames[item.slot] || item.slot }}
          </p>

          <ProductCard
            :name="item.product.name"
            :brand="item.product.brand"
            :price="item.product.finalPrice"
            :image-url="item.product.thumbnailUrl ?? undefined"
          />
          <button
            class="replace-button"
            :disabled="replacing || loading"
            @click="fetchCandidates(item.slot)"
            >
            상품 교체
            </button>
        </div>
      </div>

      <section
        v-if="replacementSlot"
        class="replacement-section"
        >
        <div class="replacement-heading">
            <h3>
            {{ slotNames[replacementSlot] || replacementSlot }}
            교체 상품
            </h3>

            <button
            class="close-button"
            :disabled="replacing"
            @click="closeCandidates"
            >
            닫기
            </button>
        </div>

        <p v-if="replacing">
            교체 상품을 찾는 중입니다.
        </p>

        <p v-else-if="replacementError" class="error-message">
            {{ replacementError }}
        </p>

        <p v-else-if="candidates.length === 0">
            예산에 맞는 교체 상품이 없습니다.
        </p>

        <div v-else class="candidate-grid">
            <div
            v-for="product in candidates"
            :key="product.id"
            >
            <ProductCard
                :name="product.name"
                :brand="product.brand"
                :price="product.finalPrice"
                :image-url="product.thumbnailUrl ?? undefined"
            />

            <button
                class="replace-button"
                @click="replaceProduct(product)"
            >
                이 상품으로 교체
            </button>
            </div>
        </div>
    </section>

      <div class="price-summary">
        <div>
          <span>설정 예산</span>
          <strong>{{ formatPrice(result.budget) }}</strong>
        </div>

        <div>
          <span>총 상품 금액</span>
          <strong>{{ formatPrice(result.totalPrice) }}</strong>
        </div>

        <div>
          <span>남은 예산</span>
          <strong>
            {{ formatPrice(result.budget - result.totalPrice) }}
          </strong>
        </div>
      </div>

    </section>

  </main>
</template>

<style scoped>
.budget-page {
  padding-top: 70px;
  padding-bottom: 100px;
}

.page-heading {
  margin-bottom: 45px;
}

.page-heading h1 {
  font-size: clamp(32px, 5vw, 48px);
  font-weight: 800;
  letter-spacing: -2px;
  margin-bottom: 12px;
}

.page-heading p,
.result-heading p {
  color: #777;
}

.styling-form {
  max-width: 640px;
  padding: 36px;
  border: 1px solid #ddd;
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-group label {
  font-size: 15px;
  font-weight: 600;
}

.form-group input,
.form-group select {
  width: 100%;
  height: 48px;
  padding: 0 14px;
  border: 1px solid #ccc;
  background: #fff;
  color: #111;
  font: inherit;
}

.form-group small {
  font-size: 13px;
  color: #777;
}

.checkbox {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
}

.primary-button {
  width: 100%;
  height: 52px;
  background: #111;
  color: #fff;
  border: none;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.primary-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.error-message {
  color: #c62828;
  margin-top: 20px;
  font-size: 14px;
}

.result-section {
  margin-top: 80px;
  padding-top: 40px;
  border-top: 1px solid #ddd;
}

.result-heading {
  margin-bottom: 35px;
}

.result-heading h2 {
  font-size: 34px;
  font-weight: 800;
  margin-bottom: 10px;
}

.outfit-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 24px;
}

.slot-name {
  font-weight: 600;
  margin-bottom: 14px;
}

.price-summary {
  margin-top: 40px;
  padding: 30px 0;
  border-top: 1px solid #ddd;
  border-bottom: 1px solid #ddd;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 24px;
}

.price-summary div {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.price-summary span {
  color: #777;
  font-size: 14px;
}

.price-summary strong {
  font-size: 24px;
}

@media (max-width: 768px) {
  .outfit-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .styling-form {
    padding: 24px;
  }
}

.replace-button {
  width: 100%;
  margin-top: 16px;
  padding: 12px;
  border: 1px solid #111;
  background: #fff;
  color: #111;
  cursor: pointer;
  transition: 0.2s;
}

.replace-button:hover {
  background: #111;
  color: #fff;
}

.replace-button:disabled,
.close-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.replacement-section {
  margin-top: 40px;
  padding: 30px;
  border: 1px solid #ddd;
  background: #fafafa;
}

.replacement-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.replacement-heading h3 {
  font-size: 20px;
  font-weight: 700;
}

.close-button {
  padding: 8px 16px;
  border: 1px solid #ddd;
  background: #fff;
  color: #111;
  cursor: pointer;
}

.candidate-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 20px;
}

@media (max-width: 768px) {
  .candidate-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
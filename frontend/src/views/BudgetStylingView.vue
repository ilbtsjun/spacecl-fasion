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

function updateBudget(event: Event) {
  const input = event.target as HTMLInputElement
  const raw = input.value.replace(/[^0-9]/g, '')

  budget.value = raw === '' ? '' : Number(raw)
  input.value = budget.value === ''
    ? ''
    : budget.value.toLocaleString('ko-KR')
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
      <span class="eyebrow">CoDI / PERSONAL STYLING</span>
      <h1>BUDGET STYLING.</h1>
      <p>당신의 예산에 맞는 스타일을 완성해 보세요.</p>
    </section>

    <form
      v-if="options"
      class="styling-form"
      @submit.prevent="buildOutfit"
    >
      <div class="form-group">
        <label for="budget">01 — YOUR BUDGET / 예산</label>

        <input
          id="budget"
          type="text"
          inputmode="numeric"
          :value="budget === '' ? '' : budget.toLocaleString('ko-KR')"
          @input="updateBudget"
          required
        />

        <input
          class="budget-slider"
          type="range"
          aria-label="예산 조절"
          :value="typeof budget === 'number' ? budget : options.budgetMin"
          :min="options.budgetMin"
          :max="options.budgetMax"
          step="10000"
          @input="budget = Number(($event.target as HTMLInputElement).value)"
          :style="{
            '--progress': Math.max(0, Math.min(100,
              ((Number(budget) - options.budgetMin) /
              (options.budgetMax - options.budgetMin)) * 100
            )) + '%'
          }"
        />
        <div class="range-labels"><small>{{ formatPrice(options.budgetMin) }}</small><small>{{ formatPrice(options.budgetMax) }}</small></div>
      </div>

      <div class="form-group">
        <span class="field-label">02 — OCCASION / 어떤 상황에 입으시나요?</span>
        <div class="choices" role="group" aria-label="상황 선택">
          <button v-for="item in options.occasions" :key="item.code" type="button"
            :class="{ active: occasion === item.code }" :aria-pressed="occasion === item.code"
            @click="occasion = item.code">{{ item.label }}</button>
        </div>
      </div>
      <div class="form-group">
        <span class="field-label">03 — GENDER / 성별</span>
        <div class="choices gender-choices" role="group" aria-label="성별 선택">
          <button v-for="item in [{code: '', label: '전체'}, {code: 'M', label: '남성'}, {code: 'F', label: '여성'}]"
            :key="item.code" type="button" :class="{ active: gender === item.code }"
            :aria-pressed="gender === item.code" @click="gender = item.code">{{ item.label }}</button>
        </div>
      </div>
      <label class="checkbox">
        <span>아우터 포함</span>
        <input v-model="includeOuter" type="checkbox" role="switch" />
      </label>

      <button
        class="primary-button"
        type="submit"
        :disabled="loading || replacing || !occasion"
      >
        {{ loading ? '코디 구성 중...' : 'FIND MY STYLE ↗' }}
      </button>
    </form>

    <p v-else-if="!error" class="loading-message">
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

      <div class="outfit-grid" :style="{ '--outfit-count': Math.max(1, Math.min(result.items.length, 4)) }">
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
.budget-page { box-sizing: border-box; width: 100%; max-width: 1200px; margin: 0 auto; padding: 76px 24px 100px; color: #111; }
.page-heading, .result-heading { text-align: center; margin-bottom: 40px; }
.eyebrow { display: block; font-size: 11px; letter-spacing: .22em; font-weight: 600; color: #777; margin-bottom: 18px; }
.page-heading h1 { font-size: clamp(32px, 6vw, 64px); font-weight: 800; letter-spacing: -.065em; line-height: 1.05; margin: 0 0 16px; }
.page-heading p, .result-heading p { color: #666; font-size: 14px; margin: 0; }
.styling-form { box-sizing: border-box; width: 100%; max-width: 720px; margin: 0 auto; padding: 40px; border: 1px solid #ddd; background: #fff; display: flex; flex-direction: column; gap: 28px; }
.form-group { display: flex; flex-direction: column; gap: 14px; padding-bottom: 24px; border-bottom: 1px solid #eee; }
.form-group label, .field-label { font-size: 13px; font-weight: 700; letter-spacing: .04em; }
.form-group input[type=number] { box-sizing: border-box; width: 100%; height: 64px; border: 0; background: #f5f5f5; color: #111; font: inherit; font-size: 30px; font-weight: 700; text-align: center; }
.budget-slider { width: 100%; margin: 6px 0 0; accent-color: #111; cursor: pointer; }
.range-labels { display: flex; justify-content: space-between; gap: 8px; color: #666; font-size: 12px; }
.choices { display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 8px; }
.gender-choices { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.choices button { min-height: 46px; padding: 10px; border: 1px solid #ddd; background: #fff; color: #111; font: inherit; font-size: 14px; cursor: pointer; transition: background .2s, color .2s; }
.choices button:hover { border-color: #111; }
.choices button.active { background: #111; color: #fff; border-color: #111; }
.checkbox { display: flex; align-items: center; justify-content: space-between; font-size: 14px; font-weight: 600; cursor: pointer; }
.checkbox input { appearance: none; width: 44px; height: 25px; border-radius: 20px; background: #ccc; position: relative; cursor: pointer; margin: 0; transition: background .2s; }
.checkbox input::before { content: ''; position: absolute; width: 19px; height: 19px; top: 3px; left: 3px; background: white; border-radius: 50%; transition: transform .2s; }
.checkbox input:checked { background: #111; }
.checkbox input:checked::before { transform: translateX(19px); }
.primary-button { width: 100%; min-height: 56px; background: #111; color: #fff; border: 1px solid #111; font-size: 14px; font-weight: 700; letter-spacing: .12em; cursor: pointer; }
.primary-button:hover:not(:disabled) { background: #333; }
button:disabled { opacity: .5; cursor: not-allowed; }
button:focus-visible, input:focus-visible { outline: 2px solid #555; outline-offset: 3px; }
.error-message { color: #b42318; margin: 20px auto; text-align: center; font-size: 14px; }
.loading-message { text-align: center; color: #666; }
.result-section { margin: 80px auto 0; padding-top: 48px; border-top: 1px solid #ddd; }
.result-heading h2 { font-size: clamp(28px, 4vw, 44px); font-weight: 800; letter-spacing: -.05em; margin: 0 0 12px; }
.outfit-grid { display: grid; grid-template-columns: repeat(var(--outfit-count, 4), minmax(0, 250px)); justify-content: center; gap: 24px; }
.outfit-grid > div, .candidate-grid > div { min-width: 0; }
.slot-name { font-size: 13px; font-weight: 700; margin: 0 0 12px; padding-bottom: 10px; border-bottom: 1px solid #ddd; }
.replace-button, .close-button { padding: 12px; border: 1px solid #111; background: #fff; color: #111; font: inherit; font-size: 13px; cursor: pointer; transition: .2s; }
.replace-button { width: 100%; margin-top: 16px; }
.replace-button:hover:not(:disabled), .close-button:hover:not(:disabled) { background: #111; color: #fff; }
.replacement-section { margin-top: 40px; padding: 28px; border: 1px solid #ddd; background: #fafafa; }
.replacement-heading { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 24px; }
.replacement-heading h3 { font-size: 18px; margin: 0; }
.candidate-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 190px)); justify-content: center; gap: 20px; }
.price-summary { margin: 40px auto 0; padding: 28px; background: #f5f5f5; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; text-align: center; }
.price-summary div { display: flex; flex-direction: column; gap: 10px; }
.price-summary span { color: #666; font-size: 13px; }
.price-summary strong { font-size: clamp(16px, 2.5vw, 26px); }
.price-summary div:last-child { border-left: 1px solid #ccc; }
@media (max-width: 768px) {
  .budget-page { padding: 48px 16px 64px; }
  .styling-form { padding: 24px; }
  .outfit-grid, .candidate-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
  .replacement-section { padding: 16px; }
  .price-summary { padding: 20px 12px; gap: 10px; }
}
@media (max-width: 420px) {
  .styling-form { padding: 18px; }
  .price-summary { grid-template-columns: 1fr; }
  .price-summary div:last-child { border-left: 0; border-top: 1px solid #ccc; padding-top: 12px; }
}

/* 예산 금액 입력 디자인 */
#budget {
  width: 100%;
  height: 80px;
  padding: 0;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #111;
  font-size: 42px;
  font-weight: 700;
  letter-spacing: -2px;
  text-align: center;
  box-shadow: none;
  outline: none;
}

#budget:focus-visible {
  outline: 2px solid #aaa;
  outline-offset: 4px;
}

/* 예산 슬라이더 디자인 */
.styling-form input[type="range"] {
  appearance: none;
  -webkit-appearance: none;
  width: 100%;
  height: 4px;
  padding: 0;
  margin: 20px 0;
  background: #dedede;
  border: none;
  border-radius: 10px;
  box-shadow: none;
  cursor: pointer;
}

.styling-form input[type="range"]::-webkit-slider-thumb {
  appearance: none;
  -webkit-appearance: none;
  width: 18px;
  height: 18px;
  border: none;
  border-radius: 50%;
  background: #111;
  cursor: grab;
}

.styling-form input[type="range"]:focus:not(:focus-visible) {
  outline: none;
}
</style>

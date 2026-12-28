<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import ProductCard from '@/components/ProductCard.vue'

interface OptionItem {
  code: string
  label: string
}

interface OptionsOut {
  occasions: OptionItem[]
  bodyTypes: OptionItem[]
  personalColors: OptionItem[]
  budgetMin: number
  budgetMax: number
}

interface StyleTagOut {
  id: number
  name: string
}

interface ProfileOut {
  gender: string | null
  height: number | null
  weight: number | null
  shoeSize: number | null
  bodyType: string | null
  personalColor: string | null
  styleTags: StyleTagOut[]
  preferredColors: string[]
  avoidColors: string[]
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

interface Outfit {
  totalPrice: number
  reason: string
  items: OutfitItem[]
}

interface RecommendResult {
  source: 'AI' | 'RULE'
  occasion: string
  budget: number
  outfits: Outfit[]
}

const auth = useAuthStore()
const profile = ref<ProfileOut | null>(null)
const options = ref<OptionsOut | null>(null)

const loading = ref(true)
const errorMessage = ref('')

const budget = ref<number | ''>(150000)
const occasion = ref('')
const gender = ref('')
const includeOuter = ref(false)

const result = ref<RecommendResult | null>(null)
const recommending = ref(false)
let shownIds: number[] = []
const savingIndex = ref<number | null>(null)
const savedIndexes = ref<number[]>([])
const failedIndex = ref<number | null>(null)

const slotNames: Record<string, string> = {
  TOP: '상의',
  BOTTOM: '하의',
  OUTER: '아우터',
  SHOES: '신발',
}

async function fetchOptions() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<OptionsOut>('/outfits/options')
    applyOptions(data)
  } catch (error) {
    errorMessage.value = getError(error, '옵션 정보를 가져오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

async function fetchProfile() {
  try {
    const { data } = await http.get<ProfileOut>('/users/me/profile')
    applyProfile(data)
  } catch (error) {
    if (isAxiosError(error) && error.response?.status === 404) {
      profile.value = null
    } else {
      errorMessage.value = getError(error, '프로필 정보를 가져오지 못했습니다.')
    }
  }
}

async function fetchRecommend(again = false) {
  if (!options.value || recommending.value || savingIndex.value !== null) return

  errorMessage.value = ''

  if (
    typeof budget.value !== 'number' ||
    !Number.isInteger(budget.value) ||
    budget.value < options.value.budgetMin ||
    budget.value > options.value.budgetMax
  ) {
    errorMessage.value = '예산 범위를 확인해 주세요.'
    return
  }

  recommending.value = true
  if (!again) {
    shownIds = []
    result.value = null
  }

  try {
    const { data } = await http.post<RecommendResult>(
      '/recommendations/outfits',
      {
        budget: budget.value,
        occasion: occasion.value,
        includeOuter: includeOuter.value,
        gender: gender.value || null,
        excludeProductIds: shownIds,
      },
      { timeout: 40000 }
    )

    applyResult(data)
  } catch (error) {
    if (again && isAxiosError(error) && error.response?.status === 400) {
      errorMessage.value = '더 보여드릴 코디가 없어요. 조건을 바꿔 보세요.'
    } else {
      errorMessage.value = getError(error, '코디를 추천받지 못했습니다. 잠시 후 다시 시도해 주세요.')
    }
  } finally {
    recommending.value = false
  }
}

function applyOptions(data: OptionsOut) {
  options.value = data
  occasion.value = data.occasions[0]?.code ?? ''
}

function applyProfile(data: ProfileOut) {
  profile.value = data
}

function applyResult(data: RecommendResult) {
  result.value = data
  const newIds = data.outfits.flatMap(outfit => outfit.items.map(item => item.product.id))
  shownIds.push(...newIds)
  shownIds = shownIds.slice(-50)
  savedIndexes.value = []
  failedIndex.value = null
}

async function saveOutfit(outfit: Outfit, index: number) {
  if (!result.value || savingIndex.value !== null) return

  savingIndex.value = index
  failedIndex.value = null

  const occasionLabel = options.value?.occasions.find(
    item => item.code === result.value?.occasion
  )?.label

  try {
    await http.post('/outfits', {
      title: `AI ${occasionLabel} 코디 (${formatPrice(outfit.totalPrice)})`,
      occasion: result.value.occasion,
      budget: result.value.budget,
      items: outfit.items.map(item => ({
        slot: item.slot,
        productId: item.product.id,
      })),
    })

    savedIndexes.value.push(index)
  } catch {
    failedIndex.value = index
  } finally {
    savingIndex.value = null
  }
}

function getError(error: unknown, fallback: string) {
  return isAxiosError(error)
    ? error.response?.data?.message || fallback
    : fallback
}

function updateBudget(event: Event) {
  const input = event.target as HTMLInputElement
  const raw = input.value.replace(/[^0-9]/g, '')

  budget.value = raw === '' ? '' : Number(raw)
  input.value = budget.value === ''
    ? ''
    : budget.value.toLocaleString('ko-KR')
}


const personalColorPalettes: Record<
  string,
  { name: string; hex: string }[]
> = {
  SPRING_WARM: [
    { name: 'IVORY', hex: '#F4E5C5' },
    { name: 'CORAL', hex: '#F28C78' },
    { name: 'YELLOW', hex: '#F4D36B' },
    { name: 'GREEN', hex: '#A9C77D' },
  ],
  SUMMER_COOL: [
    { name: 'BLUE', hex: '#B5C8DF' },
    { name: 'LAVENDER', hex: '#C7B5DA' },
    { name: 'PINK', hex: '#DCA9C0' },
    { name: 'GRAY', hex: '#C5CAD1' },
  ],
  AUTUMN_WARM: [
    { name: 'CAMEL', hex: '#B59A72' },
    { name: 'OLIVE', hex: '#777B50' },
    { name: 'BRICK', hex: '#AC6246' },
    { name: 'BROWN', hex: '#694B38' },
  ],
  WINTER_COOL: [
    { name: 'BLACK', hex: '#15171A' },
    { name: 'BLUE', hex: '#345579' },
    { name: 'NAVY', hex: '#172B45' },
    { name: 'SILVER', hex: '#E6E7E8' },
  ],
}

function getReportColors() {
  return personalColorPalettes[
    profile.value?.personalColor ?? ''
  ] ?? []
}


function formatPrice(price: number) {
  return price.toLocaleString('ko-KR') + '원'
}

onMounted(async () => {
  await fetchOptions()
  await fetchProfile()
})
</script>

<template>
  <main class="silver-page">
    <div class="system-container">

      <div class="system-header ai-header">
        <div class="ai-brand">
          <img src="/favicon.svg" alt="CoDI" />
          <div>
            <strong>CoDI</strong>
            <small>PERSONAL AI STUDIO</small>
          </div>
        </div>

        <span class="system-label">
          SYSTEM 002 / INTELLIGENCE
        </span>
      </div>

      <div class="detail-heading ai-hero">
        <div class="ai-orb" aria-hidden="true">
          <div
            v-for="n in 6"
            :key="n"
            class="orb-ring"
            :style="{ '--angle': `${n * 30}deg` }"
          ></div>
          <div class="orb-core"></div>
        </div>

        <span>PERSONAL AI STYLING</span>
        <h1>Your style, decoded.</h1>
        <p>당신의 취향을 분석하고 최적의 코디를 제안합니다.</p>
      </div>

      <section v-if="profile" class="profile-summary">
        <span>MY STYLE PROFILE / 내 프로필</span>

        <div class="profile-tags">
          <span v-for="tag in profile.styleTags" :key="tag.id">{{ tag.name }}</span>
        </div>

        <p>키 {{ profile.height ?? '—' }}cm / 몸무게 {{ profile.weight ?? '—' }}kg</p>
      </section>

      <section v-else-if="auth.user && !auth.user.hasProfile" class="profile-summary">
        <p>프로필을 입력하면 더 잘 맞는 코디를 추천해요.</p>
        <RouterLink to="/mypage?tab=profile">프로필 입력하기 ↗</RouterLink>
      </section>

      <form
        v-if="options"
        class="styling-form"
        @submit.prevent="fetchRecommend()"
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
          />

          <div class="range-labels">
            <small>{{ formatPrice(options.budgetMin) }}</small>
            <small>{{ formatPrice(options.budgetMax) }}</small>
          </div>
        </div>

        <div class="form-group">
          <span class="field-label">02 — OCCASION / 어떤 상황에 입으시나요?</span>

          <div class="choices" role="group" aria-label="상황 선택">
            <button
              v-for="item in options.occasions"
              :key="item.code"
              type="button"
              :class="{ active: occasion === item.code }"
              :aria-pressed="occasion === item.code"
              @click="occasion = item.code"
            >
              {{ item.label }}
            </button>
          </div>
        </div>

        <div class="form-group">
          <span class="field-label">03 — GENDER / 성별</span>

          <div class="choices" role="group" aria-label="성별 선택">
            <button
              v-for="item in [
                { code: '', label: '내 프로필' },
                { code: 'M', label: '남성' },
                { code: 'F', label: '여성' },
              ]"
              :key="item.code"
              type="button"
              :class="{ active: gender === item.code }"
              :aria-pressed="gender === item.code"
              @click="gender = item.code"
            >
              {{ item.label }}
            </button>
          </div>
        </div>

        <label class="checkbox">
          <span>아우터 포함</span>
          <input v-model="includeOuter" type="checkbox" role="switch" />
        </label>

        <button
          class="primary-button"
          type="submit"
          :disabled="recommending || savingIndex !== null || !occasion"
        >
          <div class="generate-label">
            <strong>
              {{ recommending ? 'ANALYZING YOUR STYLE...' : 'GENERATE MY LOOK' }}
            </strong>
            <small>
              {{ recommending ? '맞춤 코디를 분석하고 있습니다.' : 'AI 맞춤 코디 추천받기' }}
            </small>
          </div>

          <span class="generate-arrow">↗</span>
        </button>
      </form>

      <p v-if="loading" class="status-message">선택지를 불러오는 중입니다.</p>
      <p v-if="recommending" class="status-message" role="status">
        코디를 고르는 중입니다. 최대 30초 정도 걸릴 수 있어요.
      </p>
      <p v-if="errorMessage" class="error-message" role="alert">{{ errorMessage }}</p>

      <section v-if="result" class="result-section">
        <p v-if="result.source === 'RULE'" class="status-message">
          지금은 AI가 답할 수 없어 기본 추천을 보여드려요.
        </p>

        <button
          type="button"
          class="secondary-button"
          :disabled="recommending || savingIndex !== null"
          @click="fetchRecommend(true)"
        >
          {{ recommending ? '다시 고르는 중...' : '다시 추천받기' }}
        </button>

        <article v-for="(outfit, index) in result.outfits" :key="index" class="outfit">
          
        <div class="report-header">
          <span>CoDI* / PERSONAL STYLE REPORT</span>
          <span>LOOK {{ String(index + 1).padStart(2, '0') }}</span>
        </div>

        <h2 class="report-title">CURATED FOR YOU.</h2>

        <div class="report-layout">
          <div class="analysis-panel">
            <span class="analysis-label">01 / STYLE ANALYSIS</span>

            <h3>YOUR PERSONAL LOOK.</h3>

            <div class="analysis-field">
              <span>OCCASION / 상황</span>
              <strong>
                {{ options?.occasions.find(o => o.code === result?.occasion)?.label || result.occasion }}
              </strong>
            </div>

            <div v-if="profile?.styleTags.length" class="analysis-field">
              <span>STYLE PREFERENCE / 선호 스타일</span>
              <strong>
                {{ profile.styleTags.map(tag => tag.name).join(' · ') }}
              </strong>
            </div>

            <div v-if="profile?.personalColor" class="analysis-field">
              <span>PERSONAL COLOR / 퍼스널 컬러</span>
              <strong>
                {{ options?.personalColors.find(c => c.code === profile?.personalColor)?.label || profile.personalColor }}
              </strong>
            </div>

          <div class="color-composition">
            <span>PERSONAL COLOR PALETTE</span>

            <div
              v-if="getReportColors().length"
              class="color-swatches"
            >
              <div
                v-for="color in getReportColors()"
                :key="color.name"
                class="color-swatch"
              >
                <div
                  class="swatch"
                  :style="{ backgroundColor: color.hex }"
                ></div>
                <small>{{ color.name }}</small>
              </div>
            </div>

            <small v-if="getReportColors().length">
              나의 퍼스널 컬러에 어울리는 추천 색상
            </small>

            <RouterLink
              v-else
              to="/mypage?tab=profile"
              class="palette-profile-link"
            >
              퍼스널 컬러 설정하기 ↗
            </RouterLink>
          </div>


            <div class="analysis-note">
              <span>
                {{ result.source === 'AI' ? 'AI STYLIST’S NOTE' : 'STYLING NOTE' }}
              </span>
              <p>{{ outfit.reason }}</p>
            </div>
          </div>

          <div class="outfit-grid report-products">
            <div v-for="(item, itemIndex) in outfit.items" :key="item.slot">
              <p class="slot-name">
                {{ String(itemIndex + 1).padStart(2, '0') }} / {{ item.slot }}
              </p>

              <RouterLink
                :to="{ name: 'product-detail', params: { id: item.product.id } }"
                target="_blank"
                class="product-link"
              >
                <ProductCard
                  :name="item.product.name"
                  :brand="item.product.brand"
                  :price="item.product.finalPrice"
                  :image-url="item.product.thumbnailUrl ?? undefined"
                />
              </RouterLink>
            </div>
          </div>
        </div>

        <div class="report-prices">
          <div>
            <span>TOTAL PRICE / 전체 금액</span>
            <strong>{{ formatPrice(outfit.totalPrice) }}</strong>
          </div>

          <div>
            <span>REMAINING / 잔여 예산</span>
            <strong>{{ formatPrice(result.budget - outfit.totalPrice) }}</strong>
          </div>
        </div>

          <div class="outfit-actions">
            <button
              type="button"
              class="secondary-button report-retry"
              :disabled="recommending || savingIndex !== null"
              @click="fetchRecommend(true)"
            >
              {{ recommending ? '다시 고르는 중...' : '다른 코디 추천 ↻' }}
            </button>
            <button
              type="button"
              class="secondary-button"
              :disabled="recommending || savingIndex !== null || savedIndexes.includes(index)"
              @click="saveOutfit(outfit, index)"
            >
              {{ savingIndex === index
                ? '저장 중...'
                : savedIndexes.includes(index)
                  ? '저장됨'
                  : 'SAVE TO ARCHIVE ↗'
              }}
            </button>

            <RouterLink v-if="savedIndexes.includes(index)" to="/mypage?tab=outfits">
              저장한 코디 보기 ↗
            </RouterLink>

            <p v-if="failedIndex === index" class="error-message" role="alert">
              저장하지 못했습니다. 다시 시도해 주세요.
            </p>
          </div>
        </article>
      </section>

    </div>
  </main>
</template>

<style scoped src="../assets/silver.css"></style>

<style scoped>
.profile-summary {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 32px;
  padding: 18px;
  background: var(--silver-panel);
  font-size: 13px;
}

.profile-summary > span,
.form-group label,
.field-label {
  color: #555B64;
  font-size: 12px;
}

.profile-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.profile-tags span {
  padding: 6px 12px;
  background: var(--archive);
  color: #FFFFFF;
}

.profile-summary a:hover {
  text-decoration: underline;
}

.styling-form {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-group input[type='text'] {
  width: 100%;
  height: 52px;
  padding: 0 14px;
  border: 1px solid var(--silver-line);
  border-radius: 0;
  background: transparent;
  font-size: 20px;
}

.form-group input[type='text']:focus {
  outline: 1px solid var(--ink);
}

.budget-slider {
  width: 100%;
  accent-color: var(--ink);
  cursor: pointer;
}

.range-labels {
  display: flex;
  justify-content: space-between;
  color: #555B64;
}

.choices {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(80px, 1fr));
  gap: 5px;
}

.choices button {
  min-height: 48px;
  border: 1px solid var(--silver-line);
  background: transparent;
  color: var(--ink);
  font-size: 13px;
}

.choices button:hover {
  background: var(--silver-panel);
}

.choices button.active {
  border-color: var(--archive);
  background: var(--archive);
  color: #FFFFFF;
}

.checkbox {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-top: 1px solid var(--silver-line);
  border-bottom: 1px solid var(--silver-line);
  font-size: 13px;
  cursor: pointer;
}

.checkbox input {
  width: 20px;
  height: 20px;
  accent-color: var(--ink);
  cursor: pointer;
}

.status-message,
.error-message {
  margin-top: 20px;
}

.result-section {
  margin-top: 40px;
}

.result-section > .secondary-button {
  margin-top: 16px;
}

.outfit {
  margin-top: 20px;
  padding: 24px 18px;
  border: 1px solid var(--silver-line);
  font-size: 13px;
}

.outfit h2 {
  margin-bottom: 12px;
  font-size: 24px;
  font-weight: 400;
  letter-spacing: -0.5px;
}

.outfit-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 16px;
  margin: 24px 0;
}

.slot-name {
  margin-bottom: 10px;
  color: #555B64;
  font-size: 12px;
}

.product-link {
  display: block;
  color: inherit;
  text-decoration: none;
}

.outfit-total {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding-top: 16px;
  border-top: 1px solid var(--silver-line);
}

.outfit-total strong {
  font-size: 20px;
  font-weight: 400;
}

.outfit-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 20px;
}

.outfit-actions a:hover {
  text-decoration: underline;
}

.outfit-actions .error-message {
  margin-top: 0;
}

/* INTELLIGENCE — AI STYLE REPORT */

.result-section .outfit {
  padding: 24px;
  margin-top: 28px;
  background: #F4F5F7;
  border: 1px solid #A9ADB4;
}

.report-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid #15171A;
  font-size: 11px;
  letter-spacing: 1px;
}

.outfit .report-title {
  margin: 24px 0;
  font-size: clamp(28px, 4vw, 44px);
  font-weight: 600;
  letter-spacing: -2px;
  line-height: 1.1;
}

.report-layout {
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  align-items: stretch;
  gap: 12px;
}

.analysis-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 26px;
  background: #181B20;
  color: #F4F5F7;
  min-width: 0;
}

.analysis-label,
.analysis-field span,
.analysis-note > span {
  color: #A9ADB4;
  font-size: 11px;
  letter-spacing: 0.7px;
}

.analysis-panel h3 {
  margin: 0;
  font-size: 28px;
  font-weight: 500;
  letter-spacing: -1px;
  line-height: 1.15;
}

.analysis-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 14px;
  border-top: 1px solid #555B64;
}

.analysis-field strong {
  font-size: 15px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.analysis-note {
  padding-top: 18px;
  border-top: 1px solid #555B64;
}

.analysis-note p {
  margin: 12px 0 0;
  color: #DFE3E8;
  font-size: 13px;
  line-height: 1.9;
  overflow-wrap: anywhere;
}

.outfit .report-products {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  min-width: 0;
}

.report-products > div {
  padding: 12px;
  background: #DFE3E8;
  border: 1px solid transparent;
  transition: border-color 0.2s, background 0.2s;
}

.report-products > div:hover {
  background: #D4D8DE;
  border-color: #A9ADB4;
}

.report-products .slot-name {
  margin: 0 0 8px;
  font-size: 10px;
  letter-spacing: 0.8px;
}

.report-products :deep(.product-card) {
  display: grid;
  grid-template-columns: 90px minmax(0, 1fr);
  align-items: center;
  gap: 16px;
  background: transparent;
  border: none;
  box-shadow: none;
}

.report-products :deep(.product-image) {
  width: 90px;
  height: 110px;
  aspect-ratio: auto;
  overflow: hidden;
  background: #FFFFFF;
}

.report-products :deep(.product-image img) {
  width: 100%;
  height: 100%;
  object-fit: contain;
  transform: none !important;
}

.report-products :deep(.product-info) {
  padding: 0;
  min-width: 0;
  overflow-wrap: anywhere;
}

.report-prices {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 12px;
}

.report-prices > div {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 22px;
  background: #DFE3E8;
}

.report-prices span {
  color: #626871;
  font-size: 11px;
  letter-spacing: 0.5px;
}

.report-prices strong {
  color: #15171A;
  font-size: clamp(20px, 3vw, 30px);
  font-weight: 500;
  letter-spacing: -1px;
}

.result-section .outfit-actions {
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
}

.result-section .outfit-actions .secondary-button {
  width: 100%;
  min-height: 52px;
  background: #181B20;
  border: 1px solid #181B20;
  color: #F4F5F7;
  transition: background 0.2s;
}

.result-section .outfit-actions .secondary-button:hover:not(:disabled) {
  background: #454545;
}

.result-section .outfit-actions .secondary-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 700px) {
  .result-section .outfit {
    padding: 14px;
  }

  .report-layout {
    grid-template-columns: 1fr;
  }

  .analysis-panel {
    padding: 20px;
  }

  .report-header {
    font-size: 9px;
  }

  .report-prices > div {
    padding: 14px;
  }

  .report-products :deep(.product-card) {
    grid-template-columns: 76px minmax(0, 1fr);
    gap: 12px;
  }

  .report-products :deep(.product-image) {
    width: 76px;
    height: 96px;
  }
}

/* INTELLIGENCE — FINAL DESIGN REFINEMENT */

.result-section .outfit {
  padding: 20px;
}

.outfit .report-title {
  margin: 20px 0 16px;
  font-size: clamp(26px, 3vw, 36px);
  letter-spacing: -1.2px;
}

.report-layout {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.analysis-panel {
  padding: 22px;
  gap: 14px;
}

.analysis-panel h3 {
  font-size: 22px;
  font-weight: 600;
  padding-bottom: 18px;
  border-bottom: 1px solid #626871;
}

.analysis-field {
  border-top: none;
  padding-top: 0;
  gap: 5px;
}

.analysis-field strong {
  font-size: 14px;
}

.color-composition {
  display: flex;
  flex-direction: column;
  gap: 12px;
  border-top: 1px solid #626871;
  padding-top: 18px;
  margin-top: 6px;
}

.color-composition > span {
  color: #A9ADB4;
  font-size: 11px;
  letter-spacing: 0.6px;
}

.color-swatches {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(48px, 1fr));
  gap: 5px;
}

.color-swatch {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.color-swatch .swatch {
  height: 30px;
  border: 1px solid #626871;
}

.color-composition small {
  color: #A9ADB4;
  font-size: 10px;
}

.analysis-note {
  border-top: none;
  padding-top: 0;
}

.analysis-note p {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.7;
  word-break: keep-all;
}

.outfit .report-products {
  gap: 8px;
}

.report-products > div {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 10px;
}

.report-products .slot-name {
  position: absolute;
  top: 15px;
  left: 138px;
  margin: 0;
  font-size: 11px;
}

.report-products :deep(.product-card) {
  grid-template-columns: 112px minmax(0, 1fr);
  gap: 14px;
}

.report-products :deep(.product-image) {
  width: 112px;
  height: 140px;
}

.report-products :deep(.product-info) {
  padding-top: 20px;
}

.report-products :deep(.product-name) {
  min-height: 0;
  margin-bottom: 8px;
}

.report-prices {
  gap: 8px;
  margin-top: 10px;
}

.report-prices > div {
  padding: 16px;
  gap: 8px;
}

.report-prices strong {
  font-size: 26px;
  font-weight: 600;
}

.result-section .outfit-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-top: 8px;
}

.result-section .outfit-actions .secondary-button {
  min-height: 48px;
  font-size: 12px;
  letter-spacing: 0.4px;
}

.result-section .outfit-actions .report-retry {
  background: #F4F5F7;
  border: 1px solid #A9ADB4;
  color: #15171A;
}

.result-section .outfit-actions .report-retry:hover:not(:disabled) {
  background: #CDD1D6;
  color: #15171A;
}

.outfit-actions > a,
.outfit-actions > p {
  grid-column: 1 / -1;
}

@media (max-width: 700px) {
  .report-layout {
    grid-template-columns: 1fr;
  }

  .analysis-panel {
    padding: 18px;
  }

  .report-products :deep(.product-card) {
    grid-template-columns: 90px minmax(0, 1fr);
  }

  .report-products :deep(.product-image) {
    width: 90px;
    height: 120px;
  }

  .report-products .slot-name {
    left: 116px;
  }

  .report-prices strong {
    font-size: 20px;
  }
}
.color-swatches {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
}

.color-swatch .swatch {
  height: 36px;
  border: 1px solid #626871;
}

.color-swatch small {
  font-size: 9px;
  letter-spacing: 0.3px;
}

.palette-profile-link {
  color: #DFE3E8;
  font-size: 12px;
  text-decoration: underline;
}

/* BLACK INTELLIGENCE — AI STUDIO */

.silver-page .system-container {
  background:
    radial-gradient(
      ellipse at 50% 0%,
      #29292d 0%,
      transparent 38%
    ),
    linear-gradient(145deg, #191919, #0c0c0d) !important;
  color: #F4F5F7 !important;
  border: 1px solid #444;
  border-radius: 26px;
  box-shadow: 0 16px 45px rgba(0,0,0,.12);
}

/* AI HEADER */

.ai-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid #393939;
}

.ai-brand {
  display: flex;
  align-items: center;
  gap: 16px;
}

.ai-brand img {
  width: 52px;
  height: 52px;
  border: 1px solid #777;
}

.ai-brand > div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ai-brand strong {
  font-size: 25px;
  letter-spacing: -1px;
  color: #F4F5F7;
}

.ai-brand small,
.ai-header .system-label {
  font-size: 10px;
  letter-spacing: 1.5px;
  color: #A9ADB4;
}

/* AI ORB */

.ai-hero {
  text-align: center;
  padding: 16px 0 30px;
  border-bottom: none;
}

.ai-hero > span {
  color: #A9ADB4;
  font-size: 10px;
  letter-spacing: 3px;
}

.ai-hero h1 {
  color: #F4F5F7 !important;
}

.ai-hero p {
  color: #A9ADB4;
  font-size: 13px;
}

.ai-orb {
  position: relative;
  width: 124px;
  height: 124px;
  margin: 0 auto 22px;
  border-radius: 50%;
  background: radial-gradient(
    circle,
    rgba(197,202,209,.2),
    transparent 70%
  );
  animation: orb-spin 18s linear infinite;
}

.orb-ring {
  position: absolute;
  inset: 17px 5px;
  border: 1px solid #A9ADB4;
  border-radius: 50%;
  transform: rotate(var(--angle)) scaleY(.48);
  box-shadow: 0 0 8px rgba(255,255,255,.12);
}

.orb-core {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 8px;
  height: 8px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: #FFFFFF;
  box-shadow: 0 0 22px 6px #A9ADB4;
}

@keyframes orb-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (prefers-reduced-motion: reduce) {
  .ai-orb {
    animation: none;
  }
}

/* FORM GRID */

.styling-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.styling-form > * {
  min-width: 0;
}

.profile-summary,
.budget-module,
.gender-module,
.styling-form .checkbox {
  padding: 22px;
  margin: 0;
  background: #1C1C1E;
  border: 1px solid #3D3D40;
  border-radius: 16px;
  color: #F4F5F7;
}

.profile-summary {
  justify-content: center;
  gap: 18px;
}

.profile-summary > span,
.form-group label,
.field-label {
  color: #B5BAC4;
  font-size: 11px;
  letter-spacing: .6px;
}

.profile-summary p {
  color: #F4F5F7;
  font-size: 15px;
}

.profile-summary a {
  color: #DFE3E8;
}

.profile-tags {
  gap: 6px;
}

.profile-tags span {
  padding: 7px 12px;
  background: transparent;
  border: 1px solid #555;
  border-radius: 30px;
  color: #F4F5F7;
}

/* BUDGET */

.budget-module {
  justify-content: center;
  gap: 14px;
}

.budget-module input[type='text'] {
  height: 54px;
  padding: 0;
  background: transparent;
  color: #F4F5F7;
  border: none;
  border-bottom: 1px solid #444;
  border-radius: 0;
  font-size: 32px;
  font-weight: 600;
}

.budget-module input[type='text']:focus {
  outline: none;
  border-bottom-color: #DFE3E8;
}

.budget-slider {
  accent-color: #DFE3E8;
}

.range-labels {
  color: #A9ADB4;
}

/* OCCASION */

.occasion-module {
  grid-column: 1 / -1;
  padding: 18px 0;
}

.occasion-module .choices {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.styling-form .choices button {
  min-height: 46px;
  padding: 10px;
  background: #1C1C1E;
  color: #DFE3E8;
  border: 1px solid #444;
  border-radius: 12px;
  transition: background .2s, border-color .2s;
}

.styling-form .choices button:hover {
  background: #353535;
  border-color: #777;
}

.styling-form .choices button.active {
  background: #DFE3E8;
  border-color: #DFE3E8;
  color: #15171A;
}

.occasion-module .choices button {
  min-height: 76px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 6px;
}

.occasion-module .choices button::before {
  font-size: 23px;
  font-weight: 400;
  line-height: 1;
}

.occasion-module .choices button:nth-child(1)::before {
  content: '☕︎';
}

.occasion-module .choices button:nth-child(2)::before {
  content: '♡';
}

.occasion-module .choices button:nth-child(3)::before {
  content: '▣';
}

.occasion-module .choices button:nth-child(4)::before {
  content: '✈︎';
}

/* GENDER */

.gender-module .choices {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.gender-module .choices button {
  border-radius: 30px;
  min-height: 36px;
}

/* OUTER SWITCH */

.styling-form .checkbox {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.styling-form .checkbox input {
  appearance: none;
  position: relative;
  width: 44px;
  height: 24px;
  flex-shrink: 0;
  border: 1px solid #666;
  border-radius: 30px;
  background: #444;
  transition: background .2s;
}

.styling-form .checkbox input::after {
  content: '';
  position: absolute;
  top: 3px;
  left: 3px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #F4F5F7;
  transition: transform .2s;
}

.styling-form .checkbox input:checked {
  background: #A9ADB4;
}

.styling-form .checkbox input:checked::after {
  transform: translateX(20px);
}

/* GENERATE BUTTON */

.styling-form .primary-button {
  grid-column: 1 / -1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  min-height: 72px;
  padding: 18px 24px;
  margin-top: 8px;
  border: 1px solid #DFE3E8;
  border-radius: 14px;
  background: linear-gradient(110deg, #F4F5F7, #B2B8C1);
  color: #15171A;
  transition: background .2s;
}

.styling-form .primary-button:hover:not(:disabled) {
  background: #FFFFFF;
  color: #15171A;
}

.generate-label {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
}

.generate-label strong {
  font-size: 15px;
  letter-spacing: 1px;
}

.generate-label small {
  color: #555B64;
  font-size: 11px;
}

.generate-arrow {
  font-size: 26px;
}

.styling-form .primary-button:disabled {
  opacity: .5;
  cursor: not-allowed;
}

/* AI RESULT — DARK REPORT */

.result-section .outfit {
  background: #141415;
  border: 1px solid #444;
  border-radius: 18px;
  color: #F4F5F7;
}

.report-header {
  color: #A9ADB4;
  border-bottom-color: #444;
}

.outfit .report-title {
  color: #F4F5F7;
}

.analysis-panel {
  background: #1C1C1E;
  border: 1px solid #3D3D40;
  border-radius: 14px;
}

.report-products > div {
  background: #1C1C1E;
  border: 1px solid #3D3D40;
  border-radius: 12px;
}

.report-products > div:hover {
  background: #29292C;
  border-color: #777;
}

.report-products .slot-name {
  color: #A9ADB4;
}

.report-products :deep(.product-image) {
  border-radius: 8px;
}

.report-products :deep(.product-info),
.report-products :deep(.product-name),
.report-products :deep(.product-price) {
  color: #F4F5F7;
}

.report-products :deep(.product-brand) {
  color: #A9ADB4;
}

.report-prices > div {
  background: #1C1C1E;
  border: 1px solid #3D3D40;
  border-radius: 12px;
}

.report-prices span {
  color: #A9ADB4;
}

.report-prices strong {
  color: #F4F5F7;
}

.result-section .outfit-actions .secondary-button {
  background: #DFE3E8;
  color: #15171A;
  border: 1px solid #DFE3E8;
  border-radius: 30px;
}

.result-section .outfit-actions .report-retry,
.result-section > .secondary-button {
  background: transparent;
  color: #F4F5F7;
  border: 1px solid #666;
  border-radius: 30px;
}

.result-section .outfit-actions .secondary-button:hover:not(:disabled) {
  background: #FFFFFF;
  color: #15171A;
}

.status-message {
  color: #A9ADB4;
}

.error-message {
  color: #FFAAAA;
}

.outfit-actions > a {
  color: #DFE3E8;
}

/* KEYBOARD FOCUS */

.styling-form button:focus-visible,
.styling-form input:focus-visible,
.result-section button:focus-visible {
  outline: 2px solid #DFE3E8;
  outline-offset: 3px;
}

/* RESPONSIVE */

@media (max-width: 700px) {
  .silver-page .system-container {
    border-radius: 18px;
  }

  .styling-form {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .ai-header .system-label {
    font-size: 9px;
    letter-spacing: 0;
  }

  .profile-summary,
  .budget-module,
  .gender-module {
    padding: 18px;
  }

  .occasion-module .choices {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .ai-orb {
    width: 100px;
    height: 100px;
  }

  .budget-module input[type='text'] {
    font-size: 28px;
  }
}
.profile-summary {
  margin-bottom: 20px;
}
</style>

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

      <div class="system-header">
        <span class="system-logo">CoDI*</span>
        <span class="system-label">SYSTEM 002 / AI STYLING</span>
      </div>

      <div class="detail-heading">
        <span>PERSONAL STYLING</span>
        <h1>AI STYLING.</h1>
        <p>AI 코디 추천</p>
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
          {{ recommending ? '코디 구성 중...' : 'AI 추천 받기' }}
          <span>↗</span>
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
          <h2>LOOK {{ index + 1 }}</h2>
          <p>{{ outfit.reason }}</p>

          <div class="outfit-grid">
            <div v-for="item in outfit.items" :key="item.slot">
              <p class="slot-name">{{ slotNames[item.slot] || item.slot }}</p>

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

          <p class="outfit-total">
            <span>합계</span>
            <strong>{{ formatPrice(outfit.totalPrice) }}</strong>
          </p>

          <div class="outfit-actions">
            <button
              type="button"
              class="secondary-button"
              :disabled="recommending || savingIndex !== null || savedIndexes.includes(index)"
              @click="saveOutfit(outfit, index)"
            >
              {{ savingIndex === index ? '저장 중...' : savedIndexes.includes(index) ? '저장됨' : '코디 저장' }}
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
.choices button {
  cursor: pointer;
}

.outfit-actions {
  flex-wrap: wrap;
}

.product-link {
  cursor: pointer;
}

@media (max-width: 600px) {
  .outfit-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }
}
</style>


<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import { getPersonalTone } from '@/utils/personalTone'

const auth = useAuthStore()

interface Option {
  code: string
  label: string
}

interface StyleTag {
  id: number
  name: string
}

interface Profile {
  gender: 'M' | 'F' | 'N' | null
  height: number | null
  weight: number | null
  shoeSize: number | null
  bodyType: string | null
  personalColor: string | null
  styleTags: StyleTag[]
  preferredColors: string[]
  avoidColors: string[]
}

const gender = ref<Profile['gender']>(null)
const height = ref<number | ''>('')
const weight = ref<number | ''>('')
const shoeSize = ref<number | ''>('')

const bodyType = ref<string | null>(null)
const personalColor = ref<string | null>(null)
const diagramTone = computed(() =>
  getPersonalTone(personalColor.value)
)

const styleTagIds = ref<number[]>([])
const preferredColors = ref<string[]>([])
const avoidColors = ref<string[]>([])

const bodyTypes = ref<Option[]>([])
const personalColors = ref<Option[]>([])
const styleTags = ref<StyleTag[]>([])

const loading = ref(true)
const ready = ref(false)
const saving = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const genders = [
  { code: 'M', label: 'MALE', ko: '남성' },
  { code: 'F', label: 'FEMALE', ko: '여성' },
  { code: 'N', label: 'UNSPECIFIED', ko: '선택 안 함' },
] as const

const colors = [
  { code: 'BLACK', label: '블랙', hex: '#111111' },
  { code: 'WHITE', label: '화이트', hex: '#FFFFFF' },
  { code: 'GRAY', label: '그레이', hex: '#888888' },
  { code: 'NAVY', label: '네이비', hex: '#243247' },
  { code: 'BLUE', label: '블루', hex: '#3469B9' },
  { code: 'SKYBLUE', label: '스카이블루', hex: '#A7CDE9' },
  { code: 'BEIGE', label: '베이지', hex: '#D5C0A0' },
  { code: 'BROWN', label: '브라운', hex: '#79543C' },
  { code: 'KHAKI', label: '카키', hex: '#777B4D' },
  { code: 'GREEN', label: '그린', hex: '#42774C' },
  { code: 'RED', label: '레드', hex: '#B92D35' },
  { code: 'PINK', label: '핑크', hex: '#E9A8BB' },
  { code: 'YELLOW', label: '옐로', hex: '#F0D255' },
  { code: 'PURPLE', label: '퍼플', hex: '#8464A6' },
  { code: 'ORANGE', label: '오렌지', hex: '#E58C43' },
  { code: 'IVORY', label: '아이보리', hex: '#F3EDDD' },
]

const personalPalettes: Record<string, string[]> = {
  SPRING_WARM: ['#F2BB9A', '#F6DC89', '#A7C18A'],
  SUMMER_COOL: ['#D7A7C0', '#AAB9DA', '#C5B7D4'],
  AUTUMN_WARM: ['#B97743', '#827744', '#B49A70'],
  WINTER_COOL: ['#202B51', '#B22D55', '#353535'],
}

function applyProfile(data: Profile) {
  gender.value = data.gender
  height.value = data.height ?? ''
  weight.value = data.weight ?? ''
  shoeSize.value = data.shoeSize ?? ''

  bodyType.value = data.bodyType
  personalColor.value = data.personalColor

  styleTagIds.value = data.styleTags.map(
    tag => tag.id
  )

  preferredColors.value = data.preferredColors
  avoidColors.value = data.avoidColors
}

async function loadProfile() {
  loading.value = true
  ready.value = false
  errorMessage.value = ''

  try {
    const [options, tags] = await Promise.all([
      http.get('/outfits/options'),
      http.get<StyleTag[]>('/style-tags'),
    ])

    bodyTypes.value = options.data.bodyTypes
    personalColors.value = options.data.personalColors
    styleTags.value = tags.data

    try {
      const { data } = await http.get<Profile>(
        '/users/me/profile'
      )

      applyProfile(data)
    } catch (error) {
      if (
        !isAxiosError(error) ||
        error.response?.status !== 404
      ) {
        throw error
      }
    }

    ready.value = true
  } catch (error) {
    errorMessage.value = isAxiosError(error)
      ? error.response?.data?.message ||
        '프로필 정보를 불러오지 못했습니다.'
      : '프로필 정보를 불러오지 못했습니다.'
  } finally {
    loading.value = false
  }
}

function toggleStyle(id: number) {
  if (styleTagIds.value.includes(id)) {
    styleTagIds.value = styleTagIds.value.filter(
      value => value !== id
    )
  } else if (styleTagIds.value.length < 3) {
    styleTagIds.value.push(id)
  }
}

function toggleColor(
  type: 'preferred' | 'avoid',
  code: string
) {
  const target = type === 'preferred'
    ? preferredColors
    : avoidColors

  const opposite = type === 'preferred'
    ? avoidColors
    : preferredColors

  if (target.value.includes(code)) {
    target.value = target.value.filter(
      value => value !== code
    )
    return
  }

  if (
    target.value.length >= 5 ||
    opposite.value.includes(code)
  ) {
    return
  }

  target.value.push(code)
}

function isColorDisabled(
  type: 'preferred' | 'avoid',
  code: string
) {
  const target = type === 'preferred'
    ? preferredColors.value
    : avoidColors.value

  const opposite = type === 'preferred'
    ? avoidColors.value
    : preferredColors.value

  return opposite.includes(code) ||
    (target.length >= 5 && !target.includes(code))
}

function validNumber(
  value: number | '',
  min: number,
  max: number,
  step = 1
) {
  return value === '' || (
    typeof value === 'number' &&
    Number.isInteger(value) &&
    value >= min &&
    value <= max &&
    value % step === 0
  )
}

async function saveProfile() {
  if (saving.value || !ready.value) return

  errorMessage.value = ''
  successMessage.value = ''

  if (!validNumber(height.value, 100, 250)) {
    errorMessage.value = '키는 100~250cm로 입력해 주세요.'
    return
  }

  if (!validNumber(weight.value, 20, 250)) {
    errorMessage.value = '몸무게는 20~250kg로 입력해 주세요.'
    return
  }

  if (!validNumber(shoeSize.value, 200, 320, 5)) {
    errorMessage.value =
      '신발 사이즈는 200~320mm, 5mm 단위로 입력해 주세요.'
    return
  }

  if (
    styleTagIds.value.length < 1 ||
    styleTagIds.value.length > 3
  ) {
    errorMessage.value =
      '선호 스타일을 1~3개 선택해 주세요.'
    return
  }

  saving.value = true

  try {
    const { data } = await http.put<Profile>(
      '/users/me/profile',
      {
        gender: gender.value,
        height: height.value === '' ? null : height.value,
        weight: weight.value === '' ? null : weight.value,
        shoeSize: shoeSize.value === '' ? null : shoeSize.value,
        bodyType: bodyType.value,
        personalColor: personalColor.value,
        styleTagIds: styleTagIds.value,
        preferredColors: preferredColors.value,
        avoidColors: avoidColors.value,
      }
    )

    applyProfile(data)

    if (auth.user) {
      auth.user.hasProfile = true
    }

    successMessage.value =
      '스타일 프로필이 저장되었습니다.'
  } catch (error) {
    errorMessage.value = isAxiosError(error)
      ? error.response?.data?.message ||
        '프로필 저장에 실패했습니다.'
      : '잠시 후 다시 시도해 주세요.'
  } finally {
    saving.value = false
  }
}

onMounted(loadProfile)
</script>

<template>
  <div class="profile-system">

    <p v-if="loading" class="status">
      LOADING PARAMETERS...
    </p>

    <div v-else-if="!ready">
      <p class="error">{{ errorMessage }}</p>

      <button
        type="button"
        class="update-button"
        @click="loadProfile"
      >
        RETRY <span>↗</span>
      </button>
    </div>

    <form v-else @submit.prevent="saveProfile">

      <!-- 01 / BODY PARAMETERS -->
      <section class="body-panel">

        <div class="section-header">
          <h3>01 / BODY PARAMETERS</h3>
          <span>P.01</span>
        </div>

        <div class="measurement-grid">

          
        <div class="diagram">
        <svg
            viewBox="0 0 150 150"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
        >
            <g
            fill="none"
            :stroke="diagramTone.grid"
            stroke-width="0.6"
            >
            <circle cx="75" cy="75" r="20"/>
            <circle cx="75" cy="75" r="40"/>
            <circle cx="75" cy="75" r="60"/>
            <path d="M75 0 V150 M0 75 H150"/>
            </g>

            <path
            d="M75 15 L135 75 L75 135 L15 75 Z"
            :stroke="diagramTone.diamond"
            :fill="diagramTone.grid"
            :fill-opacity="diagramTone.opacity"
            stroke-width="1"
            />

            <rect
            x="35"
            y="35"
            width="80"
            height="80"
            :stroke="diagramTone.square"
            :fill="diagramTone.square"
            :fill-opacity="diagramTone.opacity"
            stroke-width="1"
            />

            <circle
            cx="75"
            cy="75"
            r="5"
            :fill="diagramTone.diamond"
            />

            <text
            x="80"
            y="68"
            font-size="7"
            fill="#15171A"
            >
            P.01
            </text>
        </svg>
        </div>


          <div class="measurements">

            <label class="measurement">
              <span>HEIGHT / 키</span>
              <div class="number-field">
                <input
                  v-model.number="height"
                  type="number"
                  min="100"
                  max="250"
                  step="1"
                  placeholder="—"
                />
                <span>CM</span>
              </div>
            </label>

            <label class="measurement">
              <span>WEIGHT / 몸무게</span>
              <div class="number-field">
                <input
                  v-model.number="weight"
                  type="number"
                  min="20"
                  max="250"
                  step="1"
                  placeholder="—"
                />
                <span>KG</span>
              </div>
            </label>

            <label class="measurement">
              <span>FOOT SIZE / 신발 사이즈</span>
              <div class="number-field">
                <input
                  v-model.number="shoeSize"
                  type="number"
                  min="200"
                  max="320"
                  step="5"
                  placeholder="—"
                />
                <span>MM</span>
              </div>
            </label>

          </div>
        </div>

        <p class="field-title">GENDER / 성별</p>

        <div class="gender-grid">
          <button
            v-for="item in genders"
            :key="item.code"
            type="button"
            class="option-button"
            :class="{ selected: gender === item.code }"
            :aria-pressed="gender === item.code"
            @click="gender =
              gender === item.code ? null : item.code"
          >
            <span>{{ item.label }}</span>
            <small>{{ item.ko }}</small>
          </button>
        </div>

        <p class="field-title">BODY TYPE / 체형</p>

        <div class="body-type-grid">
          <button
            v-for="item in bodyTypes"
            :key="item.code"
            type="button"
            class="option-button"
            :class="{ selected: bodyType === item.code }"
            :aria-pressed="bodyType === item.code"
            @click="bodyType =
              bodyType === item.code ? null : item.code"
          >
            <span>{{ item.code }}</span>
            <small>{{ item.label }}</small>
          </button>
        </div>

      </section>

      <!-- 02 / PERSONAL COLOR -->
      <section class="profile-section">

        <div class="section-header">
          <h3>02 / CHROMATIC CLASSIFICATION</h3>
          <span>P.02</span>
        </div>

        <p class="description">
          PERSONAL COLOR / 퍼스널컬러
        </p>

        <div class="personal-grid">
          <button
            v-for="item in personalColors"
            :key="item.code"
            type="button"
            class="personal-card"
            :class="{
              active: personalColor === item.code
            }"
            :aria-pressed="personalColor === item.code"
            @click="personalColor =
              personalColor === item.code
                ? null : item.code"
          >
            <div class="personal-palette">
              <span
                v-for="color in personalPalettes[item.code]"
                :key="color"
                :style="{ backgroundColor: color }"
              ></span>
            </div>

            <span class="personal-code">
              {{ item.code.replace(/_/g, ' ') }}
            </span>

            <small>{{ item.label }}</small>
          </button>
        </div>

      </section>

      <!-- 03 / STYLE TAGS -->
      <section class="profile-section">

        <div class="section-header">
          <h3>03 / STYLE CLASSIFICATION</h3>
          <span>{{ styleTagIds.length }} / 3</span>
        </div>

        <p class="description">
          선호 스타일 / 필수 1~3개
        </p>

        <div class="tag-list">
          <button
            v-for="tag in styleTags"
            :key="tag.id"
            type="button"
            class="tag-button"
            :class="{
              selected: styleTagIds.includes(tag.id)
            }"
            :aria-pressed="styleTagIds.includes(tag.id)"
            :disabled="
              styleTagIds.length >= 3 &&
              !styleTagIds.includes(tag.id)
            "
            @click="toggleStyle(tag.id)"
          >
            {{ tag.name }}
          </button>
        </div>

      </section>

      <!-- 04 / PREFERRED COLORS -->
      <section class="profile-section">

        <div class="section-header">
          <h3>04 / PREFERRED COLORS</h3>
          <span>{{ preferredColors.length }} / 5</span>
        </div>

        <p class="description">
          선호하는 색상 / 최대 5개
        </p>

        <div class="color-grid">
          <button
            v-for="color in colors"
            :key="color.code"
            type="button"
            class="color-button"
            :aria-label="color.label"
            :aria-pressed="
              preferredColors.includes(color.code)
            "
            :disabled="
              isColorDisabled('preferred', color.code)
            "
            @click="toggleColor('preferred', color.code)"
          >
            <span
              class="swatch"
              :class="{
                active: preferredColors.includes(color.code)
              }"
              :style="{ backgroundColor: color.hex }"
            >
              <span
                v-if="preferredColors.includes(color.code)"
                class="selection-mark"
              >
                ✓
              </span>
            </span>

            <span class="color-code">
              {{ color.code }}
            </span>

            <small>{{ color.label }}</small>
          </button>
        </div>

      </section>

      <!-- 05 / EXCLUDED COLORS -->
      <section class="profile-section">

        <div class="section-header">
          <h3>05 / EXCLUDED COLORS</h3>
          <span>{{ avoidColors.length }} / 5</span>
        </div>

        <p class="description">
          피하고 싶은 색상 / 최대 5개
        </p>

        <div class="color-grid">
          <button
            v-for="color in colors"
            :key="color.code"
            type="button"
            class="color-button"
            :aria-label="color.label"
            :aria-pressed="
              avoidColors.includes(color.code)
            "
            :disabled="
              isColorDisabled('avoid', color.code)
            "
            @click="toggleColor('avoid', color.code)"
          >
            <span
              class="swatch"
              :class="{
                active: avoidColors.includes(color.code)
              }"
              :style="{ backgroundColor: color.hex }"
            >
              <span
                v-if="avoidColors.includes(color.code)"
                class="selection-mark"
              >
                ×
              </span>
            </span>

            <span class="color-code">
              {{ color.code }}
            </span>

            <small>{{ color.label }}</small>
          </button>
        </div>

      </section>

      <!-- SAVE -->
      <p
        v-if="errorMessage"
        class="error"
        role="alert"
      >
        {{ errorMessage }}
      </p>

      <p
        v-if="successMessage"
        class="success"
        role="status"
      >
        {{ successMessage }}
      </p>

      <button
        type="submit"
        class="update-button"
        :disabled="saving"
      >
        {{
          saving
            ? 'UPDATING PARAMETERS...'
            : 'UPDATE PARAMETERS'
        }}

        <span>↗</span>
      </button>

    </form>
  </div>
</template>

<style scoped>
.profile-system {
  --base: #F4F5F7;
  --panel: #DFE3E8;
  --line: #A9ADB4;
  --ink: #15171A;
  --dark: #181B20;

  width: 100%;
  color: var(--ink);
  font-family: Arial, 'Noto Sans KR', sans-serif;
}

.profile-system * {
  box-sizing: border-box;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.section-header h3 {
  margin: 0;
  color: var(--ink);
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.2px;
}

.section-header > span {
  color: #555B64;
  font-size: 11px;
  white-space: nowrap;
}

.body-panel {
  padding: 20px;
  margin-bottom: 32px;
  background: var(--panel);
}

.measurement-grid {
  display: grid;
  grid-template-columns: 44% minmax(0, 1fr);
  align-items: center;
  gap: 24px;
  margin: 24px 0 32px;
}

.diagram {
  width: 100%;
  aspect-ratio: 1;
}

.diagram svg {
  display: block;
  width: 100%;
  height: 100%;
}

.measurements {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.measurement {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.measurement > span {
  color: #555B64;
  font-size: 11px;
}

.number-field {
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid var(--line);
}

.number-field input {
  width: 100%;
  min-width: 0;
  padding: 6px 0 10px;
  border: none;
  border-radius: 0;
  outline: none;
  background: transparent;
  color: var(--ink);
  font-size: 32px;
  font-weight: 400;
}

.number-field:focus-within {
  border-color: var(--ink);
}

.number-field input::placeholder {
  color: #858B94;
}

.number-field > span {
  color: #555B64;
  font-size: 11px;
}

.field-title {
  margin: 24px 0 10px;
  color: #555B64;
  font-size: 12px;
}

.gender-grid,
.body-type-grid {
  display: grid;
  gap: 4px;
}

.gender-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.body-type-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.option-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 62px;
  padding: 10px 4px;
  border: 1px solid transparent;
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  font-size: 11px;
  cursor: pointer;
  transition: background-color .2s;
}

.option-button small {
  color: inherit;
  font-size: 10px;
  opacity: .75;
}

.option-button:hover {
  border-color: var(--ink);
}

.option-button.selected {
  background: var(--dark);
  color: #FFFFFF;
}

.profile-section {
  padding-bottom: 28px;
  margin-bottom: 28px;
  border-bottom: 1px solid var(--line);
}

.description {
  margin: 10px 0 20px;
  color: #555B64;
  font-size: 12px;
}

.personal-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
}

.personal-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  text-align: left;
  cursor: pointer;
}

.personal-card:hover {
  background: var(--panel);
}

.personal-card.active {
  outline: 2px solid var(--ink);
  outline-offset: -2px;
}

.personal-palette {
  display: flex;
  margin-bottom: 6px;
}

.personal-palette span {
  flex: 1;
  height: 36px;
}

.personal-code {
  font-size: 12px;
}

.personal-card small {
  color: #555B64;
  font-size: 11px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.tag-button {
  min-width: 95px;
  padding: 12px 18px;
  border: 1px solid var(--line);
  border-radius: 0;
  background: var(--base);
  color: var(--ink);
  font-size: 12px;
  text-transform: uppercase;
  cursor: pointer;
}

.tag-button:hover {
  border-color: var(--ink);
}

.tag-button.selected {
  background: var(--dark);
  border-color: var(--dark);
  color: #FFFFFF;
}

.tag-button:disabled {
  opacity: .35;
  cursor: not-allowed;
}

.color-grid {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  gap: 18px 5px;
}

.color-button {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
  padding: 0;
  border: none;
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  cursor: pointer;
}

.swatch {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 38px;
  border: 1px solid var(--line);
}

.swatch.active {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.selection-mark {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  background: var(--dark);
  color: #FFFFFF;
  font-size: 12px;
}

.color-code {
  margin-top: 4px;
  font-size: 10px;
  overflow-wrap: anywhere;
}

.color-button small {
  color: #555B64;
  font-size: 10px;
}

.color-button:disabled {
  opacity: .3;
  cursor: not-allowed;
}

.update-button {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  min-height: 56px;
  padding: 18px;
  border: none;
  border-radius: 0;
  background: var(--dark);
  color: #FFFFFF;
  font-size: 13px;
  letter-spacing: .3px;
  cursor: pointer;
  transition: background-color .2s;
}

.update-button:hover {
  background: #30353D;
}

.update-button:disabled {
  opacity: .5;
  cursor: not-allowed;
}

.error {
  margin: 0 0 20px;
  color: #B32626;
  font-size: 13px;
}

.success {
  margin: 0 0 20px;
  color: #28634B;
  font-size: 13px;
}

.status {
  color: #555B64;
  font-size: 13px;
}

@media (max-width: 600px) {
  .body-panel {
    padding: 12px;
  }

  .measurement-grid {
    gap: 12px;
  }

  .measurements {
    gap: 12px;
  }

  .number-field input {
    font-size: 24px;
  }

  .section-header h3 {
    font-size: 11px;
  }

  .option-button {
    font-size: 9px;
  }

  .option-button small {
    font-size: 9px;
  }

  .color-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .personal-card {
    padding: 10px;
  }
}

.diagram svg g,
.diagram svg circle,
.diagram svg path,
.diagram svg rect {
  transition:
    stroke 0.6s ease,
    fill 0.6s ease,
    fill-opacity 0.6s ease;
}

@media (prefers-reduced-motion: reduce) {
  .diagram svg * {
    transition: none;
  }
}
</style>

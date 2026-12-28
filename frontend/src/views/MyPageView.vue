
<script setup lang="ts">
import AccountWithdrawal from '@/components/AccountWithdrawal.vue'
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import { getPersonalTone } from '@/utils/personalTone'
import StyleProfile from '@/components/StyleProfile.vue'
import OrderHistory from '@/components/OrderHistory.vue'
import OutfitArchive from '@/components/OutfitArchive.vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

type Tab = 'home' | 'account' | 'profile' | 'orders' | 'outfits'

const tabs: Tab[] = ['account', 'profile', 'orders', 'outfits']

const activeTab = computed<Tab>(
  () => tabs.find((tab) => tab === route.query.tab) ?? 'home'
)

interface UserMe {
  id: number
  email: string
  nickname: string
  phone: string | null
  address: string | null
  role: string
  provider: string
  hasProfile: boolean
}

interface Profile {
  height: number | null
  weight: number | null
  personalColor: string | null
  styleTags: { id: number; name: string }[]
  preferredColors: string[]
}

interface Outfit {
  id: number
  title: string
  thumbnailUrl: string | null
}

const user = ref<UserMe | null>(null)
const profile = ref<Profile | null>(null)
const diagramTone = computed(() =>
  getPersonalTone(profile.value?.personalColor)
)
const archiveImage = ref('')

const nickname = ref('')
const phone = ref('')
const address = ref('')

const loading = ref(true)
const saving = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const summaryError = ref('')

const colorMap: Record<string, string> = {
  BLACK: '#111111',
  WHITE: '#FFFFFF',
  GRAY: '#888888',
  NAVY: '#243247',
  BLUE: '#3469B9',
  SKYBLUE: '#A7CDE9',
  BEIGE: '#D5C0A0',
  BROWN: '#79543C',
  KHAKI: '#777B4D',
  GREEN: '#42774C',
  RED: '#B92D35',
  PINK: '#E9A8BB',
  YELLOW: '#F0D255',
  PURPLE: '#8464A6',
  ORANGE: '#E58C43',
  IVORY: '#F3EDDD',
}

const userNumber = computed(() =>
  String(user.value?.id ?? 0).padStart(2, '0')
)

const displayName = computed(() =>
  (user.value?.nickname || auth.user?.nickname || 'MEMBER')
    .toUpperCase()
)

const styleName = computed(() =>
  profile.value?.styleTags?.length
    ? profile.value.styleTags
        .map(tag => tag.name)
        .join(' / ')
        .toUpperCase()
    : 'NOT CONFIGURED'
)

const palette = computed(() => {
  const selected = profile.value?.preferredColors ?? []

  if (!selected.length) {
    return ['#111111', '#777777', '#D7D7D7', '#A8B4C2']
  }

  return selected.map(code => colorMap[code] || '#CCCCCC')
})

function getError(error: unknown, fallback: string) {
  return isAxiosError(error)
    ? error.response?.data?.message || fallback
    : fallback
}

function applyUser(data: UserMe) {
  user.value = data
  nickname.value = data.nickname
  phone.value = data.phone ?? ''
  address.value = data.address ?? ''

  if (auth.user) {
    auth.user.nickname = data.nickname
    auth.user.hasProfile = data.hasProfile
  }
}

async function fetchUser() {
  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<UserMe>('/users/me')
    applyUser(data)
  } catch (error) {
    errorMessage.value = getError(
      error,
      '회원 정보를 불러오지 못했습니다.'
    )
  } finally {
    loading.value = false
  }
}

async function fetchSummary() {
  summaryError.value = ''

  await Promise.all([
    (async () => {
      try {
        const { data } = await http.get<Profile>(
          '/users/me/profile'
        )
        profile.value = data
      } catch (error) {
        if (
          isAxiosError(error) &&
          error.response?.status === 404
        ) {
          profile.value = null
        } else {
          summaryError.value =
            '스타일 정보를 불러오지 못했습니다.'
        }
      }
    })(),

    (async () => {
      try {
        const { data } = await http.get<{
          items: Outfit[]
        }>('/outfits', {
          params: {
            page: 1,
            pageSize: 1,
          },
        })

        archiveImage.value =
          data.items?.[0]?.thumbnailUrl || ''
      } catch {
        archiveImage.value = ''
      }
    })(),
  ])
}

async function saveUser() {
  errorMessage.value = ''
  successMessage.value = ''

  if (
    nickname.value.trim().length < 2 ||
    nickname.value.trim().length > 20
  ) {
    errorMessage.value =
      '닉네임은 2~20자로 입력해 주세요.'
    return
  }

  if (
    phone.value.trim() &&
    !/^01[0-9]-?\d{3,4}-?\d{4}$/.test(phone.value.trim())
  ) {
    errorMessage.value =
      '올바른 휴대전화 번호를 입력해 주세요.'
    return
  }

  saving.value = true

  try {
    const { data } = await http.patch<UserMe>(
      '/users/me',
      {
        nickname: nickname.value.trim(),
        phone: phone.value.trim() || null,
        address: address.value.trim() || null,
      }
    )

    applyUser(data)
    successMessage.value = '회원 정보가 저장되었습니다.'
  } catch (error) {
    errorMessage.value = getError(
      error,
      '회원 정보 저장에 실패했습니다.'
    )
  } finally {
    saving.value = false
  }
}

function openTab(tab: Tab) {
  router.push({
    path: '/mypage',
    query: tab === 'home' ? {} : { tab },
  })
}

watch(activeTab, (tab) => {
  if (route.path !== '/mypage') return

  errorMessage.value = ''
  successMessage.value = ''

  if (tab === 'home') {
    fetchSummary()
  }

  if (tab === 'account') {
    fetchUser()
  }

  window.scrollTo({
    top: 0,
    behavior: 'smooth',
  })
})

async function disconnect() {
  try {
    await auth.logout()
    await router.push('/login')
  } catch {
    errorMessage.value = '로그아웃에 실패했습니다.'
  }
}

onMounted(async () => {
  await fetchUser()
  await fetchSummary()
})
</script>

<template>
  <main class="mypage">
    <div class="system-container">

      <!-- SYSTEM HEADER -->
      <div class="system-header">
        <span class="system-logo">CoDI*</span>
        <span class="system-label">
          SYSTEM 001 / USER INTERFACE
        </span>
      </div>

      <!-- USER TITLE -->
      <div class="user-heading">
        <h1>USER / {{ userNumber }}</h1>
        <span class="username">{{ displayName }}</span>
      </div>

      <p v-if="loading" class="status-message">
        LOADING USER DATA...
      </p>

      <p v-if="errorMessage && activeTab === 'home'"
         class="error-message">
        {{ errorMessage }}
      </p>

      <!-- MAIN DASHBOARD -->
      <div v-if="activeTab === 'home'" class="module-grid">

        <!-- MODULE 01 : STYLE PROFILE -->
        <button
          type="button"
          class="module profile-module"
          @click="openTab('profile')"
        >
          <div class="module-top">
            <span>MODULE 01 / STYLE PROFILE</span>
            <span class="arrow">↗</span>
          </div>

          <div class="profile-layout">

            <!-- ORIGINAL GEOMETRIC GRAPHIC -->
            
        <div class="diagram">
        <svg
            viewBox="0 0 150 150"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
        >
            <!-- 원형 도면 및 기준선 -->
            <g
            fill="none"
            :stroke="diagramTone.grid"
            stroke-width="0.6"
            >
            <circle cx="75" cy="75" r="20" />
            <circle cx="75" cy="75" r="40" />
            <circle cx="75" cy="75" r="60" />
            <path d="M75 0 V150 M0 75 H150" />
            </g>

            <!-- 마름모 -->
            <path
            d="M75 15 L135 75 L75 135 L15 75 Z"
            :stroke="diagramTone.diamond"
            :fill="diagramTone.grid"
            :fill-opacity="diagramTone.opacity"
            stroke-width="1"
            />

            <!-- 사각형 -->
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

            <!-- 중심점 -->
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


            <!-- PERSONAL PARAMETERS -->
            <div class="parameters">
              <p class="parameter-label">
                PERSONAL PARAMETERS
              </p>

              <p class="body-values">
                {{ profile?.height ?? '—' }}
                /
                {{ profile?.weight ?? '—' }}
              </p>

              <p class="measurement-label">
                HEIGHT / WEIGHT
              </p>

              <div class="parameter-divider"></div>

              <p class="style-label">
                STYLE — {{ styleName }}
              </p>

              <div class="palette">
                <span
                  v-for="(color, index) in palette"
                  :key="index"
                  :style="{ backgroundColor: color }"
                ></span>
              </div>
            </div>
          </div>

          <div class="configure-label">
            [ CONFIGURE PROFILE ]
          </div>
        </button>

        <!-- MODULE 02 : ACCOUNT -->
        <button
          type="button"
          class="module small-module"
          @click="openTab('account')"
        >
          <div class="module-top">
            <span>MODULE 02</span>
            <span class="arrow">↗</span>
          </div>

          <h2>ACCOUNT</h2>
          <p>회원 정보</p>
        </button>

        <!-- MODULE 03 : ORDERS -->
        <button
          type="button"
          class="module small-module"
          @click="openTab('orders')"
        >
          <div class="module-top">
            <span>MODULE 03</span>
            <span class="arrow">↗</span>
          </div>

          <h2>ORDERS</h2>
          <p>주문 내역</p>
        </button>

        <!-- MODULE 04 : ARCHIVE -->
        <button
          type="button"
          class="module archive-module"
          @click="openTab('outfits')"
        >
          <div class="archive-content">
            <span class="archive-number">
              MODULE 04
            </span>

            <h2>ARCHIVE.</h2>

            <p>
              저장한 코디 / COLLECTED LOOKS
            </p>
          </div>

          <div class="archive-visual">
            <img
              v-if="archiveImage"
              :src="archiveImage"
              alt="저장한 코디"
              @error="archiveImage = ''"
            />

            <svg
              v-else
              viewBox="0 0 140 100"
              aria-hidden="true"
            >
              <g
                fill="none"
                stroke="#62666D"
                stroke-width="0.7"
              >
                <rect x="25" y="15" width="90" height="70"/>
                <path d="M25 15 L115 85 M115 15 L25 85"/>
                <circle cx="70" cy="50" r="25"/>
              </g>
              <text
                x="70"
                y="96"
                text-anchor="middle"
                fill="#888C93"
                font-size="7"
              >
                ARCHIVE / EMPTY
              </text>
            </svg>
          </div>
        </button>

        <p v-if="summaryError" class="error-message">
          {{ summaryError }}
        </p>

      </div>

      <!-- DETAIL PAGE -->
      <section v-else class="detail-section">

        <div class="detail-navigation">
        <button
            type="button"
            class="back-button"
            @click="openTab('home')"
        >
            ← BACK TO USER INDEX
        </button>

        <button
            type="button"
            class="back-button"
            @click="router.push('/')"
        >
            HOME ↗
        </button>
        </div>

        <!-- ACCOUNT -->
        <template v-if="activeTab === 'account'">
          <div class="detail-heading">
            <span>MODULE 02 / IDENTITY</span>
            <h2>ACCOUNT.</h2>
            <p>회원 정보</p>
          </div>

          <p v-if="loading" class="status-message">
            LOADING...
          </p>

          <form
            v-else-if="user"
            class="account-form"
            @submit.prevent="saveUser"
          >
            <label class="field">
              <span>01 / EMAIL</span>
              <input
                :value="user.email"
                type="email"
                readonly
              />
            </label>

            <label class="field">
              <span>02 / NICKNAME</span>
              <input
                v-model="nickname"
                type="text"
                minlength="2"
                maxlength="20"
                required
              />
            </label>

            <label class="field">
              <span>03 / PHONE</span>
              <input
                v-model="phone"
                type="tel"
                placeholder="010-0000-0000"
              />
            </label>

            <label class="field">
              <span>04 / ADDRESS</span>
              <input
                v-model="address"
                type="text"
                maxlength="200"
                placeholder="주소를 입력해 주세요."
              />
            </label>

            <p v-if="errorMessage" class="error-message">
              {{ errorMessage }}
            </p>

            <p v-if="successMessage" class="success-message">
              {{ successMessage }}
            </p>

            <button
              type="submit"
              class="primary-button"
              :disabled="saving"
            >
              {{ saving ? 'UPDATING...' : 'UPDATE DATA' }}
              <span>↗</span>
            </button>
          </form>
          

          <div v-else>
            <p class="error-message">{{ errorMessage }}</p>
            <button
              type="button"
              class="primary-button"
              @click="fetchUser"
            >
              RETRY ↗
            </button>
          </div>
          <AccountWithdrawal v-if="user && !loading" />
        </template>

        <!-- STYLE PROFILE -->
        <template v-else-if="activeTab === 'profile'">
          <div class="detail-heading">
            <span>MODULE 01 / CONFIGURATION</span>
            <h2>STYLE PROFILE.</h2>
            <p>나만의 스타일 정보</p>
          </div>

          <StyleProfile />
        </template>

        <!-- ORDERS -->
        <template v-else-if="activeTab === 'orders'">
          <div class="detail-heading">
            <span>MODULE 03 / TRANSACTIONS</span>
            <h2>ORDERS.</h2>
            <p>주문 내역</p>
          </div>

          <OrderHistory />
        </template>

        <!-- SAVED OUTFITS -->
        <template v-else-if="activeTab === 'outfits'">
          <div class="detail-heading">
            <span>MODULE 04 / COLLECTED LOOKS</span>
            <h2>ARCHIVE.</h2>
            <p>저장한 코디</p>
          </div>

          <OutfitArchive />
        </template>

      </section>

      <!-- SYSTEM FOOTER -->
      <div class="system-footer">
        <span>CoDI / INDIVIDUAL PARAMETERS</span>

        <div class="footer-actions">
            <button
                v-if="activeTab !== 'home'"
                type="button"
                @click="openTab('home')"
            >
                [ MY PAGE ]
            </button>

            <button
                type="button"
                @click="router.push('/')"
            >
                [ HOME ]
            </button>

            <button
                type="button"
                @click="disconnect"
            >
                [ DISCONNECT ]
            </button>
            </div>
        </div>

    </div>
  </main>
</template>

<style scoped>
.mypage {
  --silver-base: #F4F5F7;
  --silver-panel: #DFE3E8;
  --silver-line: #A9ADB4;
  --ink: #15171A;
  --archive: #181B20;

  width: 100%;
  min-height: 75vh;
  padding: 64px 24px 100px;
  box-sizing: border-box;
  background: #FFFFFF;
  color: var(--ink);
  font-family: Arial, 'Noto Sans KR', sans-serif;
}

.mypage * {
  box-sizing: border-box;
}

.system-container {
  width: 100%;
  max-width: 960px;
  margin: 0 auto;
  padding: 26px;
  background: var(--silver-base);
  color: var(--ink);
}

/* SYSTEM HEADER */

.system-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding-bottom: 30px;
  border-bottom: 1px solid var(--ink);
}

.system-logo {
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -1px;
}

.system-label {
  font-size: 12px;
  font-weight: 400;
}

.user-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  margin: 28px 0 16px;
}

.user-heading h1 {
  margin: 0;
  color: var(--ink);
  font-size: 32px;
  line-height: 1;
  font-weight: 600;
  letter-spacing: -1px;
}

.username {
  font-size: 13px;
  overflow-wrap: anywhere;
}

/* MODULE GRID */

.module-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
}

.module {
  display: block;
  width: 100%;
  min-width: 0;
  margin: 0;
  padding: 18px;
  border: none;
  border-radius: 0;
  font: inherit;
  text-align: left;
  color: var(--ink);
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.module-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  font-weight: 400;
}

.arrow {
  font-size: 15px;
  color: inherit;
}

/* MODULE 01 */

.profile-module {
  grid-column: 1 / -1;
  background: var(--silver-panel);
}

.profile-module:hover {
  background: #D5DAE1;
}

.profile-layout {
  display: grid;
  grid-template-columns: 44% minmax(0, 1fr);
  align-items: center;
  gap: 14px;
  margin: 22px 0 12px;
}

.diagram {
  width: 100%;
  aspect-ratio: 1 / 1;
}

.diagram svg {
  display: block;
  width: 100%;
  height: 100%;
}

.parameters {
  min-width: 0;
  padding-right: 2px;
}

.parameter-label {
  margin: 0 0 14px;
  color: #555B64;
  font-size: 15px;
  font-weight: 400;
}

.body-values {
  margin: 0 0 12px;
  color: var(--ink);
  font-size: 32px;
  line-height: 1.1;
  font-weight: 400;
  letter-spacing: -0.5px;
}

.measurement-label {
  margin: 0;
  font-size: 12px;
  color: var(--ink);
}

.parameter-divider {
  width: 100%;
  height: 1px;
  margin: 22px 0;
  background: var(--silver-line);
}

.style-label {
  margin: 0 0 10px;
  font-size: 13px;
  color: var(--ink);
}

.palette {
  display: flex;
  width: 100%;
  height: 25px;
}

.palette span {
  flex: 1;
}

.configure-label {
  margin-top: 10px;
  font-size: 13px;
  color: var(--ink);
}

/* MODULE 02 / 03 */

.small-module {
  display: flex;
  flex-direction: column;
  min-height: 170px;
  border: 1px solid var(--silver-line);
  background: var(--silver-base);
}

.small-module:hover {
  background: var(--silver-panel);
}

.small-module .module-top {
  color: #555B64;
}

.small-module h2 {
  margin: 38px 0 0;
  color: var(--ink);
  font-size: 24px;
  line-height: 1;
  font-weight: 400;
  letter-spacing: -0.5px;
}

.small-module p {
  margin: auto 0 0;
  padding-top: 22px;
  color: var(--ink);
  font-size: 13px;
}

/* MODULE 04 */

.archive-module {
  grid-column: 1 / -1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  background: var(--archive);
  color: #FFFFFF;
}

.archive-module:hover {
  background: #282C32;
}

.archive-number {
  font-size: 13px;
  color: #B1B5BD;
}

.archive-content h2 {
  margin: 16px 0 12px;
  color: #FFFFFF;
  font-size: 27px;
  font-weight: 400;
  letter-spacing: -0.5px;
}

.archive-content p {
  margin: 0;
  color: #B1B5BD;
  font-size: 12px;
}

.archive-visual {
  width: 160px;
  aspect-ratio: 4 / 3;
  flex-shrink: 0;
  background: #101216;
  overflow: hidden;
}

.archive-visual img,
.archive-visual svg {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

/* SYSTEM FOOTER */

.system-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 20px;
  font-size: 12px;
}

.system-footer button {
  padding: 0;
  border: none;
  background: transparent;
  color: var(--ink);
  font: inherit;
  cursor: pointer;
}

.system-footer button:hover {
  text-decoration: underline;
}

/* DETAIL PAGES */

.detail-section {
  padding: 24px;
  border: 1px solid var(--silver-line);
  background: var(--silver-base);
}

.back-button {
  padding: 0;
  margin-bottom: 36px;
  border: none;
  background: transparent;
  color: var(--ink);
  font-size: 12px;
  cursor: pointer;
}

.back-button:hover {
  text-decoration: underline;
}

.detail-heading {
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--silver-line);
}

.detail-heading > span {
  color: #555B64;
  font-size: 12px;
}

.detail-heading h2 {
  margin: 12px 0;
  color: var(--ink);
  font-size: 36px;
  font-weight: 400;
  letter-spacing: -1px;
}

.detail-heading p {
  margin: 0;
  color: #555B64;
  font-size: 13px;
}

.account-form {
  display: flex;
  flex-direction: column;
  gap: 26px;
  max-width: 620px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.field > span {
  font-size: 12px;
  color: #555B64;
}

.field input {
  width: 100%;
  height: 52px;
  padding: 0 14px;
  border: 1px solid var(--silver-line);
  border-radius: 0;
  background: transparent;
  color: var(--ink);
  font-size: 14px;
}

.field input:focus {
  outline: 1px solid var(--ink);
}

.field input[readonly] {
  background: var(--silver-panel);
  color: #666B72;
}

.primary-button {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  max-width: 280px;
  min-height: 52px;
  padding: 16px;
  border: none;
  border-radius: 0;
  background: var(--archive);
  color: #FFFFFF;
  font-size: 13px;
  cursor: pointer;
}

.primary-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.pending-state {
  padding: 70px 10px;
  color: #666B72;
  text-align: center;
  font-size: 13px;
}

.status-message {
  font-size: 13px;
  color: #666B72;
}

.error-message {
  color: #B32626;
  font-size: 13px;
}

.success-message {
  color: #28634B;
  font-size: 13px;
}

/* RESPONSIVE */

@media (max-width: 600px) {
  .mypage {
    padding: 24px 12px 60px;
  }

  .system-container {
    padding: 14px;
  }

  .system-header {
    padding-bottom: 22px;
  }

  .system-label {
    font-size: 9px;
  }

  .system-logo {
    font-size: 21px;
  }

  .user-heading h1 {
    font-size: 25px;
  }

  .module {
    padding: 12px;
  }

  .module-top {
    font-size: 10px;
  }

  .profile-layout {
    gap: 8px;
    margin: 16px 0 10px;
  }

  .parameter-label,
  .measurement-label,
  .style-label,
  .configure-label {
    font-size: 10px;
  }

  .body-values {
    font-size: 24px;
  }

  .parameter-divider {
    margin: 14px 0;
  }

  .palette {
    height: 18px;
  }

  .small-module {
    min-height: 140px;
  }

  .small-module h2 {
    font-size: 20px;
    margin-top: 28px;
  }

  .archive-visual {
    width: 100px;
  }

  .archive-content h2 {
    font-size: 23px;
  }

  .archive-content p {
    font-size: 10px;
  }

  .system-footer {
    font-size: 9px;
  }

  .detail-section {
    padding: 16px;
  }

  .detail-heading h2 {
    font-size: 28px;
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

.detail-navigation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 36px;
}

.detail-navigation .back-button {
  margin: 0;
}

.footer-actions {
  display: flex;
  align-items: center;
  gap: 18px;
}

@media (max-width: 600px) {
  .footer-actions {
    gap: 10px;
  }

  .detail-navigation .back-button {
    font-size: 10px;
  }
}
</style>

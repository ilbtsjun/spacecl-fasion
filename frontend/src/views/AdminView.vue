
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AdminDashboard from '@/components/admin/AdminDashboard.vue'
import AdminProducts from '@/components/admin/AdminProducts.vue'
import AdminOrders from '@/components/admin/AdminOrders.vue'
import AdminUsers from '@/components/admin/AdminUsers.vue'
import AdminChatLogs from '@/components/admin/AdminChatLogs.vue'
import AdminFaq from '@/components/admin/AdminFaq.vue'

type Module =
  | 'dashboard'
  | 'products'
  | 'orders'
  | 'users'
  | 'chat'
  | 'faq'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const logoutError = ref('')

const modules: {
  id: Module
  number: string
  label: string
  description: string
}[] = [
  {
    id: 'dashboard',
    number: '01',
    label: 'DASHBOARD',
    description: '운영 통계',
  },
  {
    id: 'products',
    number: '02',
    label: 'PRODUCTS',
    description: '상품 관리',
  },
  {
    id: 'orders',
    number: '03',
    label: 'ORDERS',
    description: '주문 관리',
  },
  {
    id: 'users',
    number: '04',
    label: 'USERS',
    description: '회원 관리',
  },
  {
    id: 'chat',
    number: '05',
    label: 'CHAT LOGS',
    description: '챗봇 로그',
  },
  {
    id: 'faq',
    number: '06',
    label: 'FAQ',
    description: 'FAQ 관리',
  },
]

const activeModule = computed<Module>(
  () => modules.find(module => module.id === route.query.tab)?.id ?? 'dashboard'
)

const currentModule = computed(() =>
  modules.find(module => module.id === activeModule.value)
)

function openModule(module: Module) {
  router.push({
    path: '/admin',
    query: module === 'dashboard' ? {} : { tab: module },
  })

  window.scrollTo({
    top: 0,
    behavior: 'auto',
  })
}

watch(
  () => auth.isAdmin,
  isAdmin => {
    if (!isAdmin) {
      router.replace(auth.isLoggedIn ? '/' : '/login')
    }
  }
)

async function disconnect() {
  logoutError.value = ''

  try {
    await auth.logout()
    await router.replace('/login')
  } catch {
    logoutError.value = '로그아웃에 실패했습니다.'
  }
}
</script>

<template>
  <main v-if="auth.isAdmin" class="admin-page">

    <div class="admin-container">

      <header class="admin-header">

        <div class="brand">
          CoDI<span>*</span>
          <small>/ ADMIN</small>
        </div>

        <div class="system-info">
          <span>SYSTEM 002</span>
          <span>ADMINISTRATOR INTERFACE</span>
        </div>

      </header>

      <div class="admin-layout">

        <aside class="sidebar">

          <div class="operator">

            <span class="operator-label">
              관리자 계정
            </span>

            <strong>
              {{ auth.user?.nickname?.toUpperCase() }}
            </strong>

            <div class="access-status">
              <span class="status-dot"></span>
              관리자 권한
            </div>

          </div>

          <div class="index-label">
            CONTROL INDEX / 06
          </div>

          <nav class="module-nav">

            <button
              v-for="module in modules"
              :key="module.id"
              type="button"
              class="module-button"
              :class="{
                active: activeModule === module.id
              }"
              :aria-current="
                activeModule === module.id
                  ? 'page'
                  : undefined
              "
              @click="openModule(module.id)"
            >
              <span class="module-number">
                {{ module.number }}
              </span>

              <span class="module-text">
                <strong>{{ module.description }}</strong>
              </span>

              <span class="module-arrow">↗</span>
            </button>

          </nav>

          <div class="sidebar-footer">

            <button
              type="button"
              @click="router.push('/')"
            >
              쇼핑몰 이동 ↗
            </button>

            <button
              type="button"
              @click="router.push('/mypage')"
            >
              마이페이지 ↗
            </button>

            <button
              type="button"
              @click="disconnect"
            >
              로그아웃
            </button>

            <p v-if="logoutError" role="alert">
              {{ logoutError }}
            </p>

          </div>

        </aside>

        <div class="admin-content">

          <AdminDashboard
            v-if="activeModule === 'dashboard'"
            />

            <AdminProducts
            v-else-if="activeModule === 'products'"
            />

            <AdminOrders
            v-else-if="activeModule === 'orders'"
            />

            <AdminUsers
            v-else-if="activeModule === 'users'"
            />

            <AdminChatLogs
            v-else-if="activeModule === 'chat'"
            />

            <AdminFaq
            v-else-if="activeModule === 'faq'"
            />

            <section v-else class="pending-module">

            <span>
              MODULE {{ currentModule?.number }}
              / CONTROL SYSTEM
            </span>

            <h1>{{ currentModule?.label }}.</h1>

            <div class="pending-graphic">
              <svg viewBox="0 0 150 150">
                <g
                  fill="none"
                  stroke="#A9ADB4"
                  stroke-width=".7"
                >
                  <circle cx="75" cy="75" r="20"/>
                  <circle cx="75" cy="75" r="40"/>
                  <circle cx="75" cy="75" r="60"/>
                  <path d="M15 75 H135 M75 15 V135"/>
                </g>

                <path
                  d="M75 15 L135 75 L75 135 L15 75 Z"
                  fill="none"
                  stroke="#15171A"
                />

                <rect
                  x="35"
                  y="35"
                  width="80"
                  height="80"
                  fill="none"
                  stroke="#15171A"
                />

                <circle
                  cx="75"
                  cy="75"
                  r="5"
                  fill="#15171A"
                />
              </svg>
            </div>

            <p>MODULE UNDER DEVELOPMENT</p>

            <small>
              {{ currentModule?.description }} 준비 중
            </small>

          </section>

        </div>

      </div>

      <footer class="admin-footer">
        <span>CoDI / CENTRAL CONTROL SYSTEM</span>
        <span>AUTHORIZED PERSONNEL ONLY</span>
      </footer>

    </div>

  </main>
</template>

<style scoped>
.admin-page {
  min-height: 100vh;
  padding: 36px 24px;
  background: #F4F5F7;
  color: #15171A;
}

.admin-container {
  max-width: 1440px;
  margin: 0 auto;
}

.admin-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding-bottom: 24px;
  border-bottom: 1px solid #15171A;
}

.brand {
  font-size: 38px;
  font-weight: 700;
  letter-spacing: -3px;
}

.brand span {
  font-weight: 400;
}

.brand small {
  margin-left: 8px;
  font-size: 13px;
  font-weight: 400;
  letter-spacing: 0;
}

.system-info {
  display: flex;
  flex-direction: column;
  gap: 5px;
  text-align: right;
  font-size: 10px;
  letter-spacing: 1px;
}

.admin-layout {
  display: grid;
  grid-template-columns: 245px minmax(0, 1fr);
  align-items: start;
  gap: 30px;
  margin-top: 28px;
}

.sidebar {
  position: sticky;
  top: 20px;
  padding: 22px 14px;
  background: #181B20;
  color: #F4F5F7;
}

.operator {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 10px 10px 24px;
  border-bottom: 1px solid #555B64;
}

.operator-label {
  font-size: 9px;
  letter-spacing: 1px;
  color: #A9ADB4;
}

.operator strong {
  font-size: 23px;
  font-weight: 400;
  overflow-wrap: anywhere;
}

.access-status {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 9px;
  color: #DFE3E8;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9DB7A8;
}

.index-label {
  padding: 24px 10px 14px;
  font-size: 9px;
  color: #A9ADB4;
  letter-spacing: 1px;
}

.module-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.module-button {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  min-height: 66px;
  padding: 14px 10px;
  border: 1px solid transparent;
  border-radius: 0;
  background: transparent;
  color: #F4F5F7;
  text-align: left;
  cursor: pointer;
}

.module-button:hover {
  border-color: #A9ADB4;
}

.module-button.active {
  background: #DFE3E8;
  color: #15171A;
}

.module-number {
  font-size: 10px;
  opacity: .65;
}

.module-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 6px;
}

.module-text strong {
  font-size: 12px;
  font-weight: 500;
}

.module-text small {
  font-size: 10px;
  opacity: .7;
}

.module-arrow {
  font-size: 13px;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-top: 24px;
  padding: 24px 10px 8px;
  border-top: 1px solid #555B64;
}

.sidebar-footer button {
  padding: 0;
  border: 0;
  background: transparent;
  color: #DFE3E8;
  text-align: left;
  font-size: 10px;
  cursor: pointer;
}

.sidebar-footer button:hover {
  color: #FFFFFF;
  text-decoration: underline;
}

.sidebar-footer p {
  color: #FFB4B4;
  font-size: 11px;
}

.admin-content {
  min-width: 0;
}

.pending-module {
  padding: 30px;
  border: 1px solid #A9ADB4;
  background: #DFE3E8;
}

.pending-module > span {
  font-size: 10px;
  letter-spacing: 1px;
}

.pending-module h1 {
  font-size: 40px;
  font-weight: 400;
  letter-spacing: -1px;
}

.pending-graphic {
  width: 180px;
  margin: 60px auto 30px;
}

.pending-graphic svg {
  width: 100%;
}

.pending-module p,
.pending-module small {
  display: block;
  text-align: center;
  font-size: 12px;
}

.pending-module small {
  margin-bottom: 50px;
  color: #626871;
}

.admin-footer {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 40px;
  padding-top: 20px;
  border-top: 1px solid #A9ADB4;
  font-size: 9px;
  letter-spacing: .8px;
}

@media (max-width: 900px) {
  .admin-layout {
    grid-template-columns: 190px minmax(0, 1fr);
    gap: 16px;
  }
}

@media (max-width: 700px) {
  .admin-page {
    padding: 20px 14px;
  }

  .admin-layout {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: static;
  }

  .module-nav {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .sidebar-footer {
    flex-direction: row;
    flex-wrap: wrap;
  }

  .brand {
    font-size: 28px;
  }

  .system-info {
    font-size: 8px;
  }

  .admin-footer {
    flex-wrap: wrap;
  }
}
/* ADMIN — Liquid Silver 2.0 */

.admin-page {
  background: #FFFFFF;
  padding: 48px 24px 64px;
  box-sizing: border-box;
  font-size: 13px;
}

.admin-container {
  width: 100%;
  max-width: 1160px;
  margin: 0 auto;
  padding: 26px;
  box-sizing: border-box;
  background: #F4F5F7;
  border-radius: 24px;
}

.admin-header {
  padding-bottom: 24px;
  border-bottom: 1px solid #A9ADB4;
}

.brand {
  font-size: 28px;
  letter-spacing: -1.5px;
}

.system-info,
.index-label,
.module-number,
.admin-footer {
  display: none;
}

.admin-layout {
  grid-template-columns: 200px minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}

.sidebar {
  padding: 16px 12px;
  border-radius: 16px;
  background: #181B20;
}

.operator {
  gap: 10px;
  padding: 12px 10px 20px;
}

.operator-label {
  font-size: 11px;
  letter-spacing: 0;
}

.operator strong {
  font-size: 20px;
  font-weight: 600;
}

.access-status {
  font-size: 11px;
}

.module-nav {
  margin-top: 16px;
  gap: 6px;
}

.module-button {
  min-height: 48px;
  padding: 12px;
  border-radius: 8px;
  transition: background-color .2s ease;
}

.module-text strong {
  font-size: 13px;
  font-weight: 500;
}

.module-button:not(.active):hover {
  background: #30343A;
}

.sidebar-footer {
  gap: 16px;
  margin-top: 20px;
  padding: 20px 10px 8px;
}

.sidebar-footer button {
  font-size: 12px;
}

.admin-content {
  min-width: 0;
}

@media (max-width: 900px) {
  .admin-layout {
    grid-template-columns: 170px minmax(0, 1fr);
    gap: 16px;
  }
}

@media (max-width: 700px) {
  .admin-page {
    padding: 20px 12px;
  }

  .admin-container {
    padding: 16px;
    border-radius: 16px;
  }

  .admin-layout {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: static;
  }
}
/* ADMIN — Common Module Design */

.admin-content {
  font-size: 13px;
  min-width: 0;
}

/* 페이지 제목 */
.admin-content :deep(.section-header) {
  margin-bottom: 24px;
  gap: 12px;
  flex-wrap: wrap;
}

.admin-content :deep(h1) {
  font-size: 32px;
  font-weight: 600;
  letter-spacing: -1.5px;
}

.admin-content :deep(h2) {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -.5px;
}

.admin-content :deep(.section-header p) {
  font-size: 13px;
  color: #626871;
}

/* 불필요한 시스템 문구 */
.admin-content :deep(.section-header .eyebrow),
.admin-content :deep(.panel-header .eyebrow),
.admin-content :deep(.panel-heading > span),
.admin-content :deep(.ai-panel .eyebrow),
.admin-content :deep(.detail-header .eyebrow),
.admin-content :deep(.editor-header .eyebrow),
.admin-content :deep(.editor-title .eyebrow) {
  display: none;
}

/* 통계 카드 */
.admin-content :deep(.metric-grid) {
  gap: 10px;
}

.admin-content :deep(.metric-card) {
  padding: 20px 16px;
  border-radius: 12px;
  background: #DFE3E8;
  border: 1px solid #C5CAD1;
  min-width: 0;
  box-sizing: border-box;
}

.admin-content :deep(.metric-card strong) {
  font-size: 26px;
  font-weight: 600;
  letter-spacing: -1px;
  overflow-wrap: anywhere;
}

.admin-content :deep(.metric-card.active) {
  background: #181B20;
  color: #F4F5F7;
}

/* 상세 정보 패널 */
.admin-content :deep(.panel),
.admin-content :deep(.chart-panel),
.admin-content :deep(.stock-panel),
.admin-content :deep(.ai-panel),
.admin-content :deep(.conversation-panel),
.admin-content :deep(.total-panel),
.admin-content :deep(.visibility-panel),
.admin-content :deep(.access-panel),
.admin-content :deep(.delete-panel),
.admin-content :deep(.empty-state),
.admin-content :deep(.state-panel) {
  border-radius: 14px;
  padding: 20px;
  box-sizing: border-box;
}

/* 목록 디자인 */
.admin-content :deep(.product-row),
.admin-content :deep(.order-row),
.admin-content :deep(.user-row),
.admin-content :deep(.session-row),
.admin-content :deep(.faq-row) {
  padding: 16px;
  margin-bottom: 10px;
  border: 1px solid #D2D6DC;
  border-radius: 12px;
  background: #FFFFFF;
  box-sizing: border-box;
  transition: border-color .2s ease;
}

.admin-content :deep(.product-row:hover),
.admin-content :deep(.order-row:hover),
.admin-content :deep(.user-row:hover),
.admin-content :deep(.session-row:hover),
.admin-content :deep(.faq-row:hover) {
  border-color: #858B94;
}

/* 검색 및 필터 */
.admin-content :deep(.filter-panel),
.admin-content :deep(.search-panel) {
  gap: 8px;
}

.admin-content :deep(button),
.admin-content :deep(input),
.admin-content :deep(select),
.admin-content :deep(textarea) {
  border-radius: 8px;
  font-family: inherit;
  font-size: 12px;
}

.admin-content :deep(input),
.admin-content :deep(select),
.admin-content :deep(textarea) {
  min-width: 0;
  box-sizing: border-box;
}

/* 목록 상단 */
.admin-content :deep(.index-header) {
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 12px;
  letter-spacing: 0;
  font-size: 12px;
}

/* 이미지 및 상태 표시 */
.admin-content :deep(.thumbnail),
.admin-content :deep(.user-avatar),
.admin-content :deep(.session-symbol),
.admin-content :deep(.image-card),
.admin-content :deep(.message-card) {
  border-radius: 10px;
}

.admin-content :deep(.status-label),
.admin-content :deep(.role-label),
.admin-content :deep(.keyword-tag) {
  border-radius: 5px;
  font-size: 11px;
}

/* 상세 페이지 */
.admin-content :deep(.data-grid > div),
.admin-content :deep(.detail-metrics > div),
.admin-content :deep(.track-item),
.admin-content :deep(.category-button),
.admin-content :deep(.status-options button) {
  border-radius: 10px;
}

.admin-content :deep(.table-wrapper) {
  overflow-x: auto;
}

@media (max-width: 600px) {
  .admin-content :deep(h1) {
    font-size: 26px;
  }

  .admin-content :deep(.metric-card) {
    padding: 14px;
  }

  .admin-content :deep(.metric-card strong) {
    font-size: 22px;
  }
}
</style>

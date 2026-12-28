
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
              AUTHORIZED OPERATOR
            </span>

            <strong>
              {{ auth.user?.nickname?.toUpperCase() }}
            </strong>

            <div class="access-status">
              <span class="status-dot"></span>
              ADMIN ACCESS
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
                <strong>{{ module.label }}</strong>
                <small>{{ module.description }}</small>
              </span>

              <span class="module-arrow">↗</span>
            </button>

          </nav>

          <div class="sidebar-footer">

            <button
              type="button"
              @click="router.push('/')"
            >
              STORE FRONT ↗
            </button>

            <button
              type="button"
              @click="router.push('/mypage')"
            >
              MY PAGE ↗
            </button>

            <button
              type="button"
              @click="disconnect"
            >
              [ DISCONNECT ]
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
</style>

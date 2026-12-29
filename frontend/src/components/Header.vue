
<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { RouterLink, useRouter, useRoute } from 'vue-router'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

defineOptions({ name: 'SiteHeader' })

const router = useRouter()
const auth = useAuthStore()

async function handleLogout() {
  try {
    await auth.logout()
    await router.push('/')
  } catch {
    window.alert('로그아웃에 실패했습니다. 다시 시도해 주세요.')
  }
}
const route = useRoute()
const search = ref('')
watch(
  () => route.path,
  (path) => {
    if (path === '/') {
      search.value = ''
    }
  }
)

interface Category {
  id: number | null
  name: string
}

// 상품 카테고리
const categories = ref<Category[]>([
  { id: null, name: '전체' },
])

// 카테고리 API 요청
const fetchCategories = async () => {
  try {
    const { data } = await http.get<Category[]>('/categories')

    categories.value = [
      { id: null, name: '전체' },
      ...data,
    ]
  } catch (error) {
    console.error('카테고리 조회 실패:', error)
  }
}

onMounted(fetchCategories)

// 상품 검색
function handleSearch() {
  const keyword = search.value.trim()

  if (!keyword) return

  router.push({
    path: '/products',
    query: { keyword },
  })
}
</script>

<template>
  <header class="site-header">

    <!-- 상단 헤더 -->
    <div class="header-top container">

      <!-- 로고 -->
      <RouterLink to="/" class="logo">
      <img src="/favicon.svg" class="header-logo" alt="CoDI" />
      </RouterLink>

      <!-- 검색창 -->
      <form
        class="search-box"
        @submit.prevent="handleSearch"
      >
        <input
          v-model="search"
          type="search"
          placeholder="상품 검색"
          aria-label="상품 검색"
        />

        <button type="submit" aria-label="검색">
          <span class="search-icon"></span>
        </button>
      </form>

      <!-- 우측 사용자 메뉴 -->
      <div class="user-menu">
        <template v-if="auth.isLoggedIn">
          <span class="user-nickname">
            {{ auth.user?.nickname }}님
          </span>

          <button
            type="button"
            class="logout-button"
            @click="handleLogout"
          >
            로그아웃
          </button>
        </template>

        <RouterLink v-else to="/login">
          로그인
        </RouterLink>

        <RouterLink
          v-if="auth.isAdmin"
          to="/admin"
        >
          ADMIN
        </RouterLink>

        <RouterLink
          v-else
          to="/mypage"
        >
          MY PAGE
        </RouterLink>

        <RouterLink to="/cart">
          장바구니
        </RouterLink>
      </div>

    </div>

    <!-- 하단 메뉴 -->
    <nav class="navigation" aria-label="주요 메뉴">

      <div class="nav-inner container">

        <!-- 상품 카테고리 -->
        <RouterLink
          v-for="category in categories"
          :key="category.id ?? 'all'"
          :to="{
            path: '/products',
            query: category.id === null
              ? {}
              : { categoryId: category.id },
          }"
          class="nav-link"
          active-class="category-route-active"
          exact-active-class="category-route-exact-active"
          :class="{
            'is-selected':
              route.path === '/products' &&
              (category.id === null
                ? route.query.categoryId == null
                : String(route.query.categoryId) === String(category.id))
          }"
        >
          {{ category.name }}
        </RouterLink>

        <div class="nav-divider"></div>

        <!-- CoDI 주요 기능 -->
        <RouterLink
          to="/ai-styling"
          class="nav-link feature-link"
        >
          AI 코디 추천
        </RouterLink>

        <RouterLink
          to="/budget-styling"
          class="nav-link feature-link"
        >
          예산 코디
        </RouterLink>

      </div>
    </nav>

  </header>
</template>

<style scoped>
/* 전체 헤더 */
.site-header {
  background: #fff;
  border-bottom: 1px solid var(--color-border);
}

/* 상단 레이아웃 */
.header-top {
  display: grid;
  grid-template-columns: 1fr minmax(0, 420px) 1fr;
  align-items: center;
  gap: 32px;
  min-height: 100px;
}

/* 로고 */
.logo {
  font-size: 40px;
  font-weight: 900;
  letter-spacing: -3px;
  width: fit-content;
}

/* 검색창 */
.search-box {
  display: flex;
  align-items: center;
  height: 46px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: var(--color-light);
  overflow: hidden;
}

.search-box input {
  flex: 1;
  min-width: 0;
  height: 100%;
  padding: 0 16px;
  background: transparent;
  border: none;
  outline: none;
}

.search-box:focus-within {
  border-color: var(--color-primary);
}

.search-box button {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 48px;
  height: 100%;
  border: none;
  background: transparent;
}

/* 돋보기 아이콘 */
.search-icon {
  position: relative;
  display: block;
  width: 15px;
  height: 15px;
  border: 1.7px solid #111;
  border-radius: 50%;
}

.search-icon::after {
  content: '';
  position: absolute;
  width: 7px;
  height: 1.7px;
  background: #111;
  right: -5px;
  bottom: -3px;
  transform: rotate(45deg);
}

/* 사용자 메뉴 */
.user-menu {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 20px;
  white-space: nowrap;
  font-size: 13px;
}

.user-menu a:hover {
  text-decoration: underline;
}

/* 하단 내비게이션 */
.navigation {
  border-top: 1px solid var(--color-border);
}

.nav-inner {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 40px;
  min-height: 64px;
}

.nav-link {
  display: flex;
  align-items: center;
  min-height: 64px;
  font-size: 15px;
  font-weight: 500;
  white-space: nowrap;
}

.nav-link:hover,
.nav-link.router-link-exact-active,
.nav-link.is-selected {
  box-shadow: inset 0 -2px #111;
}

.nav-divider {
  width: 1px;
  height: 18px;
  background: var(--color-border);
}

/* CoDI 주요 서비스 */
.feature-link {
  font-weight: 700;
}

.user-nickname {
  font-size: 13px;
  font-weight: 600;
  color: #111;
}

.logout-button {
  padding: 0;
  border: none;
  background: transparent;
  color: #111;
  font-size: 13px;
  cursor: pointer;
}

.logout-button:hover {
  text-decoration: underline;
}
@media (max-width: 1100px) {
  .header-top {
    grid-template-columns: auto minmax(0, 1fr);
    gap: 16px;
    padding-top: 20px;
    padding-bottom: 20px;
  }

  .logo {
    grid-column: 1;
    grid-row: 1;
  }

  .user-menu {
    grid-column: 2;
    grid-row: 1;
    flex-wrap: wrap;
    gap: 12px;
  }

  .search-box {
    grid-column: 1 / -1;
    grid-row: 2;
    width: 100%;
  }

  .nav-inner {
    justify-content: flex-start;
    gap: 24px;
    overflow-x: auto;
    min-width: 0;
    max-width: 100%;
    scrollbar-width: none;
  }

  .nav-inner::-webkit-scrollbar {
    display: none;
  }

  .nav-link,
  .nav-divider {
    flex-shrink: 0;
  }
}

@media (max-width: 600px) {
  .header-top {
    padding: 16px;
    gap: 14px;
  }

  .logo {
    font-size: 30px;
    letter-spacing: -2px;
  }

  .user-menu {
    gap: 10px;
    font-size: 11px;
  }

  .user-nickname {
    display: none;
  }

  .logout-button {
    font-size: 11px;
  }

  .search-box {
    height: 42px;
  }

  .search-box input {
    font-size: 16px;
    padding: 0 12px;
  }

  .nav-inner {
    gap: 22px;
    padding: 0 16px;
    min-height: 48px;
  }

  .nav-link {
    min-height: 48px;
    font-size: 13px;
  }
}
.header-logo {
  display: block;
  width: 58px;
  height: 58px;
  object-fit: contain;
}

@media (max-width: 600px) {
  .header-logo {
    width: 42px;
    height: 42px;
  }
}
.search-box {
  border-radius: 12px;
  background: #F4F5F7;
}
/* MINIMAL INDEX SEARCH */

.search-box {
  background: transparent;
  border: none;
  border-bottom: 1px solid #181B20;
  border-radius: 0;
  overflow: visible;
}

.search-box::before {
  content: 'SEARCH /';
  flex-shrink: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 1px;
  color: #181B20;
}

.search-box input {
  background: transparent;
}

.search-box input::placeholder {
  color: #858990;
}

.search-box:focus-within {
  border-bottom-color: #181B20;
  box-shadow: 0 1px 0 #181B20;
}

.search-box button {
  background: transparent;
  color: #181B20;
  transition: color .2s;
}

.search-box button:hover {
  color: #858990;
}

.search-box .search-icon {
  width: 18px;
  height: 18px;
  border: none;
  border-radius: 0;
}

.search-box .search-icon::before {
  content: '↗';
  position: absolute;
  inset: 0;
  font-size: 24px;
  line-height: 18px;
  font-weight: 400;
}

.search-box .search-icon::after {
  display: none;
}
</style>

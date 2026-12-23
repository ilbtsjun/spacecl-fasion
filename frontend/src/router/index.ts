import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import ProductListView from '../views/ProductListView.vue'
import BudgetStylingView from '../views/BudgetStylingView.vue'
import LoginView from '../views/LoginView.vue'
import SignupView from '../views/SignupView.vue'
import { useAuthStore } from '@/stores/auth'
import MyPageView from '../views/MyPageView.vue'
import AdminView from '../views/AdminView.vue'
import AiStylingView from '../views/AiStylingView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),

  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    {
      path: '/products',
      name: 'products',
      component: ProductListView,
    },
    {
      path: '/budget-styling',
      name: 'budget-styling',
      component: BudgetStylingView,
    },
    {
      path: '/login',
      name: 'login',
      component: LoginView,
    },
    {
      path: '/signup',
      name: 'signup',
      component: SignupView,
    },
    {
      path: '/mypage',
      name: 'mypage',
      component: MyPageView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/admin',
      name: 'admin',
      component: AdminView,
      meta: {
        requiresAuth: true,
        requiresAdmin: true,
      },
    },
    {
      path: '/ai-styling',
      name: 'ai-styling',
      component: AiStylingView,
      meta: {
        requiresAuth: true,
      },
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (!auth.initialized) {
    await auth.refresh()
  }

  if (
    to.meta.requiresAuth &&
    !auth.isLoggedIn
  ) {
    return { path: '/login' }
  }

  if (
    to.meta.requiresAdmin &&
    !auth.isAdmin
  ) {
    return { path: '/' }
  }

  if (
    auth.isLoggedIn &&
    (to.path === '/login' || to.path === '/signup')
  ) {
    return { path: '/' }
  }

  return true
})

export default router

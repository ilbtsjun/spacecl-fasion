import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import ProductListView from '../views/ProductListView.vue'
import BudgetStylingView from '../views/BudgetStylingView.vue'
import LoginView from '../views/LoginView.vue'
import PasswordResetView from '../views/PasswordResetView.vue'
import SignupView from '../views/SignupView.vue'
import { useAuthStore } from '@/stores/auth'
import MyPageView from '../views/MyPageView.vue'
import AdminView from '../views/AdminView.vue'
import AiStylingView from '../views/AiStylingView.vue'
import ProductDetailView from '../views/ProductDetailView.vue'
import CartView from '../views/CartView.vue'
import CheckoutView from '../views/CheckoutView.vue'
import PaymentView from '../views/PaymentView.vue'
import LegalView from '../views/LegalView.vue'
import FaqView from '../views/FaqView.vue'
import NotFoundView from '../views/NotFoundView.vue'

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
      path: '/products/:id',
      name: 'product-detail',
      component: ProductDetailView,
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
      path: '/password-reset',
      name: 'password-reset',
      component: PasswordResetView,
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
    {
      path: '/cart',
      name: 'cart',
      component: CartView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/checkout',
      name: 'checkout',
      component: CheckoutView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/payment',
      name: 'payment',
      component: PaymentView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/order-complete/:id',
      name: 'order-complete',
      component: CheckoutView,
      meta: { requiresAuth: true },
    },
    {
      path: '/terms',
      name: 'terms',
      component: LegalView,
      props: { type: 'terms' },
    },
    {
      path: '/privacy',
      name: 'privacy',
      component: LegalView,
      props: { type: 'privacy' },
    },
    {
      path: '/faq',
      name: 'faq',
      component: FaqView,
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: NotFoundView,
    },
  ],
})

const authPaths = ['/login', '/signup', '/password-reset']

router.beforeEach(async (to, from) => {
  const auth = useAuthStore()

  if (!auth.initialized) {
    await auth.refresh()
  }

  if (
    to.meta.requiresAuth &&
    !auth.isLoggedIn
  ) {
    return {
      path: '/login',
      query: { redirect: to.fullPath },
    }
  }

  if (
    to.meta.requiresAdmin &&
    !auth.isAdmin
  ) {
    return { path: '/' }
  }

  if (authPaths.includes(to.path)) {
    if (auth.isLoggedIn) {
      return { path: '/' }
    }

    const redirect = authPaths.includes(from.path)
      ? from.query.redirect
      : from.fullPath

    if (!to.query.redirect && redirect && redirect !== '/') {
      return {
        path: to.path,
        query: { ...to.query, redirect },
      }
    }
  }

  return true
})

export default router


<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useAuthStore } from '@/stores/auth'
import ProductCard from '@/components/ProductCard.vue'
import { http } from '@/api/http'
import ProductSkeleton from '@/components/ProductSkeleton.vue'

interface Product {
  id: number
  name: string
  brand: string
  finalPrice: number
  thumbnailUrl: string | null
}

const popularProducts = ref<Product[]>([])
const isLoading = ref(true)
const errorMessage = ref('')

const fetchPopularProducts = async () => {
  try {
    const { data } = await http.get<Product[]>('/products/popular', {
      params: { limit: 5 },
    })

    popularProducts.value = data
  } catch (error) {
    console.error('인기 상품 조회 실패:', error)
    errorMessage.value = '상품을 불러오지 못했습니다.'
  } finally {
    isLoading.value = false
  }
}

const auth = useAuthStore()

const recommendedProducts = ref<Product[]>([])
const recommendationLoading = ref(false)
const recommendationError = ref('')

watch(
  () => [auth.user?.id, auth.user?.hasProfile] as const,
  async ([userId, hasProfile], _, onCleanup) => {
    const controller = new AbortController()

    onCleanup(() => controller.abort())

    recommendedProducts.value = []
    recommendationError.value = ''
    recommendationLoading.value = false

    if (!userId || !hasProfile) return

    recommendationLoading.value = true

    try {
      const { data } = await http.get<Product[]>(
        '/products/for-you',
        {
          params: { limit: 5 },
          signal: controller.signal,
        }
      )

      if (!controller.signal.aborted) {
        recommendedProducts.value = data
      }
    } catch {
      if (!controller.signal.aborted) {
        recommendationError.value =
          '추천 상품을 불러오지 못했습니다.'
      }
    } finally {
      if (!controller.signal.aborted) {
        recommendationLoading.value = false
      }
    }
  },
  { immediate: true }
)

onMounted(fetchPopularProducts)
</script>

<template>
  <div class="home">

    <!-- 메인 비주얼 -->
    <section class="hero">

        <div class="hero-content">
            <p class="collection">WINTER 2026</p>

            <h1>
                STAY<br />
                UNDEFINED.
            </h1>

            <p class="description">
                Style has no fixed form.
            </p>
        </div>

        <div class="hero-bottom">

            <span>CoDI.</span>
        </div>

    </section>

    <!-- 인기 상품 -->
    <section class="product-section">

    <div class="section-heading">
        <h2>POPULAR.</h2>
        <p>지금 인기 있는 상품</p>
    </div>

    <div
      v-if="isLoading"
      class="product-grid"
      role="status"
      aria-label="인기 상품을 불러오는 중입니다."
    >
      <ProductSkeleton
        v-for="n in 5"
        :key="n"
      />
    </div>

    <p v-else-if="errorMessage">{{ errorMessage }}</p>

    <p v-else-if="popularProducts.length === 0">
      등록된 인기 상품이 없습니다.
    </p>

    <div v-else class="product-grid">
      <RouterLink
        v-for="product in popularProducts"
        :key="product.id"
        :to="{
          name: 'product-detail',
          params: { id: product.id }
        }"
        class="product-link"
      >
        <ProductCard
          :name="product.name"
          :brand="product.brand"
          :price="product.finalPrice"
          :image-url="product.thumbnailUrl ?? undefined"
        />
      </RouterLink>
    </div>

    </section>

  <section
  v-if="auth.user"
  class="product-section recommendation-section"
>
  <div class="section-heading">
    <span class="recommendation-label">
      CoDI* / PERSONAL SELECTION
    </span>

    <h2>CURATED FOR YOU.</h2>
    <p>당신의 취향을 기반으로 선별한 아이템.</p>
  </div>

  <div
    v-if="!auth.user.hasProfile"
    class="recommendation-empty"
  >
    <p>스타일 프로필을 등록하고 맞춤 상품을 만나보세요.</p>

    <RouterLink to="/mypage" class="profile-link">
      SET YOUR STYLE ↗
    </RouterLink>
  </div>

  <div
    v-else-if="recommendationLoading"
    class="product-grid"
    role="status"
    aria-label="추천 상품을 불러오는 중입니다."
  >
    <ProductSkeleton
      v-for="n in 5"
      :key="n"
    />
  </div>

  <p v-else-if="recommendationError">
    {{ recommendationError }}
  </p>

  <p v-else-if="recommendedProducts.length === 0">
    현재 취향에 맞는 추천 상품이 없습니다.
  </p>

  <div v-else class="product-grid">
    <RouterLink
      v-for="product in recommendedProducts"
      :key="product.id"
      :to="{
        name: 'product-detail',
        params: { id: product.id }
      }"
      class="product-link"
    >
      <ProductCard
        :name="product.name"
        :brand="product.brand"
        :price="product.finalPrice"
        :image-url="product.thumbnailUrl ?? undefined"
      />
    </RouterLink>
  </div>
</section>
</div>
</template>

<style scoped>
.hero {
  position: relative;
  min-height: 85vh;
  display: flex;
  align-items: center;
  padding: 80px 7%;
  overflow: hidden;

  background-color: #151515;
  background-image: url('/images/hero.png');
  background-size: cover;
  background-position: right top;
  background-repeat: no-repeat;

  color: #ffffff;
}

.hero-content {
  position: relative;
  z-index: 1;
  animation: fade-up 1.2s ease both;
}

.collection {
  margin-bottom: 30px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 3px;
  color: #b5b5b5;
}

.hero h1 {
  margin: 0;
  font-size: clamp(56px, 7.5vw, 120px);
  font-weight: 800;
  line-height: 0.95;
  letter-spacing: -0.06em;
}

.description {
  margin-top: 36px;
  font-size: 16px;
  color: #cccccc;
  letter-spacing: 1px;
}

.hero-bottom {
  position: absolute;
  bottom: 30px;
  left: 7%;
  right: 7%;
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  letter-spacing: 2px;
  color: #aaaaaa;
}

@keyframes fade-up {
  from {
    opacity: 0;
    transform: translateY(40px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .hero-content {
    animation: none;
  }
}
/* 인기 상품 영역 */
.product-section {
  max-width: 1440px;
  margin: 0 auto;
  padding: 100px 40px 120px;
}

.section-heading {
  margin-bottom: 40px;
}

.section-heading h2 {
  font-size: 48px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -2px;
}

.section-heading p {
  margin-top: 12px;
  font-size: 14px;
  color: #767676;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 20px;
}
.product-link {
  display: block;
  min-width: 0;
  color: inherit;
  text-decoration: none;
  cursor: pointer;
}
.recommendation-section {
  border-top: 1px solid #a9adb4;
  background: #f4f5f7;
}

.recommendation-label {
  display: block;
  margin-bottom: 20px;
  font-size: 11px;
  letter-spacing: 2px;
  color: #626871;
}

.recommendation-empty {
  padding: 48px 32px;
  background: #dfe3e8;
  border: 1px solid #a9adb4;
}

.recommendation-empty p {
  font-size: 14px;
  color: #626871;
}

.profile-link {
  display: inline-block;
  margin-top: 24px;
  padding: 14px 24px;
  background: #181b20;
  color: #f4f5f7;
  font-size: 12px;
  letter-spacing: 1px;
  text-decoration: none;
}

.profile-link:hover {
  background: #626871;
}

@media (max-width: 768px) {
  .recommendation-section {
    padding: 60px 20px;
  }

  .recommendation-section .product-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .recommendation-section h2 {
    font-size: 36px;
  }
}
@media (max-width: 1024px) {
  .product-section {
    padding: 70px 30px;
  }

  .product-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
  }
}

@media (max-width: 768px) {
  .hero {
    min-height: 65vh;
    padding: 60px 24px;
    background-position: center;
  }

  .hero h1 {
    font-size: clamp(42px, 10vw, 72px);
  }

  .collection {
    margin-bottom: 20px;
    font-size: 10px;
  }

  .description {
    margin-top: 24px;
    font-size: 13px;
  }

  .hero-bottom {
    left: 24px;
    right: 24px;
    bottom: 20px;
    font-size: 9px;
  }

  .product-section {
    padding: 60px 20px;
  }

  .section-heading {
    margin-bottom: 28px;
  }

  .section-heading h2 {
    font-size: 36px;
  }

  .product-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .recommendation-empty {
    padding: 28px 20px;
  }
}
/* 메인 배너 원본 이미지 비율 유지 */
@media (min-width: 769px) {
  .hero {
    width: 100%;
    height: auto;
    min-height: 0;
    aspect-ratio: 1672 / 941;
    box-sizing: border-box;
    padding: 0 7%;
    background-size: contain;
    background-position: center;
    background-repeat: no-repeat;
  }
}
</style>

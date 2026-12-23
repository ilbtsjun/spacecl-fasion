
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import ProductCard from '@/components/ProductCard.vue'
import { http } from '@/api/http'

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
            <span>FASHION MEETS AI</span>
            <span>CoDI.</span>
        </div>

    </section>

    <!-- 인기 상품 -->
    <section class="product-section">

    <div class="section-heading">
        <h2>POPULAR.</h2>
        <p>지금 인기 있는 상품</p>
    </div>

    <p v-if="isLoading">상품을 불러오는 중입니다.</p>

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
  background-position: center right;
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
</style>

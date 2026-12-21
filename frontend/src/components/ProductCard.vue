
<script setup lang="ts">
defineProps<{
  name: string
  brand?: string
  price: number
  imageUrl?: string
}>()
</script>

<template>
  <article class="product-card">

    <!-- 상품 이미지 -->
    <div class="product-image">
      <img
        v-if="imageUrl"
        :src="imageUrl"
        :alt="name"
        loading="lazy"
      />

      <div v-else class="image-placeholder">
        상품 이미지 준비 중
      </div>
    </div>

    <!-- 상품 정보 -->
    <div class="product-info">
      <p v-if="brand" class="product-brand">
        {{ brand }}
      </p>

      <h3 class="product-name">
        {{ name }}
      </h3>

      <p class="product-price">
        {{ price.toLocaleString('ko-KR') }}원
      </p>
    </div>

  </article>
</template>

<style scoped>
.product-card {
  width: 100%;
}

.product-image {
  position: relative;
  width: 100%;
  aspect-ratio: 3 / 4;
  background: #f2f2f2;
  overflow: hidden;
}

.product-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  transition: transform 0.5s ease;
}

.product-card:hover img {
  transform: scale(1.04);
}

.image-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  font-size: 12px;
  color: #767676;
}

.product-info {
  padding: 16px 0;
}

.product-brand {
  font-size: 11px;
  letter-spacing: 1px;
  color: #767676;
  margin-bottom: 8px;
}

.product-name {
  font-size: 14px;
  font-weight: 500;
  line-height: 1.5;
  margin-bottom: 8px;
}

.product-price {
  font-size: 14px;
  font-weight: 600;
}

@media (prefers-reduced-motion: reduce) {
  .product-image img {
    transition: none;
  }
}
</style>


<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  name: string
  brand?: string
  price: number
  imageUrl?: string
}>()

const imageFailed = ref(false)

watch(
  () => props.imageUrl,
  () => {
    imageFailed.value = false
  }
)
</script>

<template>
  <article class="product-card">

    <!-- 상품 이미지 -->
    <div class="product-image">
      <img
        v-if="imageUrl && !imageFailed"
        :src="imageUrl"
        :alt="name"
        loading="lazy"
        @error="imageFailed = true"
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
.product-brand {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-name {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
  min-height: 42px;
}

.image-placeholder {
  padding: 12px;
  text-align: center;
  box-sizing: border-box;
}
</style>

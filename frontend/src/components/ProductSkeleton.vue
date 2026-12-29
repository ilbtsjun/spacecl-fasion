<script setup lang="ts">
</script>

<template>
  <div class="product-skeleton" aria-hidden="true">
    <div class="skeleton-image"></div>

    <div class="skeleton-info">
      <div class="skeleton-line brand"></div>
      <div class="skeleton-line name"></div>
      <div class="skeleton-line name-short"></div>
      <div class="skeleton-line price"></div>
    </div>
  </div>
</template>

<style scoped>
.product-skeleton {
  width: 100%;
  min-width: 0;
}

.skeleton-image {
  width: 100%;
  aspect-ratio: 3 / 4;
}

.skeleton-info {
  padding: 16px 0;
}

.skeleton-image,
.skeleton-line {
  background: linear-gradient(
    100deg,
    #dfe3e8 20%,
    #f4f5f7 50%,
    #dfe3e8 80%
  );
  background-size: 200% 100%;
  animation: shimmer 1.6s linear infinite;
}

.skeleton-line {
  height: 10px;
  margin-bottom: 8px;
}

.brand {
  width: 35%;
}

.name {
  width: 90%;
}

.name-short {
  width: 60%;
}

.price {
  width: 40%;
  height: 12px;
  margin-top: 12px;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }

  to {
    background-position: 0 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .skeleton-image,
  .skeleton-line {
    animation: none;
  }
}
</style>
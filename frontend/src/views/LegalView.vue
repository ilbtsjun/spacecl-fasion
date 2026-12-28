<script setup lang="ts">
import { watch } from 'vue'
import termsText from '@/assets/legal/terms.txt?raw'
import privacyText from '@/assets/legal/privacy.txt?raw'

const props = defineProps<{ type: 'terms' | 'privacy' }>()

watch(() => props.type, () => window.scrollTo(0, 0), { immediate: true })
</script>

<template>
  <section class="legal-page">
    <div class="legal-container">
      <h1>{{ type === 'terms' ? '이용약관' : '개인정보 처리방침' }}</h1>
      <div class="legal-text">{{ type === 'terms' ? termsText : privacyText }}</div>
    </div>
  </section>
</template>

<style scoped>
.legal-page {
  padding: 90px 24px 110px;
}

.legal-container {
  max-width: 760px;
  margin: 0 auto;
}

.legal-container h1 {
  padding-bottom: 24px;
  border-bottom: 1px solid #111;
  font-size: 32px;
  font-weight: 800;
  letter-spacing: -1px;
}

.legal-text {
  padding-top: 32px;
  font-size: 15px;
  line-height: 1.9;
  color: #333;
  white-space: pre-wrap;
  word-break: keep-all;
  overflow-wrap: anywhere;
}
</style>

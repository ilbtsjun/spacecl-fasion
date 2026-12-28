
<script setup lang="ts">
import { RouterView } from 'vue-router'
import Header from './components/Header.vue'
import Footer from './components/Footer.vue'
import ChatWidget from './components/ChatWidget.vue'
</script>

<template>
  <div class="app-layout">

    <Header />

    <main class="page-content">
      <RouterView />
    </main>

    <Footer />
    <ChatWidget />

  </div>
</template>


<style scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  min-height: 100vh;

  --unified-width: 960px;
  --unified-padding: 26px;
  --unified-top: 48px;
  --unified-bottom: 64px;
  --unified-font: Arial, 'Noto Sans KR', sans-serif;
}

.page-content {
  flex: 1;
}

/* COMMON TYPOGRAPHY */

.page-content :deep(.cart-page),
.page-content :deep(.mypage),
.page-content :deep(.silver-page),
.page-content :deep(.workspace) {
  font-family: var(--unified-font) !important;
  font-size: 13px;
  line-height: 1.6;
  color: #15171A;
}

.page-content :deep(:is(.cart-page, .mypage, .silver-page, .workspace) *) {
  box-sizing: border-box;
}

.page-content :deep(:is(.cart-page, .mypage, .silver-page, .workspace) :is(button, input, select, textarea)) {
  font-family: var(--unified-font) !important;
}

.page-content :deep(:is(.cart-page, .mypage, .silver-page, .workspace) button) {
  font-size: 12px;
}

/* DESKTOP UNIFIED LAYOUT */

@media (min-width: 1025px) {
  .page-content {
    zoom: 0.9;
  }

  /* Outer page */

  .page-content :deep(.mypage),
  .page-content :deep(.silver-page) {
    box-sizing: border-box;
    width: 100% !important;
    max-width: none !important;
    margin: 0 !important;
    padding: var(--unified-top) 24px var(--unified-bottom) !important;
  }

  /* Inner containers */

  .page-content :deep(.mypage .system-container),
  .page-content :deep(.silver-page .system-container) {
    box-sizing: border-box;
    width: 100% !important;
    max-width: var(--unified-width) !important;
    margin: 0 auto !important;
    padding: var(--unified-padding) !important;
    background: #F4F5F7;
  }

  /* Cart and budget containers */

  .page-content :deep(.cart-page),
  .page-content :deep(.workspace) {
    box-sizing: border-box;
    width: calc(100% - 48px) !important;
    max-width: var(--unified-width) !important;
    margin: var(--unified-top) auto var(--unified-bottom) !important;
    padding: var(--unified-padding) !important;
    background: #F4F5F7;
  }

  /* Main titles */

  .page-content :deep(.cart-page h1),
  .page-content :deep(.mypage h1),
  .page-content :deep(.silver-page h1),
  .page-content :deep(.workspace h1) {
    font-size: 36px !important;
    font-weight: 600 !important;
    letter-spacing: -1.5px !important;
    line-height: 1.15 !important;
    margin: 12px 0 !important;
  }

  /* Section titles */

  .page-content :deep(.cart-page h2),
  .page-content :deep(.mypage h2),
  .page-content :deep(.silver-page h2),
  .page-content :deep(.workspace h2) {
    font-size: 20px !important;
    font-weight: 600 !important;
    letter-spacing: -0.5px;
  }

  /* System headers */

  .page-content :deep(.system-container .system-header),
  .page-content :deep(.workspace .system) {
    margin-bottom: 24px;
    padding-bottom: 26px;
  }

  .page-content :deep(.system-container .system-logo),
  .page-content :deep(.workspace .system strong) {
    font-size: 25px;
    font-weight: 700;
    letter-spacing: -1px;
  }

  .page-content :deep(.system-container .system-label),
  .page-content :deep(.workspace .system span) {
    font-size: 11px;
  }
}
/* ===== CoDI LIQUID SILVER DESIGN ===== */

/* 상품 목록 */
.page-content :deep(.collection-banner) {
  border-radius: 24px;
}

.page-content :deep(.filters) {
  border-radius: 18px;
}

.page-content :deep(.filters input),
.page-content :deep(.filters select),
.page-content :deep(.filters button) {
  border-radius: 10px;
}

.page-content :deep(.filter-toggle) {
  border-radius: 30px;
}

/* 메인 및 상품 목록 카드 */
.page-content :deep(.product-grid .product-card) {
  border-radius: 16px;
  overflow: hidden;
}

.page-content :deep(.product-grid .product-image) {
  border-radius: 14px;
}

.page-content :deep(.recommendation-empty) {
  border-radius: 18px;
}

.page-content :deep(.profile-link) {
  border-radius: 12px;
}

/* 상품 상세 */
.page-content :deep(.detail-page) {
  border-radius: 24px;
}

.page-content :deep(.detail-page .main-image) {
  border-radius: 18px;
}

.page-content :deep(.detail-page .thumbnail) {
  border-radius: 10px;
  overflow: hidden;
}

.page-content :deep(.detail-page .fit-panel) {
  border-radius: 18px;
}

.page-content :deep(.detail-page .color-button),
.page-content :deep(.detail-page .size-list button),
.page-content :deep(.detail-page .quantity-control) {
  border-radius: 10px;
}

.page-content :deep(.detail-page .cart-button),
.page-content :deep(.detail-page .buy-button) {
  border-radius: 12px;
}

.page-content :deep(.detail-page .image-arrow) {
  border-radius: 50%;
}

/* 마이페이지 */
.page-content :deep(.mypage .system-container) {
  border-radius: 24px;
}

.page-content :deep(.mypage article) {
  border-radius: 18px;
}

.page-content :deep(.mypage button),
.page-content :deep(.mypage input:not([type="checkbox"]):not([type="radio"]):not([type="range"])),
.page-content :deep(.mypage select),
.page-content :deep(.mypage textarea) {
  border-radius: 10px;
}

/* 장바구니 */
.page-content :deep(.cart-page) {
  border-radius: 24px;
}

.page-content :deep(.cart-page .cart-summary),
.page-content :deep(.cart-page .order-summary),
.page-content :deep(.cart-page .empty-state) {
  border-radius: 18px;
}

.page-content :deep(.cart-page .item-image) {
  border-radius: 12px;
}

.page-content :deep(.cart-page button) {
  border-radius: 10px;
}

/* 주문서 및 주문완료 */
.page-content :deep(.checkout-page) {
  border-radius: 24px;
}

.page-content :deep(.checkout-page .information-block),
.page-content :deep(.checkout-page .order-summary),
.page-content :deep(.checkout-page .complete-hero),
.page-content :deep(.checkout-page .state-panel) {
  border-radius: 18px;
}

.page-content :deep(.checkout-page .item-image) {
  border-radius: 12px;
}

.page-content :deep(.checkout-page input:not([type="checkbox"])),
.page-content :deep(.checkout-page textarea),
.page-content :deep(.checkout-page .submit-button),
.page-content :deep(.checkout-page .dark-link),
.page-content :deep(.checkout-page .light-link) {
  border-radius: 10px;
}

/* 결제 페이지 */
.page-content :deep(.payment-page) {
  border-radius: 24px;
}

.page-content :deep(.payment-page .information-block),
.page-content :deep(.payment-page .payment-summary),
.page-content :deep(.payment-page .empty-state) {
  border-radius: 18px;
}

.page-content :deep(.payment-page .method-card),
.page-content :deep(.payment-page .item-image),
.page-content :deep(.payment-page .payment-button),
.page-content :deep(.payment-page .dark-link) {
  border-radius: 12px;
}

/* 로그인 및 회원가입 */
.page-content :deep(.login-page .field input),
.page-content :deep(.signup-page .field input) {
  border-radius: 10px;
  background: #F4F5F7;
}

.page-content :deep(.login-page .login-button),
.page-content :deep(.login-page .signup-button),
.page-content :deep(.signup-page .signup-button),
.page-content :deep(.signup-page .modal-close) {
  border-radius: 12px;
}

.page-content :deep(.signup-page .agreement-box),
.page-content :deep(.signup-page .terms-modal) {
  border-radius: 18px;
}
/* ===== PURCHASE SYSTEM TYPOGRAPHY ===== */

.page-content :deep(.checkout-page),
.page-content :deep(.payment-page) {
  font-family: var(--unified-font) !important;
  font-size: 13px;
  line-height: 1.6;
  color: #15171A;
}

.page-content :deep(:is(.checkout-page, .payment-page) :is(button, input, select, textarea)) {
  font-family: var(--unified-font) !important;
}

.page-content :deep(:is(.checkout-page, .payment-page) button) {
  font-size: 12px;
}

@media (min-width: 1025px) {

  .page-content :deep(.checkout-page h1),
  .page-content :deep(.payment-page h1) {
    font-size: 36px !important;
    font-weight: 600 !important;
    letter-spacing: -1.5px !important;
    line-height: 1.15 !important;
    margin: 12px 0 !important;
  }

  .page-content :deep(.checkout-page h2),
  .page-content :deep(.payment-page h2) {
    font-size: 20px !important;
    font-weight: 600 !important;
    letter-spacing: -0.5px !important;
  }

}
</style>

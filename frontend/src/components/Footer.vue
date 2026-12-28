<script setup lang="ts">
import { RouterLink } from 'vue-router'

defineOptions({
  name: 'SiteFooter',
})
</script>

<template>
  <footer class="footer">
    <div class="footer-inner">

      <div class="footer-top">
        <RouterLink to="/" class="footer-logo">
          CoDI.
        </RouterLink>

        <nav class="footer-links">
          <RouterLink to="/faq">
            자주 묻는 질문
          </RouterLink>

          <RouterLink to="/terms">
            이용약관
          </RouterLink>

          <RouterLink to="/privacy">
            개인정보 처리방침
          </RouterLink>
        </nav>
      </div>

      <div class="footer-bottom">
        <div class="footer-info">
          <p>K-Move Team Project</p>
          <p>포트폴리오용 웹사이트입니다.</p>
          <p>
            상품 이미지 출처: Kaggle Fashion Product
            Images Dataset (MIT)
          </p>
        </div>

        <p class="copyright">
          © 2026 CoDI.
        </p>
      </div>

    </div>
  </footer>
</template>

<style scoped>
.footer {
  background: #f5f5f5;
  border-top: 1px solid #e5e5e5;
  padding: 60px 0 35px;
  color: #111;
}

.footer-inner {
  width: 100%;
  max-width: 1440px;
  padding: 0 40px;
  margin: 0 auto;
}

.footer-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 40px;
  border-bottom: 1px solid #d5d5d5;
}

.footer-logo {
  font-size: 42px;
  font-weight: 800;
  letter-spacing: -3px;
}

.footer-links {
  display: flex;
  gap: 24px;
  font-size: 13px;
}

.footer-links a:hover {
  text-decoration: underline;
}

.footer-bottom {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  padding-top: 30px;
  color: #767676;
  font-size: 12px;
  line-height: 1.8;
}

.copyright {
  white-space: nowrap;
}
@media (max-width: 600px) {
  .footer {
    padding: 36px 0 24px;
  }

  .footer-inner {
    padding: 0 20px;
    box-sizing: border-box;
  }

  .footer-top {
    flex-direction: column;
    align-items: flex-start;
    gap: 24px;
    padding-bottom: 24px;
  }

  .footer-logo {
    font-size: 34px;
  }

  .footer-links {
    flex-wrap: wrap;
    gap: 12px 18px;
    font-size: 12px;
  }

  .footer-bottom {
    flex-direction: column;
    align-items: flex-start;
    gap: 20px;
    padding-top: 24px;
    font-size: 11px;
  }
}
.footer {
  background: #F4F5F7;
  border-top-color: #DFE3E8;
}
</style>
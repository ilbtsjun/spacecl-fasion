
<template>
  <section class="error-page">
    <div class="error-container">

      <div class="system-bar">
        <span>CoDI*</span>
        <span>SYSTEM / ERROR 404</span>
      </div>

      <div class="error-content">

        <div class="error-graphic" aria-hidden="true">
          <div class="circle circle-outer"></div>
          <div class="circle circle-inner"></div>
          <div class="diamond"></div>
          <span class="cross cross-top">+</span>
          <span class="cross cross-bottom">+</span>
          <span class="error-number">404</span>
        </div>

        <p class="error-label">ERROR CODE / 00404</p>

        <h1>PAGE NOT<br />FOUND.</h1>

        <p class="description">
          요청하신 페이지를 찾을 수 없습니다.<br />
          주소가 변경되었거나 존재하지 않는 페이지입니다.
        </p>

        <RouterLink to="/" class="home-button">
          <span>BACK TO HOME</span>
          <span>↗</span>
        </RouterLink>

      </div>

      <div class="system-footer">
        <span>CoDI. / SYSTEM INTERFACE</span>
        <span>END OF REQUEST</span>
      </div>

    </div>
  </section>
</template>

<style scoped>
.error-page {
  min-height: 75vh;
  padding: 60px 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f4f5f7;
  color: #15171a;
}

.error-container {
  width: 100%;
  max-width: 960px;
  border: 1px solid #a9adb4;
  background: #dfe3e8;
}

.system-bar,
.system-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 20px 28px;
  font-size: 11px;
  letter-spacing: 1.5px;
}

.system-bar {
  border-bottom: 1px solid #a9adb4;
}

.system-bar span:first-child {
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -1px;
}

.system-footer {
  border-top: 1px solid #a9adb4;
  color: #626871;
}

.error-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 24px 60px;
  text-align: center;
}

.error-graphic {
  position: relative;
  width: 240px;
  height: 240px;
  display: grid;
  place-items: center;
  margin-bottom: 30px;
}

.circle {
  position: absolute;
  border: 1px solid #a9adb4;
  border-radius: 50%;
}

.circle-outer {
  width: 220px;
  height: 220px;
}

.circle-inner {
  width: 160px;
  height: 160px;
}

.diamond {
  position: absolute;
  width: 145px;
  height: 145px;
  border: 1px solid #626871;
  transform: rotate(45deg);
}

.error-number {
  position: relative;
  font-size: 76px;
  font-weight: 800;
  letter-spacing: -7px;
}

.cross {
  position: absolute;
  font-size: 20px;
  color: #626871;
}

.cross-top {
  top: 0;
  right: 0;
}

.cross-bottom {
  bottom: 0;
  left: 0;
}

.error-label {
  font-size: 11px;
  letter-spacing: 3px;
  color: #626871;
  margin-bottom: 18px;
}

.error-content h1 {
  margin: 0;
  font-size: clamp(44px, 7vw, 82px);
  font-weight: 800;
  line-height: 0.95;
  letter-spacing: -0.06em;
}

.description {
  margin: 28px 0 36px;
  font-size: 14px;
  line-height: 1.8;
  color: #626871;
}

.home-button {
  width: 100%;
  max-width: 300px;
  box-sizing: border-box;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  background: #181b20;
  color: #f4f5f7;
  text-decoration: none;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 2px;
  transition: background 0.2s;
}

.home-button:hover {
  background: #393e45;
}

@media (max-width: 600px) {
  .error-page {
    padding: 30px 16px;
  }

  .system-bar,
  .system-footer {
    padding: 16px;
    font-size: 9px;
    letter-spacing: 0.5px;
  }

  .error-content {
    padding: 32px 16px 40px;
  }
}
</style>

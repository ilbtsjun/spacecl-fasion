<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import { useCheckoutStore } from '@/stores/checkout'

const router = useRouter()
const auth = useAuthStore()
const checkout = useCheckoutStore()
const opened = ref(false)
const password = ref('')
const agreed = ref(false)
const busy = ref(false)
const errorMessage = ref('')
const canWithdraw = computed(() => password.value.length > 0 && password.value.length <= 64 && agreed.value && !busy.value)
function toggle() {
  if (busy.value) return
  opened.value = !opened.value
  password.value = ''
  agreed.value = false
  errorMessage.value = ''
}
async function withdrawAccount() {
  if (!canWithdraw.value) return
  busy.value = true
  errorMessage.value = ''
  try {
    await http.delete('/users/me', { data: { password: password.value } })
  } catch (error) {
    const message = isAxiosError(error) ? error.response?.data?.message : undefined
    errorMessage.value = typeof message === 'string' ? message : '회원탈퇴에 실패했습니다. 다시 시도해 주세요.'
    password.value = ''
    busy.value = false
    return
  }
  password.value = ''
  agreed.value = false
  checkout.clearDraft()
  auth.clearAuth()
  auth.initialized = true
  window.alert('회원탈퇴가 완료되었습니다.')
  await router.replace('/')
}
</script>

<template>
  <section class="withdrawal-section">
    <div class="withdrawal-module" :class="{ deconstructed: opened }">
      <div class="withdrawal-layout">
        <div class="graphic">
          <svg viewBox="0 0 180 180" aria-hidden="true">
            <g class="grid-lines" fill="none" stroke="#A9ADB4" stroke-width="0.7">
              <circle cx="90" cy="90" r="25" />
              <circle cx="90" cy="90" r="50" />
              <circle cx="90" cy="90" r="75" />
              <path d="M90 5 V175 M5 90 H175" />
            </g>
            <g class="diamond"><path d="M90 20 L160 90 L90 160 L20 90 Z" fill="#C5CAD1" fill-opacity="0.5" stroke="#626871" /></g>
            <g class="square"><rect x="47" y="47" width="86" height="86" fill="#A9ADB4" fill-opacity="0.2" stroke="#15171A" /></g>
            <circle cx="90" cy="90" r="4" fill="#15171A" />
            <text x="10" y="178" font-size="7" fill="#626871">FIG. 05 / {{ opened ? 'DECONSTRUCTED' : 'IDENTITY' }}</text>
          </svg>
        </div>
        <div class="content">
          <span>05 / DECONSTRUCTION</span>
          <h3>DISSOLVE.</h3>
          <p>계정 및 개인 프로필 해체</p>
          <div class="identity-status">IDENTITY / {{ opened ? 'PENDING' : 'ACTIVE' }}</div>
        </div>
      </div>
      <button type="button" class="trigger" :disabled="busy" :aria-expanded="opened" aria-controls="withdrawal-confirmation" @click="toggle">
        <span>{{ opened ? 'CANCEL DECONSTRUCTION' : 'DECONSTRUCT ACCOUNT' }}</span>
        <span>{{ opened ? '−' : '회원탈퇴 ↗' }}</span>
      </button>
    </div>
    <Transition name="withdrawal">
      <form v-if="opened" id="withdrawal-confirmation" class="confirmation" @submit.prevent="withdrawAccount">
        <span class="caption">AUTHORIZATION REQUIRED</span>
        <h3>CONFIRM WITHDRAWAL.</h3>
        <div class="notice">
          <p>01 / 탈퇴한 계정은 복구할 수 없습니다.</p>
          <p>02 / 개인 프로필 및 계정 정보가 삭제 또는 익명화됩니다.</p>
          <p>03 / 진행 중인 주문이 있으면 탈퇴할 수 없습니다.</p>
        </div>
        <label class="password-field">
          <span>CURRENT PASSWORD</span>
          <input v-model="password" type="password" autocomplete="current-password" maxlength="64" placeholder="현재 비밀번호 입력" :disabled="busy" required />
        </label>
        <label class="agreement"><input v-model="agreed" type="checkbox" :disabled="busy" /><span>안내 사항을 확인했으며 회원탈퇴에 동의합니다.</span></label>
        <p v-if="errorMessage" class="withdrawal-error" role="alert">{{ errorMessage }}</p>
        <div class="actions">
          <button type="button" class="cancel" :disabled="busy" @click="toggle">CANCEL</button>
          <button type="submit" class="submit" :disabled="!canWithdraw">{{ busy ? 'PROCESSING...' : 'CONFIRM ↗' }}</button>
        </div>
      </form>
    </Transition>
  </section>
</template>

<style scoped>
.withdrawal-section { max-width:620px; margin-top:48px; padding-top:26px; border-top:1px solid #A9ADB4; color:#15171A; }
.withdrawal-module { padding:20px; background:#DFE3E8; border:1px solid #A9ADB4; transition:background-color .3s ease; }
.withdrawal-module:hover { background:#D5DAE1; }
.withdrawal-layout { display:grid; grid-template-columns:42% minmax(0,1fr); align-items:center; gap:22px; margin-bottom:20px; }
.graphic svg { display:block; width:100%; overflow:visible; }
.diamond,.square { transform-origin:90px 90px; transition:transform .6s ease; }
.deconstructed .diamond { transform:translate(-9px,-9px) rotate(-12deg); }
.deconstructed .square { transform:translate(12px,10px) rotate(15deg); }
.deconstructed .grid-lines circle { stroke-dasharray:3 6; }
.content { min-width:0; }
.content > span,.caption { color:#626871; font-size:11px; letter-spacing:.3px; }
.content h3 { margin:14px 0 8px; color:#15171A; font-size:clamp(22px,4vw,36px); font-weight:400; letter-spacing:-1px; }
.content p { margin:0; color:#626871; font-size:13px; }
.identity-status { margin-top:20px; padding-top:14px; border-top:1px solid #A9ADB4; color:#626871; font-size:11px; }
.trigger { display:flex; justify-content:space-between; align-items:center; gap:12px; width:100%; padding:15px; border:1px solid #626871; border-radius:0; background:transparent; color:#15171A; font-size:11px; cursor:pointer; transition:background-color .3s ease; }
.trigger:hover:not(:disabled) { background:#B2B8C1; }
.confirmation { display:flex; flex-direction:column; gap:20px; margin-top:5px; padding:24px; border:1px solid #A9ADB4; background:#E5E8EC; }
.confirmation h3 { margin:0; font-size:24px; font-weight:400; letter-spacing:-.5px; }
.notice { padding:12px 0; border-top:1px solid #A9ADB4; border-bottom:1px solid #A9ADB4; }
.notice p { margin:8px 0; color:#555B64; font-size:12px; line-height:1.8; }
.password-field { display:flex; flex-direction:column; gap:12px; }
.password-field span { color:#626871; font-size:11px; }
.password-field input { box-sizing:border-box; width:100%; height:52px; padding:0 14px; border:1px solid #A9ADB4; border-radius:0; background:#F4F5F7; color:#15171A; font-size:14px; }
.agreement { display:flex; align-items:flex-start; gap:10px; font-size:12px; line-height:1.6; }
.agreement input { flex-shrink:0; width:15px; height:15px; accent-color:#181B20; }
.actions { display:grid; grid-template-columns:1fr 1fr; gap:5px; }
.actions button { min-height:48px; padding:12px; border-radius:0; font-size:12px; cursor:pointer; transition:background-color .3s ease; }
.cancel { border:1px solid #A9ADB4; background:transparent; color:#15171A; }
.cancel:hover:not(:disabled) { background:#C5CAD1; }
.submit { border:1px solid #181B20; background:#181B20; color:#FFF; }
.submit:hover:not(:disabled) { background:#363B43; }
.submit:disabled { background:#A9ADB4; border-color:#A9ADB4; }
button:disabled { cursor:not-allowed; }
.withdrawal-error { color:#B32626; font-size:13px; }
.withdrawal-enter-active,.withdrawal-leave-active { transition:opacity .3s ease,transform .3s ease; }
.withdrawal-enter-from,.withdrawal-leave-to { opacity:0; transform:translateY(-8px); }
@media(max-width:600px) { .withdrawal-module,.confirmation { padding:14px; } .withdrawal-layout { gap:12px; } .content p { font-size:11px; } .confirmation h3 { font-size:20px; } }
@media(prefers-reduced-motion:reduce) { .diamond,.square,.withdrawal-enter-active,.withdrawal-leave-active { transition:none; } }
</style>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { http } from '../api/http'
import { useAuthStore } from '@/stores/auth'
import { isAxiosError } from 'axios'
interface Product { id:number; name:string; brand:string; finalPrice:number; thumbnailUrl:string|null; status?:string }
interface Category { id:number; name:string; slot:string; children?:Category[] }
interface Item { slot:string; product:Product }
interface Options { occasions:{code:string;label:string}[]; budgetMin:number; budgetMax:number }
const slots = [{code:'TOP',name:'상의'},{code:'BOTTOM',name:'하의'},{code:'SHOES',name:'신발'},{code:'OUTER',name:'아우터'}]
const auth=useAuthStore()
const options=ref<Options|null>(null), categories=ref<Category[]>([])
const budget=ref(150000), occasion=ref(''), gender=ref(''), includeOuter=ref(false)
const selected=ref<Record<string,Product>>({}), locked=ref<Record<string,boolean>>({}), limits=ref<Record<string,number>>({})
const active=ref(''), categoryId=ref<number|null>(null), keyword=ref(''), candidates=ref<Product[]>([]), page=ref(1), count=ref(0)
const loading=ref(false), busy=ref(false), saving=ref(false), saved=ref(false), error=ref(''), pickerError=ref(''), title=ref('')
const total=computed(()=>Object.values(selected.value).reduce((s,p)=>s+p.finalPrice,0))
const remaining=computed(()=>budget.value-total.value)
const usage=computed(()=>budget.value>0?Math.min(100,total.value/budget.value*100):0)
const validBudget=computed(()=>!!options.value && Number.isInteger(budget.value)&&budget.value>=options.value.budgetMin&&budget.value<=options.value.budgetMax)
const complete=computed(()=>['TOP','BOTTOM','SHOES'].every(s=>!!selected.value[s])&&(!includeOuter.value||!!selected.value.OUTER))
const availableCategories=computed(()=>{const out:Category[]=[];function visit(c:Category){if(c.slot===active.value)out.push(c);c.children?.forEach(visit)}categories.value.forEach(visit);return out})
const maxPrice=computed(()=>Math.max(0,Math.min(remaining.value+(selected.value[active.value]?.finalPrice??0),limits.value[active.value]??budget.value)))
const blocked=computed(()=>busy.value||saving.value)
const price=(n:number)=>n.toLocaleString('ko-KR')+'원'
let request=0
watch([budget,occasion,selected,includeOuter],()=>{saved.value=false},{deep:true})
async function init(){error.value='';try{const [o,c]=await Promise.all([http.get<Options>('/outfits/options'),http.get<Category[]>('/categories')]);options.value=o.data;categories.value=c.data;occasion.value=o.data.occasions[0]?.code??'';budget.value=Math.max(o.data.budgetMin,Math.min(o.data.budgetMax,150000))}catch{error.value='설정 정보를 불러오지 못했습니다.'}}
onMounted(init)
function closePicker(){request++;active.value='';loading.value=false;candidates.value=[]}
function openPicker(slot:string){if(blocked.value||locked.value[slot]||!validBudget.value)return;active.value=slot;categoryId.value=availableCategories.value[0]?.id??null;keyword.value='';page.value=1;void search()}
async function search(){const id=++request; candidates.value=[];count.value=0;pickerError.value='';if(categoryId.value===null){pickerError.value='해당 상품 카테고리가 없습니다.';loading.value=false;return}loading.value=true;try{const {data}=await http.get<{items:Product[];total:number}>('/products',{params:{categoryId:categoryId.value,keyword:keyword.value.trim()||undefined,maxPrice:maxPrice.value,page:page.value,pageSize:20,sort:'price_asc'}});if(id!==request)return;candidates.value=data.items.filter(p=>p.status==='ON_SALE'&&p.finalPrice<=maxPrice.value);count.value=data.total}catch{if(id===request)pickerError.value='상품을 불러오지 못했습니다.'}finally{if(id===request)loading.value=false}}
function choose(p:Product){const s=active.value;if(!s||blocked.value||locked.value[s]||p.finalPrice>maxPrice.value||!validBudget.value)return;selected.value[s]=p;if(s==='OUTER')includeOuter.value=true;closePicker()}
function remove(s:string){if(blocked.value||locked.value[s])return;delete selected.value[s];if(s==='OUTER')includeOuter.value=false;closePicker()}
function toggleOuter(){if(blocked.value||locked.value.OUTER)return;if(includeOuter.value){delete selected.value.OUTER;includeOuter.value=false}else includeOuter.value=true;closePicker()}
async function autoBuild(){if(blocked.value||!validBudget.value||!occasion.value)return;closePicker();busy.value=true;error.value='';try{const {data}=await http.post<{items:Item[]}>('/outfits/build',{budget:budget.value,occasion:occasion.value,gender:gender.value||null,includeOuter:includeOuter.value});const next:Record<string,Product>={};for(const s of slots){const p=locked.value[s.code]?selected.value[s.code]:data.items.find(i=>i.slot===s.code)?.product;if(p)next[s.code]=p}if(Object.values(next).reduce((a,p)=>a+p.finalPrice,0)>budget.value||Object.entries(next).some(([s,p])=>p.finalPrice>(limits.value[s]??budget.value))){error.value='고정 상품 또는 개별 예산과 맞는 자동 조합을 찾지 못했습니다. 직접 선택하거나 조건을 조정해 주세요.';return}selected.value=next}catch{error.value='자동 코디를 구성하지 못했습니다.'}finally{busy.value=false}}
async function save(){if(blocked.value||saved.value||!complete.value||!validBudget.value||remaining.value<0||!occasion.value)return;error.value='';if(!auth.isLoggedIn){error.value='로그인 후 코디를 저장할 수 있습니다.';return}if(!title.value.trim()||title.value.trim().length>50){error.value='코디 이름을 1~50자로 입력해 주세요.';return}saving.value=true;try{await http.post('/outfits',{title:title.value.trim(),occasion:occasion.value,budget:budget.value,items:Object.entries(selected.value).map(([slot,p])=>({slot,productId:p.id}))});saved.value=true}catch(e){error.value=isAxiosError(e)?e.response?.data?.message||'저장 실패':'저장 실패'}finally{saving.value=false}}
function updateBudget(event: Event) {
  const input = event.target as HTMLInputElement
  const digits = input.value.replace(/[^0-9]/g, '')

  budget.value = Number(digits) || 0
  input.value = budget.value.toLocaleString('ko-KR')
}
</script>
<template>
<main class="workspace">
<header class="system"><strong>CoDI*</strong><span>SYSTEM 003 / OUTFIT BUILDER</span></header>
<section class="hero"><div><small>CoDI / STYLING WORKSPACE</small><h1>BUILD YOUR FIT.</h1><p>당신의 예산, 당신의 스타일. 직접 상품을 골라 코디를 완성하세요.</p></div><div class="budget"><label for="budget">TOTAL BUDGET / 전체 예산</label><input
  id="budget"
  type="text"
  inputmode="numeric"
  :value="budget.toLocaleString('ko-KR')"
  :disabled="blocked"
  @input="updateBudget"
/><input v-if="options" v-model.number="budget" type="range" :min="options.budgetMin" :max="options.budgetMax" step="10000" aria-label="예산 조절" :disabled="blocked"/><small v-if="options">{{price(options.budgetMin)}} — {{price(options.budgetMax)}}</small></div></section>
<div class="metrics"><div><small>USED / 사용 금액</small><strong>{{price(total)}}</strong></div><div :class="{over:remaining<0}"><small>REMAINING / 잔여 예산</small><strong>{{price(remaining)}}</strong></div><div><small>BUDGET USAGE</small><strong>{{usage.toFixed(1)}}%</strong><div class="track"><i :style="{width:usage+'%'}"/></div></div></div>
<p v-if="!validBudget && options" class="error">예산 범위를 확인해 주세요.</p><p v-if="remaining<0" class="error">예산을 초과했습니다. 상품을 변경하거나 예산을 늘려 주세요.</p>
<section class="controls auto-panel">
  <div class="section-head"><h2>01 / AUTO BUILD</h2><small>OPTIONAL / 자동 구성</small></div>
  <div class="auto-grid">
    <div class="auto-field"><small>OCCASION / 상황</small><div class="auto-options"><button v-for="o in options?.occasions" :key="o.code" type="button" :class="{chosen:occasion===o.code}" :aria-pressed="occasion===o.code" :disabled="blocked" @click="occasion=o.code">{{o.label}}</button></div></div>
    <div class="auto-field"><small>GENDER / 성별</small><div class="auto-options"><button v-for="g in [{code:'',label:'전체'},{code:'M',label:'남성'},{code:'F',label:'여성'}]" :key="g.code" type="button" :class="{chosen:gender===g.code}" :aria-pressed="gender===g.code" :disabled="blocked" @click="gender=g.code">{{g.label}}</button></div></div>
    <div class="auto-field"><small>OUTERWEAR / 아우터</small><button type="button" class="outer-toggle" role="switch" :aria-checked="includeOuter" :disabled="blocked||locked.OUTER" @click="toggleOuter"><span>{{includeOuter?'포함':'미포함'}}</span><span class="switch-track" :class="{on:includeOuter}"><i/></span></button></div>
    <button type="button" class="dark auto-submit" :disabled="blocked||!validBudget||!occasion" @click="autoBuild">{{busy?'구성 중...':'자동 코디 구성 ↗'}}</button>
  </div>
</section>
<div class="section-head"><h2>02 / YOUR OUTFIT</h2><small>{{Object.keys(selected).length}} / {{includeOuter?4:3}} SELECTED</small></div>
<div class="slots"><article v-for="(s,i) in slots" :key="s.code" :class="{current:active===s.code}"><div class="slot-head"><small>0{{i+1}} / {{s.code}}</small><button v-if="selected[s.code]" :disabled="blocked" :aria-pressed="!!locked[s.code]" @click="locked[s.code]=!locked[s.code];closePicker()">{{locked[s.code]?'고정 해제':'고정'}}</button></div><button class="visual" :disabled="blocked||locked[s.code]||!validBudget" @click="openPicker(s.code)"><img v-if="selected[s.code]?.thumbnailUrl" :src="selected[s.code]?.thumbnailUrl||''" :alt="selected[s.code]?.name"/><span v-else class="empty"><b>+</b>{{s.name}} {{selected[s.code]?'변경':'선택'}}</span></button><div class="info"><small>{{selected[s.code]?.brand||s.name}}</small><strong>{{selected[s.code]?.name||'상품 미선택'}}</strong><span>{{selected[s.code]?price(selected[s.code]!.finalPrice):s.code==='OUTER'?'선택 사항':'—'}}</span><label>최대 상품 가격<input type="number" min="0" step="1000" :value="limits[s.code]??''" placeholder="제한 없음" :disabled="blocked" @change="($event.target as HTMLInputElement).value===''?delete limits[s.code]:limits[s.code]=Math.max(0,Number(($event.target as HTMLInputElement).value));closePicker()"/></label><div class="actions"><button class="dark" :disabled="blocked||locked[s.code]||!validBudget" @click="openPicker(s.code)">{{selected[s.code]?'CHANGE':'SELECT'}} ↗</button><button v-if="selected[s.code]" :disabled="blocked||locked[s.code]" @click="remove(s.code)">삭제</button></div></div></article></div>
<section v-if="active" class="picker"><div class="section-head"><h2>{{slots.find(s=>s.code===active)?.name}} 선택</h2><button @click="closePicker">닫기 ×</button></div><p>선택 가능 금액: {{price(maxPrice)}}</p><form class="search" @submit.prevent="page=1;search()"><select v-model="categoryId" aria-label="카테고리" @change="page=1;search()"><option v-for="c in availableCategories" :key="c.id" :value="c.id">{{c.name}}</option></select><input v-model="keyword" maxlength="50" placeholder="상품 검색" aria-label="상품 검색"/><button class="dark">검색</button></form><p v-if="loading">상품 조회 중...</p><p v-else-if="pickerError" class="error">{{pickerError}}</p><p v-else-if="!candidates.length">현재 페이지에 선택 가능한 상품이 없습니다.</p><div class="catalog"><button v-for="p in candidates" :key="p.id" @click="choose(p)"><img v-if="p.thumbnailUrl" :src="p.thumbnailUrl" :alt="p.name"/><small>{{p.brand}}</small><span>{{p.name}}</span><strong>{{price(p.finalPrice)}}</strong></button></div><div class="actions"><button :disabled="page<=1||loading" @click="page--;search()">이전</button><span>{{page}}</span><button :disabled="page*20>=count||loading" @click="page++;search()">다음</button></div></section>

<section class="save"><div><small>03 / ARCHIVE</small><h2>SAVE YOUR FIT.</h2><p>상의·하의·신발을 선택하고 예산 안에서 저장하세요.</p></div><div><input v-model="title" maxlength="50" placeholder="코디 이름" aria-label="코디 이름" :disabled="saving"/><button class="dark" :disabled="blocked||saved||!complete||!validBudget||remaining<0||!occasion" @click="save">{{saved?'저장 완료':saving?'저장 중...':'SAVE MY OUTFIT ↗'}}</button></div></section><p v-if="error" class="error" role="alert">{{error}}</p><button v-if="!options&&!busy" @click="init">설정 다시 불러오기</button>
</main>
</template>
<style scoped>
.workspace{box-sizing:border-box;max-width:1160px;margin:64px auto;padding:26px;background:#f4f5f7;color:#15171a}.workspace *{box-sizing:border-box}.system,.section-head,.slot-head,.actions{display:flex;align-items:center;justify-content:space-between;gap:10px}.system{padding-bottom:36px;border-bottom:1px solid #15171a}.system strong{font-size:26px}.system span,small{font-size:11px;letter-spacing:.6px}.hero{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:center;padding:32px 0 18px}.hero h1{font-size:clamp(32px,4.5vw,64px);letter-spacing:-.06em;margin:14px 0}.hero p,.save p{color:#626871;font-size:13px;line-height:1.6}.budget{background:#181b20;color:#fff;padding:24px;display:grid;gap:14px}.budget input[type=number]{font-size:36px;background:transparent;color:white;border:0;border-bottom:1px solid #777;padding:8px 0}.budget input[type=range]{accent-color:#dfe3e8;width:100%}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.metrics>div{background:#dfe3e8;padding:20px;display:grid;gap:12px}.metrics>div:nth-child(2){background:#181b20;color:white}.metrics strong{font-size:clamp(17px,2vw,28px)}.metrics .over{background:#682b2b!important}.track{height:5px;background:#a9adb4}.track i{display:block;height:100%;background:#181b20}.section-head{margin:30px 0 12px;border-bottom:1px solid #a9adb4;padding-bottom:12px}.section-head h2,.save h2{font-size:20px;margin:0;letter-spacing:-.04em}.slots{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.slots article{border:1px solid #a9adb4;min-width:0;background:#e5e8ec}.slots article.current{border:2px solid #181b20}.slot-head{padding:10px}.workspace button,.workspace input,.workspace select{font:inherit;border:1px solid #a9adb4;border-radius:0;padding:10px;background:#f4f5f7;color:#15171a;min-width:0}.workspace button{cursor:pointer;transition:background-color .2s,border-color .2s}.workspace button:hover:not(:disabled){background:#c5cad1;border-color:#626871}.workspace button:disabled{opacity:.45;cursor:not-allowed}.workspace button.dark{background:#181b20;color:white;border-color:#181b20}.workspace button.dark:hover:not(:disabled){background:#454545}.workspace button.visual{width:100%;aspect-ratio:3/4;padding:0;border:0;background:#d5dae0;display:grid;place-items:center;overflow:hidden}.visual img,.catalog img{width:100%;height:100%;object-fit:contain}.empty{display:grid;gap:10px;color:#626871;text-align:center}.empty b{font-size:44px;font-weight:300}.info{display:grid;gap:10px;padding:12px}.info strong{font-size:13px;overflow-wrap:anywhere}.info label{font-size:11px;display:grid;gap:5px}.info input{width:100%}.actions button.dark{flex:1}.picker,.controls{margin-top:24px;padding:20px;background:#dfe3e8}.picker .section-head,.controls .section-head{margin-top:0}.search{display:flex;gap:10px;align-items:end;flex-wrap:wrap}.search input{flex:1}.search label{display:grid;gap:5px;font-size:12px;flex:1}.catalog{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:16px 0}.catalog button{display:grid;gap:8px;text-align:left;font-size:12px}.catalog img{aspect-ratio:3/4;height:auto}.save{margin-top:24px;border-top:1px solid #a9adb4;padding-top:24px;display:grid;grid-template-columns:1fr 1fr;gap:20px}.save>div:last-child{display:grid;gap:8px}.error{color:#9b2424;font-size:13px}.workspace :focus-visible{outline:2px solid #626871;outline-offset:3px}@media(max-width:800px){.workspace{margin:24px 12px;padding:16px}.hero,.save{grid-template-columns:1fr}.slots{grid-template-columns:repeat(2,minmax(0,1fr))}.catalog{grid-template-columns:repeat(3,minmax(0,1fr))}.metrics>div{padding:10px}}@media(max-width:480px){.metrics{grid-template-columns:1fr}.catalog{grid-template-columns:repeat(2,minmax(0,1fr))}.system span{font-size:9px}.search>*{max-width:100%}}

.auto-panel{padding:20px;background:#dfe3e8;border:1px solid #a9adb4}.auto-panel .section-head{margin-bottom:18px}.auto-grid{display:grid;grid-template-columns:1.5fr 1fr .85fr 1fr;gap:14px;align-items:end}.auto-field{display:grid;gap:9px;min-width:0}.auto-field>small{color:#626871;font-size:10px;letter-spacing:.5px}.auto-options{display:flex;gap:4px}.workspace .auto-options button{flex:1;padding:0 6px;height:44px;font-size:12px;white-space:nowrap;background:#f4f5f7}.workspace .auto-options button.chosen,.workspace .auto-options button.chosen:hover:not(:disabled){background:#181b20;color:#fff;border-color:#181b20}.workspace .outer-toggle{display:flex;align-items:center;justify-content:space-between;gap:8px;height:44px;font-size:12px;padding:0 10px}.switch-track{width:36px;height:20px;border-radius:20px;background:#a9adb4;padding:3px;display:flex;align-items:center;flex-shrink:0;transition:background .2s}.switch-track i{width:14px;height:14px;border-radius:50%;background:white;transition:transform .2s}.switch-track.on{background:#181b20}.switch-track.on i{transform:translateX(16px)}.workspace .auto-submit{height:44px;font-size:12px;white-space:nowrap;padding:0 10px}.auto-panel+ .section-head{margin-top:28px}@media(max-width:1000px){.auto-grid{grid-template-columns:1fr 1fr}}@media(max-width:480px){.auto-grid{grid-template-columns:1fr}.auto-panel{padding:14px}}
/* Compact layout */
@media (min-width: 1025px) {
  .workspace {
    width: calc(100% - 48px);
    max-width: 960px;
    margin: 48px auto;
    padding: 26px;
    box-sizing: border-box;
  }
}
.budget #budget {
  width: 100%;
  box-sizing: border-box;
  background: transparent;
  color: #F4F5F7;
  font-size: 32px;
  font-weight: 700;
  font-family: inherit;
  line-height: 1.2;
  border: none;
  border-bottom: 1px solid #626871;
  border-radius: 0;
  padding: 24px 0 18px;
  outline: none;
  box-shadow: none;
}

/* LIQUID SILVER WORKSPACE */

.workspace {
  --silver-bg: #F4F5F7;
  --silver-panel: #DFE3E8;
  --silver-inner: #E9EBEE;
  --silver-line: #B9BEC5;
  --silver-ink: #181B20;

  background: var(--silver-bg);
  border-radius: 24px;
}

/* HEADER */

.workspace .system {
  border-bottom-color: var(--silver-line);
}

/* TOTAL BUDGET */

.workspace .budget {
  background: var(--silver-panel);
  color: var(--silver-ink);
  border-radius: 18px;
  box-shadow: inset 0 0 0 1px var(--silver-line);
}

.workspace .budget #budget {
  background: transparent;
  color: var(--silver-ink);
  border-bottom-color: var(--silver-line);
}

.workspace .budget input[type="range"] {
  accent-color: var(--silver-ink);
}

/* BUDGET DASHBOARD */

.workspace .metrics > div {
  background: var(--silver-panel);
  color: var(--silver-ink);
  border-radius: 16px;
  box-shadow: inset 0 0 0 1px var(--silver-line);
}

.workspace .metrics > div:nth-child(2) {
  background: var(--silver-ink);
  color: #F4F5F7;
  box-shadow: none;
}

.workspace .metrics .over {
  background: #682B2B !important;
  color: #FFFFFF;
}

.workspace .track {
  background: #B9BEC5;
  border-radius: 20px;
  overflow: hidden;
}

.workspace .track i {
  background: var(--silver-ink);
  border-radius: 20px;
}

/* AUTO BUILD */

.workspace .auto-panel {
  background: var(--silver-panel);
  border-color: var(--silver-line);
  border-radius: 18px;
}

.workspace .section-head {
  border-bottom-color: var(--silver-line);
}

.workspace .auto-options button {
  background: var(--silver-inner);
  border-color: var(--silver-line);
  border-radius: 30px;
}

.workspace .auto-options button.chosen,
.workspace .auto-options button.chosen:hover:not(:disabled) {
  background: var(--silver-ink);
  border-color: var(--silver-ink);
  color: #F4F5F7;
}

.workspace .outer-toggle {
  background: var(--silver-inner);
  border-color: var(--silver-line);
  border-radius: 30px;
}

.workspace .auto-submit {
  border-radius: 12px;
}

/* OUTFIT CARDS */

.workspace .slots article {
  background: var(--silver-panel);
  border-color: var(--silver-line);
  border-radius: 16px;
  overflow: hidden;
  transition:
    background-color .2s,
    border-color .2s;
}

.workspace .slots article.current {
  border-color: var(--silver-ink);
  background: #D5D9DE;
}

.workspace .slot-head button {
  border-radius: 30px;
}

.workspace button.visual {
  background: var(--silver-inner);
  border-radius: 10px;
}

.workspace .visual:hover:not(:disabled) {
  background: #CDD2D8;
}

.workspace .empty {
  color: #626871;
}

/* INPUTS & BUTTONS */

.workspace input:not([type="range"]):not(#budget),
.workspace select {
  background: var(--silver-inner);
  border-color: var(--silver-line);
  border-radius: 10px;
}

.workspace button:not(.visual) {
  border-radius: 10px;
  border-color: var(--silver-line);
}

.workspace .auto-options button,
.workspace .outer-toggle,
.workspace .slot-head button {
  border-radius: 30px;
}

.workspace button.dark {
  background: var(--silver-ink);
  border-color: var(--silver-ink);
  color: #F4F5F7;
}

.workspace button.dark:hover:not(:disabled) {
  background: #454950;
  border-color: #454950;
}

/* PRODUCT PICKER */

.workspace .picker {
  background: var(--silver-panel);
  border-radius: 18px;
  box-shadow: inset 0 0 0 1px var(--silver-line);
}

.workspace .catalog button {
  background: var(--silver-inner);
  border-color: var(--silver-line);
  border-radius: 12px;
  overflow: hidden;
}

.workspace .catalog img {
  border-radius: 8px;
}

.workspace .catalog button:hover:not(:disabled) {
  background: #C5CAD1;
}

/* ARCHIVE */

.workspace .save {
  border-top-color: var(--silver-line);
}

.workspace .save input,
.workspace .save button {
  border-radius: 12px;
}

/* MOBILE */

@media (max-width: 800px) {
  .workspace {
    border-radius: 18px;
  }

  .workspace .budget,
  .workspace .auto-panel,
  .workspace .picker {
    border-radius: 14px;
  }
}
</style>


<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { isAxiosError } from 'axios'
import { http } from '@/api/http'

interface DailySales {
  date: string
  orders: number
  sales: number
}

interface LowStockItem {
  productId: number
  productName: string
  color: string
  size: string
  stock: number
}

interface Dashboard {
  totalOrders: number
  totalSales: number
  todayOrders: number
  todaySales: number
  userCount: number
  onSaleCount: number
  dailySales: DailySales[]
  lowStock: LowStockItem[]
  chatFailRate: number | null
}

const dashboard = ref<Dashboard | null>(null)
const loading = ref(false)
const errorMessage = ref('')

const chartMode = ref<'sales' | 'orders'>('sales')

function money(value: number) {
  return '₩' + value.toLocaleString('ko-KR')
}

function count(value: number) {
  return value.toLocaleString('ko-KR')
}

const metrics = computed(() => {
  const data = dashboard.value

  if (!data) return []

  return [
    {
      label: 'TOTAL SALES',
      description: '누적 매출',
      value: money(data.totalSales),
    },
    {
      label: 'TOTAL ORDERS',
      description: '누적 주문',
      value: count(data.totalOrders),
    },
    {
      label: 'TODAY SALES',
      description: '오늘 매출',
      value: money(data.todaySales),
    },
    {
      label: 'TODAY ORDERS',
      description: '오늘 주문',
      value: count(data.todayOrders),
    },
    {
      label: 'TOTAL USERS',
      description: '전체 회원',
      value: count(data.userCount),
    },
    {
      label: 'ON SALE',
      description: '판매 중인 상품',
      value: count(data.onSaleCount),
    },
  ]
})

const chartMax = computed(() => {
  const values = dashboard.value?.dailySales.map(
    day => day[chartMode.value]
  ) ?? []

  return Math.max(1, ...values)
})

function barHeight(day: DailySales) {
  return `${day[chartMode.value] / chartMax.value * 100}%`
}

function chartValue(day: DailySales) {
  return chartMode.value === 'sales'
    ? money(day.sales)
    : count(day.orders)
}

async function fetchDashboard() {
  if (loading.value) return

  loading.value = true
  errorMessage.value = ''

  try {
    const { data } = await http.get<Dashboard>(
      '/admin/dashboard'
    )

    dashboard.value = data
  } catch (error) {
    dashboard.value = null

    errorMessage.value = isAxiosError(error)
      ? error.response?.data?.message
        || '대시보드를 불러오지 못했습니다.'
      : '대시보드를 불러오지 못했습니다.'
  } finally {
    loading.value = false
  }
}

onMounted(fetchDashboard)
</script>

<template>
  <section class="dashboard">

    <div class="section-header">
      <div>
        <span class="eyebrow">
          MODULE 01 / SYSTEM OVERVIEW
        </span>

        <h1>DASHBOARD.</h1>

        <p>서비스 운영 현황 및 통계</p>
      </div>

      <button
        class="refresh-button"
        type="button"
        :disabled="loading"
        @click="fetchDashboard"
      >
        {{ loading ? 'LOADING...' : 'REFRESH ↻' }}
      </button>
    </div>

    <div v-if="loading" class="state-panel">
      RETRIEVING SYSTEM DATA...
    </div>

    <div
      v-else-if="errorMessage"
      class="state-panel error"
      role="alert"
    >
      {{ errorMessage }}

      <button type="button" @click="fetchDashboard">
        RETRY ↗
      </button>
    </div>

    <template v-else-if="dashboard">

      <div class="metric-grid">

        <article
          v-for="(metric, index) in metrics"
          :key="metric.label"
          class="metric-card"
        >
          <div class="metric-top">
            <span>{{ metric.label }}</span>
            <span>0{{ index + 1 }}</span>
          </div>

          <strong>{{ metric.value }}</strong>

          <span class="metric-description">
            {{ metric.description }}
          </span>
        </article>

      </div>

      <section class="chart-panel">

        <div class="panel-header">
          <div>
            <span class="eyebrow">
              01 / PERFORMANCE ANALYSIS
            </span>

            <h2>LAST 7 DAYS.</h2>
          </div>

          <div class="chart-switch">

            <button
              type="button"
              :class="{ active: chartMode === 'sales' }"
              @click="chartMode = 'sales'"
            >
              SALES
            </button>

            <button
              type="button"
              :class="{ active: chartMode === 'orders' }"
              @click="chartMode = 'orders'"
            >
              ORDERS
            </button>

          </div>
        </div>

        <div class="chart">

          <div
            v-for="day in dashboard.dailySales"
            :key="day.date"
            class="chart-column"
          >
            <div class="bar-track">

              <div
                class="chart-bar"
                :style="{ height: barHeight(day) }"
                :title="`${day.date}: ${chartValue(day)}`"
              ></div>

            </div>

            <span class="chart-date">
              {{ day.date.slice(5).replace('-', '/') }}
            </span>

            <span class="chart-value">
              {{ chartValue(day) }}
            </span>
          </div>

        </div>

      </section>

      <section class="ai-panel">

        <div>
          <span class="eyebrow">
            02 / AI SYSTEM
          </span>

          <h2>CHAT FAILURE RATE.</h2>

          <p>최근 7일 챗봇 응답 실패율</p>
        </div>

        <div class="ai-value">
          {{
            dashboard.chatFailRate === null
              ? 'N/A'
              : dashboard.chatFailRate.toFixed(2)
          }}
        </div>

      </section>

      <section class="stock-panel">

        <div class="panel-header">
          <div>
            <span class="eyebrow">
              03 / INVENTORY MONITOR
            </span>

            <h2>LOW STOCK.</h2>
          </div>

          <span class="stock-count">
            {{ dashboard.lowStock.length }} ITEMS
          </span>
        </div>

        <div
          v-if="!dashboard.lowStock.length"
          class="empty-stock"
        >
          NO LOW STOCK ITEMS.

          <p>재고 부족 상품이 없습니다.</p>
        </div>

        <div v-else class="table-wrapper">

          <table>
            <thead>
              <tr>
                <th>PRODUCT ID</th>
                <th>PRODUCT</th>
                <th>COLOR</th>
                <th>SIZE</th>
                <th>STOCK</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="(item, index) in dashboard.lowStock"
                :key="`${item.productId}-${index}`"
              >
                <td>
                  #{{ String(item.productId).padStart(4, '0') }}
                </td>

                <td>{{ item.productName }}</td>
                <td>{{ item.color }}</td>
                <td>{{ item.size }}</td>

                <td class="stock-number">
                  {{ String(item.stock).padStart(2, '0') }}
                </td>
              </tr>
            </tbody>
          </table>

        </div>

      </section>

    </template>

  </section>
</template>

<style scoped>
.dashboard {
  color: #15171A;
  min-width: 0;
}

.section-header,
.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.section-header {
  margin-bottom: 32px;
}

.eyebrow {
  font-size: 10px;
  letter-spacing: 1.2px;
  color: #626871;
}

h1 {
  margin: 12px 0 8px;
  font-size: clamp(30px, 4vw, 48px);
  font-weight: 400;
  letter-spacing: -2px;
  line-height: 1.1;
}

h2 {
  margin: 10px 0;
  font-size: 23px;
  font-weight: 400;
  letter-spacing: -0.7px;
}

p {
  margin: 0;
  font-size: 12px;
  color: #626871;
}

button {
  border: 1px solid #A9ADB4;
  border-radius: 0;
  background: transparent;
  color: #15171A;
  padding: 12px 16px;
  font-size: 10px;
  cursor: pointer;
}

button:hover {
  background: #DFE3E8;
}

button:disabled {
  opacity: .5;
  cursor: not-allowed;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 150px;
  padding: 20px;
  background: #DFE3E8;
  border: 1px solid #A9ADB4;
}

.metric-top {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-size: 10px;
  letter-spacing: .6px;
}

.metric-card strong {
  margin: 24px 0 12px;
  font-size: clamp(20px, 2.5vw, 34px);
  font-weight: 400;
  letter-spacing: -1px;
  overflow-wrap: anywhere;
}

.metric-description {
  font-size: 11px;
  color: #626871;
}

.chart-panel,
.stock-panel {
  margin-top: 20px;
  padding: 26px;
  border: 1px solid #A9ADB4;
  background: #F4F5F7;
}

.chart-switch {
  display: flex;
}

.chart-switch button + button {
  border-left: 0;
}

.chart-switch .active {
  background: #181B20;
  color: #F4F5F7;
}

.chart {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
  margin-top: 28px;
}

.chart-column {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 0;
}

.bar-track {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  width: 100%;
  height: 200px;
  background: repeating-linear-gradient(
    to top,
    transparent 0,
    transparent 39px,
    #DFE3E8 39px,
    #DFE3E8 40px
  );
  border-bottom: 1px solid #A9ADB4;
}

.chart-bar {
  width: 52%;
  background: #A9ADB4;
  transition: height .4s ease;
}

.chart-column:last-child .chart-bar {
  background: #181B20;
}

.chart-date {
  margin-top: 12px;
  font-size: 10px;
}

.chart-value {
  margin-top: 6px;
  font-size: 10px;
  color: #626871;
  overflow-wrap: anywhere;
  text-align: center;
}

.ai-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-top: 20px;
  padding: 26px;
  background: #181B20;
  color: #F4F5F7;
}

.ai-panel .eyebrow,
.ai-panel p {
  color: #A9ADB4;
}

.ai-value {
  font-size: 40px;
  font-weight: 400;
}

.stock-count {
  font-size: 10px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 20px;
  text-align: left;
  white-space: nowrap;
}

th,
td {
  padding: 16px 12px;
  border-bottom: 1px solid #A9ADB4;
}

th {
  font-size: 10px;
  font-weight: 400;
  background: #DFE3E8;
}

td {
  font-size: 12px;
}

.stock-number {
  font-size: 18px;
  font-weight: 500;
}

.empty-stock,
.state-panel {
  padding: 50px 20px;
  text-align: center;
  font-size: 12px;
  border: 1px solid #A9ADB4;
}

.empty-stock {
  margin-top: 20px;
}

.empty-stock p {
  margin-top: 12px;
}

.state-panel button {
  display: block;
  margin: 20px auto 0;
}

.error {
  color: #B32626;
}

@media (max-width: 900px) {
  .metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .metric-card {
    padding: 14px;
    min-height: 120px;
  }

  .chart-panel,
  .stock-panel,
  .ai-panel {
    padding: 16px;
  }

  .chart {
    gap: 4px;
  }

  .bar-track {
    height: 130px;
  }

  .chart-value {
    font-size: 9px;
  }

  .panel-header {
    flex-wrap: wrap;
  }

  .ai-value {
    font-size: 28px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .chart-bar {
    transition: none;
  }
}
</style>

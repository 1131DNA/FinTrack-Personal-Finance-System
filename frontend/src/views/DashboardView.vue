<template>
  <div class="page-container" v-loading="loading">
    <div class="page-header">
      <div>
        <div class="page-title">仪表盘</div>
        <div class="page-subtitle">欢迎回来,{{ displayName }} · 这里是你的财务概览</div>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="12" :md="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:#e8f3ff;color:#409eff"><el-icon :size="22"><Wallet /></el-icon></div>
          <div>
            <div class="stat-label">总资产(元)</div>
            <div class="stat-value">{{ data.total_assets }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:#e7f9ec;color:#67c23a"><el-icon :size="22"><Top /></el-icon></div>
          <div>
            <div class="stat-label">本月收入(元)</div>
            <div class="stat-value" style="color:#67c23a">{{ data.month_income }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:#fdeeee;color:#f56c6c"><el-icon :size="22"><Bottom /></el-icon></div>
          <div>
            <div class="stat-label">本月支出(元)</div>
            <div class="stat-value" style="color:#f56c6c">{{ data.month_expense }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:#fdf3e7;color:#e6a23c"><el-icon :size="22"><Coin /></el-icon></div>
          <div>
            <div class="stat-label">本月结余(元)</div>
            <div class="stat-value" style="color:#e6a23c">{{ data.month_balance }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 预算进度 -->
    <div class="card-container" v-if="data.budget">
      <div class="card-title">
        本月预算
        <span v-if="data.budget.over" class="over-tag">已超支</span>
        <span v-else class="ok-tag">剩余 ¥{{ data.budget.remaining }}</span>
      </div>
      <el-progress
        :percentage="Math.min(Math.round(data.budget.ratio * 100), 100)"
        :status="data.budget.over ? 'exception' : undefined"
        :stroke-width="14"
      />
      <div class="budget-nums">
        已用 ¥{{ data.budget.spent }} / 预算 ¥{{ data.budget.total }}
      </div>
    </div>

    <el-row :gutter="16" class="chart-row">
      <!-- 收支趋势 -->
      <el-col :xs="24" :md="14">
        <div class="card-container">
          <div class="card-title">近 6 个月收支趋势</div>
          <div ref="trendRef" class="chart"></div>
        </div>
      </el-col>
      <!-- 支出占比 -->
      <el-col :xs="24" :md="10">
        <div class="card-container">
          <div class="card-title">本月支出类别占比</div>
          <div v-if="pieEmpty" class="chart-empty">
            <el-empty description="本月暂无支出数据" :image-size="70" />
          </div>
          <div v-else ref="pieRef" class="chart"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 最近交易 -->
    <div class="card-container">
      <div class="card-title">
        最近交易
        <el-button link type="primary" @click="$router.push('/transactions')">查看全部</el-button>
      </div>
      <el-table :data="data.recent_transactions" v-if="data.recent_transactions.length">
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="typeTag(row.type)" size="small">{{ row.type_display }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="account_name" label="账户" width="120" />
        <el-table-column prop="note" label="备注" show-overflow-tooltip />
        <el-table-column prop="transacted_at" label="时间" width="170" />
        <el-table-column label="金额" width="130" align="right">
          <template #default="{ row }">
            <span :class="row.type === 'expense' ? 'amount-expense' : row.type === 'income' ? 'amount-income' : ''">
              {{ row.type === 'income' ? '+' : row.type === 'expense' ? '-' : '' }}{{ row.amount }}
            </span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-else description="还没有交易记录,去记一笔吧" :image-size="80" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import * as echarts from 'echarts'
import { useAuthStore } from '../stores/auth'
import { analyticsApi } from '../api'

const auth = useAuthStore()
const loading = ref(true)
const data = ref({ recent_transactions: [], budget: null })
const displayName = computed(() => auth.user?.nickname || auth.user?.username || '')
const trendRef = ref()
const pieRef = ref()
const pieEmpty = ref(true)
let trendChart = null
let pieChart = null

function typeTag(type) {
  return { income: 'success', expense: 'danger', transfer: 'info' }[type]
}

function renderTrend(months) {
  trendChart = echarts.init(trendRef.value)
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['收入', '支出'] },
    grid: { left: 50, right: 20, top: 40, bottom: 30 },
    xAxis: { type: 'category', data: months.map((m) => m.month.slice(5) + '月') },
    yAxis: { type: 'value' },
    series: [
      { name: '收入', type: 'bar', data: months.map((m) => m.income), itemStyle: { color: '#67c23a', borderRadius: [4, 4, 0, 0] } },
      { name: '支出', type: 'bar', data: months.map((m) => m.expense), itemStyle: { color: '#f56c6c', borderRadius: [4, 4, 0, 0] } },
    ],
  })
}

function renderPie(pieData) {
  pieChart = echarts.init(pieRef.value)
  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: ¥{c} ({d}%)' },
    legend: { bottom: 0, type: 'scroll' },
    series: [
      {
        type: 'pie',
        radius: ['42%', '68%'],
        center: ['50%', '45%'],
        data: pieData,
        label: { formatter: '{b}\n{d}%' },
      },
    ],
  })
}

function resize() {
  trendChart?.resize()
  pieChart?.resize()
}

onMounted(async () => {
  try {
    const [dash, trend, pie] = await Promise.all([
      analyticsApi.dashboard(),
      analyticsApi.trend(6),
      analyticsApi.categoryPie(),
    ])
    data.value = dash
    renderTrend(trend.months)
    pieEmpty.value = pie.data.length === 0
    if (!pieEmpty.value) renderPie(pie.data)
  } finally {
    loading.value = false
  }
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  trendChart?.dispose()
  pieChart?.dispose()
})
</script>

<style scoped>
.stat-row {
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.06);
  margin-bottom: 12px;
}
.stat-icon {
  width: 46px;
  height: 46px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.stat-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
}
.card-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.card-title .el-button {
  margin-left: auto;
}
.over-tag {
  color: #f56c6c;
  font-size: 12px;
  background: #fdeeee;
  padding: 2px 8px;
  border-radius: 10px;
}
.ok-tag {
  color: #67c23a;
  font-size: 12px;
  background: #e7f9ec;
  padding: 2px 8px;
  border-radius: 10px;
}
.budget-nums {
  margin-top: 8px;
  font-size: 13px;
  color: #909399;
}
.chart-row {
  margin-top: 16px;
}
.chart-row .card-container {
  margin-bottom: 16px;
}
.chart {
  height: 300px;
}
.chart-empty {
  height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>

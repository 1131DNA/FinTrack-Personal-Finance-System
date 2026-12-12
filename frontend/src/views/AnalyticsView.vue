<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">消费分析</div>
        <div class="page-subtitle">多维度了解你的消费习惯(转账不计入统计)</div>
      </div>
      <el-date-picker
        v-model="selectedMonth"
        type="month"
        placeholder="选择月份"
        value-format="YYYY-MM"
        clearable
        @change="loadMonthRelated"
      />
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :md="14">
        <div class="card-container chart-card">
          <div class="card-title">月度收入支出趋势</div>
          <div ref="trendRef" class="chart"></div>
        </div>
      </el-col>
      <el-col :xs="24" :md="10">
        <div class="card-container chart-card">
          <div class="card-title">{{ selectedMonth ? selectedMonth + ' ' : '' }}支出类别占比</div>
          <div ref="pieRef" class="chart"></div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <div class="card-container chart-card">
          <div class="card-title">每月消费对比</div>
          <div ref="compareRef" class="chart"></div>
        </div>
      </el-col>
      <el-col :xs="24" :md="12">
        <div class="card-container chart-card">
          <div class="card-title">账户余额分布</div>
          <div ref="accountRef" class="chart"></div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <div class="card-container chart-card">
          <div class="card-title">{{ selectedMonth ? selectedMonth + ' ' : '' }}消费类别排行</div>
          <div ref="rankRef" class="chart"></div>
        </div>
      </el-col>
      <el-col :xs="24" :md="12">
        <div class="card-container chart-card">
          <div class="card-title">收支结余趋势</div>
          <div ref="balanceRef" class="chart"></div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { analyticsApi } from '../api'

const selectedMonth = ref('')
const charts = {}

const trendRef = ref()
const pieRef = ref()
const compareRef = ref()
const accountRef = ref()
const rankRef = ref()
const balanceRef = ref()

const chartRefs = { trend: trendRef, pie: pieRef, compare: compareRef, account: accountRef, rank: rankRef, balance: balanceRef }

function getChart(key) {
  if (!charts[key]) charts[key] = echarts.init(chartRefs[key].value)
  return charts[key]
}

async function loadMonthRelated() {
  const params = selectedMonth.value ? { month: selectedMonth.value } : {}
  const [pie, ranking] = await Promise.all([
    analyticsApi.categoryPie(params),
    analyticsApi.categoryRanking(params),
  ])
  getChart('pie').setOption(
    {
      tooltip: { trigger: 'item', formatter: '{b}: ¥{c} ({d}%)' },
      legend: { bottom: 0, type: 'scroll' },
      series: [{
        type: 'pie', radius: ['40%', '66%'], center: ['50%', '44%'],
        data: pie.data,
        label: { formatter: '{b}\n{d}%' },
      }],
    },
    true,
  )
  getChart('rank').setOption(
    {
      tooltip: { trigger: 'axis', formatter: '{b}: ¥{c}' },
      grid: { left: 90, right: 40, top: 20, bottom: 30 },
      xAxis: { type: 'value' },
      yAxis: { type: 'category', data: ranking.data.map((d) => d.name).reverse() },
      series: [{
        type: 'bar', data: ranking.data.map((d) => d.total).reverse(),
        itemStyle: { color: '#409eff', borderRadius: [0, 4, 4, 0] },
        barMaxWidth: 18,
      }],
    },
    true,
  )
}

async function loadStatic() {
  const [trend, compare, account, balance] = await Promise.all([
    analyticsApi.trend(6),
    analyticsApi.monthlyCompare(6),
    analyticsApi.accountDistribution(),
    analyticsApi.balanceTrend(6),
  ])
  getChart('trend').setOption(
    {
      tooltip: { trigger: 'axis' },
      legend: { data: ['收入', '支出'] },
      grid: { left: 50, right: 20, top: 40, bottom: 30 },
      xAxis: { type: 'category', data: trend.months.map((m) => m.month.slice(5) + '月') },
      yAxis: { type: 'value' },
      series: [
        { name: '收入', type: 'line', smooth: true, data: trend.months.map((m) => m.income), itemStyle: { color: '#67c23a' }, areaStyle: { opacity: 0.08 } },
        { name: '支出', type: 'line', smooth: true, data: trend.months.map((m) => m.expense), itemStyle: { color: '#f56c6c' }, areaStyle: { opacity: 0.08 } },
      ],
    },
    true,
  )
  getChart('compare').setOption(
    {
      tooltip: { trigger: 'axis', formatter: '{b}: ¥{c}' },
      grid: { left: 50, right: 20, top: 20, bottom: 30 },
      xAxis: { type: 'category', data: compare.data.map((d) => d.month.slice(5) + '月') },
      yAxis: { type: 'value' },
      series: [{
        type: 'bar', data: compare.data.map((d) => d.total),
        itemStyle: { color: '#e6a23c', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 32,
      }],
    },
    true,
  )
  getChart('account').setOption(
    {
      tooltip: { trigger: 'item', formatter: '{b}: ¥{c}' },
      legend: { bottom: 0, type: 'scroll' },
      series: [{
        type: 'pie', radius: ['40%', '66%'], center: ['50%', '44%'],
        data: account.data,
        label: { formatter: '{b}\n¥{c}' },
      }],
    },
    true,
  )
  getChart('balance').setOption(
    {
      tooltip: { trigger: 'axis', formatter: '{b}: 结余 ¥{c}' },
      grid: { left: 60, right: 20, top: 20, bottom: 30 },
      xAxis: { type: 'category', data: balance.data.map((d) => d.month.slice(5) + '月') },
      yAxis: { type: 'value' },
      series: [{
        type: 'line', smooth: true, data: balance.data.map((d) => d.balance),
        itemStyle: { color: '#409eff' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64,158,255,0.25)' },
            { offset: 1, color: 'rgba(64,158,255,0.02)' },
          ]),
        },
      }],
    },
    true,
  )
}

function resize() {
  Object.values(charts).forEach((c) => c.resize())
}

onMounted(async () => {
  await Promise.all([loadMonthRelated(), loadStatic()])
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  Object.values(charts).forEach((c) => c.dispose())
})
</script>

<style scoped>
.chart-card {
  margin-bottom: 16px;
}
.card-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
}
.chart {
  height: 300px;
}
</style>

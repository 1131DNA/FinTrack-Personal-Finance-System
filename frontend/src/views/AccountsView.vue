<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">账户管理</div>
        <div class="page-subtitle">管理你的资金账户,余额随交易自动更新</div>
      </div>
      <div>
        <el-button @click="checkBalance" :loading="checking">
          <el-icon><CircleCheck /></el-icon>余额校验
        </el-button>
        <el-button type="primary" @click="openDialog()">
          <el-icon><Plus /></el-icon>新建账户
        </el-button>
      </div>
    </div>

    <!-- 账户卡片 -->
    <el-row :gutter="16">
      <el-col :xs="24" :sm="12" :md="8" :lg="6" v-for="acc in accounts" :key="acc.id">
        <div class="account-card">
          <div class="account-top">
            <div class="account-icon" :style="{ background: typeColor(acc.type).bg, color: typeColor(acc.type).fg }">
              <el-icon :size="22"><component :is="typeIcon(acc.type)" /></el-icon>
            </div>
            <div class="account-info">
              <div class="account-name">{{ acc.name }}</div>
              <div class="account-type">{{ acc.type_display }}</div>
            </div>
            <el-dropdown @command="(cmd) => handleCommand(cmd, acc)">
              <el-icon class="more-btn"><MoreFilled /></el-icon>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="edit">编辑</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <div class="account-balance">¥{{ acc.balance }}</div>
          <div class="account-meta">
            <span>初始 ¥{{ acc.initial_balance }}</span>
            <span v-if="acc.note" class="text-secondary">{{ acc.note }}</span>
          </div>
        </div>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8" :lg="6" v-if="!accounts.length && !loading">
        <el-empty description="还没有账户,点击右上角新建" :image-size="90" />
      </el-col>
    </el-row>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="editing ? '编辑账户' : '新建账户'" width="460px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="账户名称" prop="name">
          <el-input v-model="form.name" placeholder="如:微信钱包" maxlength="50" />
        </el-form-item>
        <el-form-item label="账户类型" prop="type">
          <el-select v-model="form.type" style="width: 100%">
            <el-option v-for="(label, value) in typeLabels" :key="value" :label="label" :value="value" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始余额" prop="initial_balance">
          <el-input-number v-model="form.initial_balance" :min="0" :precision="2" :step="100" style="width: 100%" :disabled="editing && hasTransactions(editing)" />
          <div v-if="editing && hasTransactions(editing)" class="form-tip">该账户已有交易流水,不能修改初始余额</div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.note" placeholder="选填" maxlength="200" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { accountApi } from '../api'

const accounts = ref([])
const loading = ref(true)
const dialogVisible = ref(false)
const saving = ref(false)
const checking = ref(false)
const editing = ref(null)
const formRef = ref()

const typeLabels = { cash: '现金', wechat: '微信', alipay: '支付宝', bank_card: '银行卡', other: '其他' }
const typeIcons = { cash: 'Money', wechat: 'ChatDotRound', alipay: 'CreditCard', bank_card: 'CreditCard', other: 'Wallet' }

function typeIcon(type) {
  return typeIcons[type] || 'Wallet'
}
function typeColor(type) {
  const colors = {
    cash: { bg: '#e8f3ff', fg: '#409eff' },
    wechat: { bg: '#e7f9ec', fg: '#67c23a' },
    alipay: { bg: '#e7f4fd', fg: '#2c9de6' },
    bank_card: { bg: '#fdf3e7', fg: '#e6a23c' },
    other: { bg: '#f4f4f5', fg: '#909399' },
  }
  return colors[type] || colors.other
}

const form = reactive({ name: '', type: 'wechat', initial_balance: 0, note: '' })
const rules = {
  name: [{ required: true, message: '请输入账户名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择账户类型', trigger: 'change' }],
}

function hasTransactions(acc) {
  // 后端会在有流水时拒绝修改初始余额,这里仅做提示
  return false
}

async function load() {
  loading.value = true
  try {
    accounts.value = await accountApi.list()
  } finally {
    loading.value = false
  }
}

function openDialog(acc = null) {
  editing.value = acc
  if (acc) {
    Object.assign(form, { name: acc.name, type: acc.type, initial_balance: Number(acc.initial_balance), note: acc.note })
  } else {
    Object.assign(form, { name: '', type: 'wechat', initial_balance: 0, note: '' })
  }
  dialogVisible.value = true
}

async function save() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = { name: form.name, type: form.type, initial_balance: String(form.initial_balance), note: form.note }
    if (editing.value) {
      await accountApi.update(editing.value.id, payload)
      ElMessage.success('账户已更新')
    } else {
      await accountApi.create(payload)
      ElMessage.success('账户已创建')
    }
    dialogVisible.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function handleCommand(cmd, acc) {
  if (cmd === 'edit') {
    openDialog(acc)
  } else if (cmd === 'delete') {
    await ElMessageBox.confirm(
      `删除账户「${acc.name}」后,其下所有交易记录将一并删除,且无法恢复。确定删除?`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', confirmButtonClass: 'el-button--danger' },
    )
    await accountApi.remove(acc.id)
    ElMessage.success('账户已删除')
    await load()
  }
}

async function checkBalance() {
  checking.value = true
  try {
    const result = await accountApi.checkBalance()
    if (result.drift_count === 0) {
      ElMessage.success('所有账户余额与交易流水一致')
    } else {
      await ElMessageBox.confirm(
        `发现 ${result.drift_count} 个账户余额不一致,是否自动重算修复?`,
        '余额校验',
        { type: 'warning', confirmButtonText: '自动修复' },
      )
      await accountApi.recalculate()
      ElMessage.success('余额已重算修复')
      await load()
    }
  } catch {
    // 拦截器已提示
  } finally {
    checking.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.account-card {
  background: #fff;
  border-radius: 8px;
  padding: 18px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.06);
  margin-bottom: 16px;
  transition: box-shadow 0.2s;
}
.account-card:hover {
  box-shadow: 0 4px 14px rgba(0, 21, 41, 0.12);
}
.account-top {
  display: flex;
  align-items: center;
  gap: 10px;
}
.account-icon {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.account-info {
  flex: 1;
  min-width: 0;
}
.account-name {
  font-size: 15px;
  font-weight: 600;
}
.account-type {
  font-size: 12px;
  color: #909399;
}
.more-btn {
  cursor: pointer;
  color: #909399;
}
.account-balance {
  font-size: 26px;
  font-weight: 700;
  margin: 14px 0 6px;
}
.account-meta {
  font-size: 12px;
  color: #909399;
  display: flex;
  justify-content: space-between;
}
.form-tip {
  font-size: 12px;
  color: #e6a23c;
  line-height: 1.4;
  width: 100%;
}
</style>

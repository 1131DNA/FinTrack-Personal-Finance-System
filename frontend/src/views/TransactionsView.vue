<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">交易记录</div>
        <div class="page-subtitle">管理你的每一笔收支,转账不会计入收支统计</div>
      </div>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>记一笔
      </el-button>
    </div>

    <!-- 筛选工具栏 -->
    <div class="card-container toolbar-card">
      <div class="toolbar">
        <el-radio-group v-model="filters.type" @change="search">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="income">收入</el-radio-button>
          <el-radio-button value="expense">支出</el-radio-button>
          <el-radio-button value="transfer">转账</el-radio-button>
        </el-radio-group>
        <el-select v-model="filters.account" placeholder="全部账户" clearable style="width: 130px" @change="search">
          <el-option v-for="a in accounts" :key="a.id" :label="a.name" :value="a.id" />
        </el-select>
        <el-select v-model="filters.category" placeholder="全部分类" clearable style="width: 130px" @change="search">
          <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          style="width: 240px"
          @change="search"
        />
        <el-input v-model="filters.search" placeholder="搜索备注/分类/账户" clearable style="width: 200px" @keyup.enter="search" @clear="search">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>
    </div>

    <!-- 表格 -->
    <div class="card-container">
      <el-table :data="rows" v-loading="loading">
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="typeTag(row.type)" size="small">{{ row.type_display }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="130" align="right">
          <template #default="{ row }">
            <span :class="row.type === 'expense' ? 'amount-expense' : row.type === 'income' ? 'amount-income' : ''">
              {{ row.type === 'income' ? '+' : row.type === 'expense' ? '-' : '' }}{{ row.amount }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="分类" width="110">
          <template #default="{ row }">
            <span v-if="row.category_name">{{ row.category_name }}</span>
            <span v-else class="text-secondary">—</span>
          </template>
        </el-table-column>
        <el-table-column label="账户" min-width="140">
          <template #default="{ row }">
            {{ row.account_name }}
            <el-tag v-if="row.type === 'transfer'" size="small" type="info" effect="plain">
              转至 {{ row.transfer_to_account_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="note" label="备注" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ row.note || '—' }}</template>
        </el-table-column>
        <el-table-column prop="transacted_at" label="交易时间" width="165" />
        <el-table-column label="来源" width="80" align="center">
          <template #default="{ row }">
            <el-tooltip v-if="row.source === 'import'" content="账单导入" placement="top">
              <el-icon color="#909399"><Upload /></el-icon>
            </el-tooltip>
            <span v-else class="text-secondary">手动</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          :page-size="20"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="load"
        />
      </div>
    </div>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="editing ? '编辑交易' : '记一笔'" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="交易类型" prop="type">
          <el-radio-group v-model="form.type" @change="onTypeChange">
            <el-radio-button value="expense">支出</el-radio-button>
            <el-radio-button value="income">收入</el-radio-button>
            <el-radio-button value="transfer">转账</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="金额" prop="amount">
          <el-input-number v-model="form.amount" :min="0.01" :precision="2" :step="10" style="width: 100%" />
        </el-form-item>
        <template v-if="form.type !== 'transfer'">
          <el-form-item label="分类" prop="category">
            <el-select v-model="form.category" style="width: 100%" placeholder="选择分类">
              <el-option
                v-for="c in filteredCategories"
                :key="c.id"
                :label="c.name"
                :value="c.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="账户" prop="account">
            <el-select v-model="form.account" style="width: 100%" placeholder="选择账户">
              <el-option v-for="a in accounts" :key="a.id" :label="`${a.name}(¥${a.balance})`" :value="a.id" />
            </el-select>
          </el-form-item>
        </template>
        <template v-else>
          <el-form-item label="转出账户" prop="account">
            <el-select v-model="form.account" style="width: 100%" placeholder="选择转出账户">
              <el-option v-for="a in accounts" :key="a.id" :label="`${a.name}(¥${a.balance})`" :value="a.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="转入账户" prop="transfer_to_account">
            <el-select v-model="form.transfer_to_account" style="width: 100%" placeholder="选择转入账户">
              <el-option v-for="a in accounts.filter((x) => x.id !== form.account)" :key="a.id" :label="`${a.name}(¥${a.balance})`" :value="a.id" />
            </el-select>
          </el-form-item>
        </template>
        <el-form-item label="交易时间" prop="transacted_at">
          <el-date-picker v-model="form.transacted_at" type="datetime" placeholder="选择时间" style="width: 100%" value-format="YYYY-MM-DD HH:mm:ss" />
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
import { accountApi, categoryApi, transactionApi } from '../api'

const loading = ref(false)
const rows = ref([])
const accounts = ref([])
const categories = ref([])
const total = ref(0)
const page = ref(1)
const dateRange = ref(null)
const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()

const filters = reactive({ type: '', account: null, category: null, search: '' })

const form = reactive({
  type: 'expense', amount: null, account: null, category: null,
  transfer_to_account: null, transacted_at: '', note: '',
})

const rules = {
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  amount: [{ required: true, message: '请输入金额', trigger: 'blur' }],
  account: [{ required: true, message: '请选择账户', trigger: 'change' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  transfer_to_account: [{ required: true, message: '请选择转入账户', trigger: 'change' }],
  transacted_at: [{ required: true, message: '请选择交易时间', trigger: 'change' }],
}

const filteredCategories = computed(() =>
  categories.value.filter((c) => c.kind === form.type),
)

function typeTag(type) {
  return { income: 'success', expense: 'danger', transfer: 'info' }[type]
}

function onTypeChange() {
  form.category = null
}

async function load() {
  loading.value = true
  try {
    const params = { page: page.value, type: filters.type || undefined }
    if (filters.account) params.account = filters.account
    if (filters.category) params.category = filters.category
    if (filters.search) params.search = filters.search
    if (dateRange.value?.length === 2) {
      params.date_from = `${dateRange.value[0]} 00:00:00`
      params.date_to = `${dateRange.value[1]} 23:59:59`
    }
    const data = await transactionApi.list(params)
    rows.value = data.results
    total.value = data.count
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.type = ''
  filters.account = null
  filters.category = null
  filters.search = ''
  dateRange.value = null
  search()
}

function openDialog(tx = null) {
  editing.value = tx
  if (tx) {
    Object.assign(form, {
      type: tx.type,
      amount: Number(tx.amount),
      account: tx.account,
      category: tx.category,
      transfer_to_account: tx.transfer_to_account,
      transacted_at: tx.transacted_at,
      note: tx.note,
    })
  } else {
    Object.assign(form, {
      type: 'expense', amount: null, account: null, category: null,
      transfer_to_account: null, transacted_at: nowStr(), note: '',
    })
  }
  dialogVisible.value = true
}

function nowStr() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

async function save() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = {
      type: form.type,
      amount: String(form.amount),
      account: form.account,
      transacted_at: form.transacted_at,
      note: form.note,
    }
    if (form.type === 'transfer') {
      payload.transfer_to_account = form.transfer_to_account
    } else {
      payload.category = form.category
    }
    if (editing.value) {
      await transactionApi.update(editing.value.id, payload)
      ElMessage.success('交易已更新')
    } else {
      await transactionApi.create(payload)
      ElMessage.success('交易已保存')
    }
    dialogVisible.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function remove(tx) {
  await ElMessageBox.confirm(
    `删除这笔${tx.type_display}(¥${tx.amount})后,账户余额将自动回退。确定删除?`,
    '删除确认',
    { type: 'warning', confirmButtonText: '删除', confirmButtonClass: 'el-button--danger' },
  )
  await transactionApi.remove(tx.id)
  ElMessage.success('交易已删除')
  await load()
}

onMounted(async () => {
  const [accs, cats] = await Promise.all([accountApi.list(), categoryApi.list()])
  accounts.value = accs
  categories.value = cats
  await load()
})
</script>

<style scoped>
.toolbar-card {
  padding: 14px 20px;
  margin-bottom: 16px;
}
.toolbar {
  margin-bottom: 0;
}
.pager {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}
</style>

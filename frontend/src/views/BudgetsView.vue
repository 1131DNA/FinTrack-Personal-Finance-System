<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">预算管理</div>
        <div class="page-subtitle">设定月度预算,控制每一笔开销</div>
      </div>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>新建预算
      </el-button>
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12" v-for="b in budgets" :key="b.id">
        <div class="card-container budget-card" v-loading="progressLoading[b.id]">
          <div class="budget-head">
            <div>
              <span class="budget-month">{{ b.month }}</span>
              <el-tag v-if="progress[b.id]?.total_over" type="danger" size="small" effect="dark">超支</el-tag>
              <el-tag v-else type="success" size="small" effect="plain">正常</el-tag>
            </div>
            <el-dropdown @command="(cmd) => handleCommand(cmd, b)">
              <el-icon class="more-btn"><MoreFilled /></el-icon>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="edit">编辑</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>

          <template v-if="progress[b.id]">
            <div class="total-line">
              <span>总预算 ¥{{ progress[b.id].total_budget }}</span>
              <span class="text-secondary">已用 ¥{{ progress[b.id].total_spent }}</span>
              <span :class="progress[b.id].total_over ? 'over' : 'ok'">
                {{ progress[b.id].total_over ? '超出 ¥' + Math.abs(progress[b.id].total_remaining) : '剩余 ¥' + progress[b.id].total_remaining }}
              </span>
            </div>
            <el-progress
              :percentage="Math.min(Math.round(progress[b.id].total_ratio * 100), 100)"
              :status="progress[b.id].total_over ? 'exception' : undefined"
              :stroke-width="12"
            />

            <div class="detail-title">分类预算明细</div>
            <div v-for="d in progress[b.id].details" :key="d.id" class="detail-row">
              <div class="detail-name">
                <el-icon :size="14" style="margin-right: 4px"><component :is="d.category_icon || 'MoreFilled'" /></el-icon>
                {{ d.category_name }}
                <el-tag v-if="d.over" type="danger" size="small">超支</el-tag>
              </div>
              <el-progress
                :percentage="Math.min(Math.round(d.ratio * 100), 100)"
                :status="d.over ? 'exception' : undefined"
                :stroke-width="8"
                class="detail-progress"
              />
              <div class="detail-nums">¥{{ d.spent }} / ¥{{ d.budget_amount }}</div>
            </div>
          </template>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="!budgets.length && !loading" description="还没有预算,点击右上角为当月设定预算" :image-size="90" />

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="editing ? '编辑预算' : '新建预算'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="预算月份" prop="month">
          <el-date-picker v-model="form.month" type="month" placeholder="选择月份" value-format="YYYY-MM" style="width: 100%" />
        </el-form-item>
        <el-form-item label="月度总预算" prop="total_amount">
          <el-input-number v-model="form.total_amount" :min="0" :precision="2" :step="100" style="width: 100%" />
        </el-form-item>
        <el-form-item label="分类预算">
          <div class="detail-editor">
            <div v-for="(d, i) in form.details" :key="i" class="detail-editor-row">
              <el-select v-model="d.category" placeholder="选择支出分类" style="flex: 1">
                <el-option v-for="c in expenseCategories" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
              <el-input-number v-model="d.amount" :min="0.01" :precision="2" :step="50" style="width: 150px" />
              <el-button link type="danger" @click="form.details.splice(i, 1)"><el-icon><Delete /></el-icon></el-button>
            </div>
            <el-button link type="primary" @click="form.details.push({ category: null, amount: 100 })">
              <el-icon><Plus /></el-icon>添加分类预算
            </el-button>
          </div>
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
import { budgetApi, categoryApi } from '../api'

const budgets = ref([])
const categories = ref([])
const progress = reactive({})
const progressLoading = reactive({})
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()

const form = reactive({ month: '', total_amount: 0, details: [] })
const rules = {
  month: [{ required: true, message: '请选择月份', trigger: 'change' }],
  total_amount: [{ required: true, message: '请输入总预算', trigger: 'blur' }],
}

const expenseCategories = computed(() => categories.value.filter((c) => c.kind === 'expense'))

async function load() {
  loading.value = true
  try {
    budgets.value = await budgetApi.list()
    for (const b of budgets.value) {
      progressLoading[b.id] = true
      budgetApi.progress(b.id)
        .then((p) => (progress[b.id] = p))
        .finally(() => (progressLoading[b.id] = false))
    }
  } finally {
    loading.value = false
  }
}

function openDialog(b = null) {
  editing.value = b
  if (b) {
    form.month = b.month
    form.total_amount = Number(b.total_amount)
    form.details = b.details.map((d) => ({ category: d.category, amount: Number(d.amount) }))
  } else {
    const now = new Date()
    form.month = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
    form.total_amount = 1000
    form.details = []
  }
  dialogVisible.value = true
}

async function save() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = {
      month: form.month,
      total_amount: String(form.total_amount),
      details: form.details
        .filter((d) => d.category)
        .map((d) => ({ category: d.category, amount: String(d.amount) })),
    }
    if (editing.value) {
      await budgetApi.update(editing.value.id, payload)
      ElMessage.success('预算已更新')
    } else {
      await budgetApi.create(payload)
      ElMessage.success('预算已创建')
    }
    dialogVisible.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function handleCommand(cmd, b) {
  if (cmd === 'edit') {
    openDialog(b)
  } else if (cmd === 'delete') {
    await ElMessageBox.confirm(`确定删除 ${b.month} 的预算?`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      confirmButtonClass: 'el-button--danger',
    })
    await budgetApi.remove(b.id)
    ElMessage.success('预算已删除')
    await load()
  }
}

onMounted(async () => {
  categories.value = await categoryApi.list()
  await load()
})
</script>

<style scoped>
.budget-card {
  margin-bottom: 16px;
}
.budget-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.budget-month {
  font-size: 16px;
  font-weight: 700;
  margin-right: 8px;
}
.more-btn {
  cursor: pointer;
  color: #909399;
}
.total-line {
  display: flex;
  gap: 14px;
  font-size: 13px;
  margin-bottom: 8px;
}
.over {
  color: #f56c6c;
  font-weight: 600;
}
.ok {
  color: #67c23a;
  font-weight: 600;
}
.detail-title {
  font-size: 13px;
  font-weight: 600;
  margin: 16px 0 10px;
}
.detail-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.detail-name {
  width: 120px;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
.detail-progress {
  flex: 1;
}
.detail-nums {
  width: 130px;
  font-size: 12px;
  color: #909399;
  text-align: right;
  flex-shrink: 0;
}
.detail-editor {
  width: 100%;
}
.detail-editor-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
  width: 100%;
}
</style>

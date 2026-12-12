<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">储蓄目标</div>
        <div class="page-subtitle">为梦想存钱,记录每一笔储蓄进度</div>
      </div>
      <el-button type="primary" @click="openGoalDialog()">
        <el-icon><Plus /></el-icon>新建目标
      </el-button>
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12" :lg="8" v-for="g in goals" :key="g.id">
        <div class="card-container goal-card">
          <div class="goal-head">
            <div class="goal-name">{{ g.name }}</div>
            <el-tag :type="statusTag(g.status)" size="small">{{ statusLabel(g.status) }}</el-tag>
          </div>
          <div class="goal-amounts">
            <span class="saved">¥{{ g.saved_amount }}</span>
            <span class="target">/ ¥{{ g.target_amount }}</span>
          </div>
          <el-progress
            :percentage="Math.min(Math.round(g.progress * 100), 100)"
            :status="g.status === 'completed' ? 'success' : undefined"
            :stroke-width="12"
          />
          <div class="goal-meta">
            <span v-if="g.target_date">目标日期:{{ g.target_date }}</span>
            <span v-else>未设目标日期</span>
          </div>

          <div class="records" v-if="g.records?.length">
            <div class="records-title">储蓄记录</div>
            <div v-for="r in g.records.slice(0, 5)" :key="r.id" class="record-row">
              <span class="record-date">{{ r.saved_at.slice(0, 10) }}</span>
              <span class="record-note">{{ r.note || '—' }}</span>
              <span class="record-amount">+¥{{ r.amount }}</span>
              <el-button link type="danger" size="small" @click="removeRecord(g, r)">删除</el-button>
            </div>
          </div>

          <div class="goal-actions">
            <el-button type="primary" size="small" :disabled="g.status !== 'active'" @click="openRecordDialog(g)">
              记录储蓄
            </el-button>
            <el-button size="small" @click="openGoalDialog(g)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="removeGoal(g)">删除</el-button>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="!goals.length && !loading" description="还没有储蓄目标,点击右上角创建第一个目标" :image-size="90" />

    <!-- 目标对话框 -->
    <el-dialog v-model="goalDialog" :title="editingGoal ? '编辑目标' : '新建储蓄目标'" width="440px">
      <el-form ref="goalFormRef" :model="goalForm" :rules="goalRules" label-width="90px">
        <el-form-item label="目标名称" prop="name">
          <el-input v-model="goalForm.name" placeholder="如:毕业旅行基金" maxlength="50" />
        </el-form-item>
        <el-form-item label="目标金额" prop="target_amount">
          <el-input-number v-model="goalForm.target_amount" :min="1" :precision="2" :step="500" style="width: 100%" />
        </el-form-item>
        <el-form-item label="目标日期">
          <el-date-picker v-model="goalForm.target_date" type="date" placeholder="选填" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="goalDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveGoal">保存</el-button>
      </template>
    </el-dialog>

    <!-- 储蓄记录对话框 -->
    <el-dialog v-model="recordDialog" :title="`记录储蓄 · ${recordGoal?.name}`" width="440px">
      <el-form ref="recordFormRef" :model="recordForm" :rules="recordRules" label-width="90px">
        <el-form-item label="储蓄金额" prop="amount">
          <el-input-number v-model="recordForm.amount" :min="0.01" :precision="2" :step="100" style="width: 100%" />
        </el-form-item>
        <el-form-item label="储蓄时间">
          <el-date-picker v-model="recordForm.saved_at" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.note" maxlength="200" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveRecord">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { savingsApi } from '../api'

const goals = ref([])
const loading = ref(false)
const goalDialog = ref(false)
const recordDialog = ref(false)
const saving = ref(false)
const editingGoal = ref(null)
const recordGoal = ref(null)
const goalFormRef = ref()
const recordFormRef = ref()

const goalForm = reactive({ name: '', target_amount: 1000, target_date: '' })
const goalRules = {
  name: [{ required: true, message: '请输入目标名称', trigger: 'blur' }],
  target_amount: [{ required: true, message: '请输入目标金额', trigger: 'blur' }],
}
const recordForm = reactive({ amount: 100, saved_at: '', note: '' })
const recordRules = {
  amount: [{ required: true, message: '请输入金额', trigger: 'blur' }],
}

function statusTag(s) {
  return { active: 'primary', completed: 'success', cancelled: 'info' }[s]
}
function statusLabel(s) {
  return { active: '进行中', completed: '已完成', cancelled: '已取消' }[s]
}

async function load() {
  loading.value = true
  try {
    goals.value = await savingsApi.list()
  } finally {
    loading.value = false
  }
}

function openGoalDialog(g = null) {
  editingGoal.value = g
  if (g) {
    Object.assign(goalForm, { name: g.name, target_amount: Number(g.target_amount), target_date: g.target_date || '' })
  } else {
    Object.assign(goalForm, { name: '', target_amount: 1000, target_date: '' })
  }
  goalDialog.value = true
}

async function saveGoal() {
  await goalFormRef.value.validate()
  saving.value = true
  try {
    const payload = {
      name: goalForm.name,
      target_amount: String(goalForm.target_amount),
      target_date: goalForm.target_date || null,
    }
    if (editingGoal.value) {
      await savingsApi.update(editingGoal.value.id, payload)
      ElMessage.success('目标已更新')
    } else {
      await savingsApi.create(payload)
      ElMessage.success('目标已创建')
    }
    goalDialog.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function removeGoal(g) {
  await ElMessageBox.confirm(
    `删除目标「${g.name}」后,其储蓄记录将一并删除。确定删除?`,
    '删除确认',
    { type: 'warning', confirmButtonText: '删除', confirmButtonClass: 'el-button--danger' },
  )
  await savingsApi.remove(g.id)
  ElMessage.success('目标已删除')
  await load()
}

function openRecordDialog(g) {
  recordGoal.value = g
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  recordForm.saved_at = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
  recordForm.amount = 100
  recordForm.note = ''
  recordDialog.value = true
}

async function saveRecord() {
  await recordFormRef.value.validate()
  saving.value = true
  try {
    await savingsApi.addRecord(recordGoal.value.id, {
      amount: String(recordForm.amount),
      saved_at: recordForm.saved_at,
      note: recordForm.note,
    })
    ElMessage.success('储蓄记录已添加')
    recordDialog.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function removeRecord(g, r) {
  await savingsApi.deleteRecord(g.id, r.id)
  ElMessage.success('记录已删除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.goal-card {
  margin-bottom: 16px;
}
.goal-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.goal-name {
  font-size: 16px;
  font-weight: 600;
}
.goal-amounts {
  margin-bottom: 10px;
}
.saved {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
}
.target {
  font-size: 14px;
  color: #909399;
}
.goal-meta {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}
.records {
  margin-top: 14px;
  border-top: 1px dashed #e4e7ed;
  padding-top: 10px;
}
.records-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
}
.record-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  padding: 3px 0;
  color: #606266;
}
.record-date {
  color: #909399;
  width: 80px;
  flex-shrink: 0;
}
.record-note {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.record-amount {
  color: #67c23a;
  font-weight: 600;
}
.goal-actions {
  margin-top: 14px;
  display: flex;
  gap: 8px;
}
</style>

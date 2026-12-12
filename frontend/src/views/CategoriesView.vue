<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">分类管理</div>
        <div class="page-subtitle">收入与支出分类,支持自定义扩展</div>
      </div>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>新建分类
      </el-button>
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <div class="card-container">
          <div class="card-title"><span class="dot dot-income"></span>收入分类</div>
          <el-table :data="incomeList" v-loading="loading">
            <el-table-column label="图标" width="70">
              <template #default="{ row }">
                <el-icon :size="18" color="#67c23a"><component :is="row.icon || 'MoreFilled'" /></el-icon>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="分类名称" min-width="120" />
            <el-table-column prop="transaction_count" label="交易数" width="80" align="center">
              <template #default="{ row }">{{ row.transaction_count || 0 }}</template>
            </el-table-column>
            <el-table-column label="操作" width="130" align="center">
              <template #default="{ row }">
                <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
                <el-button link type="danger" :disabled="row.is_default || row.transaction_count > 0" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
      <el-col :xs="24" :md="12">
        <div class="card-container">
          <div class="card-title"><span class="dot dot-expense"></span>支出分类</div>
          <el-table :data="expenseList" v-loading="loading">
            <el-table-column label="图标" width="70">
              <template #default="{ row }">
                <el-icon :size="18" color="#f56c6c"><component :is="row.icon || 'MoreFilled'" /></el-icon>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="分类名称" min-width="120" />
            <el-table-column prop="transaction_count" label="交易数" width="80" align="center">
              <template #default="{ row }">{{ row.transaction_count || 0 }}</template>
            </el-table-column>
            <el-table-column label="操作" width="130" align="center">
              <template #default="{ row }">
                <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
                <el-button link type="danger" :disabled="row.is_default || row.transaction_count > 0" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑分类' : '新建分类'" width="420px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" placeholder="如:健身" maxlength="50" />
        </el-form-item>
        <el-form-item label="收支方向" prop="kind">
          <el-radio-group v-model="form.kind" :disabled="!!editing">
            <el-radio-button value="expense">支出</el-radio-button>
            <el-radio-button value="income">收入</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="图标">
          <el-select v-model="form.icon" style="width: 100%">
            <el-option v-for="ic in iconOptions" :key="ic" :label="ic" :value="ic">
              <el-icon style="margin-right: 6px"><component :is="ic" /></el-icon>{{ ic }}
            </el-option>
          </el-select>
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
import { categoryApi } from '../api'

const list = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()

const form = reactive({ name: '', kind: 'expense', icon: 'MoreFilled' })
const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
  kind: [{ required: true, message: '请选择方向', trigger: 'change' }],
}

const iconOptions = ['Food', 'Van', 'Reading', 'ShoppingBag', 'Film', 'House', 'FirstAidKit', 'Medal', 'Suitcase', 'Money', 'Gift', 'Bicycle', 'Football', 'Headset', 'Phone', 'Coffee', 'ForkSpoon', 'MoreFilled']

const incomeList = computed(() => list.value.filter((c) => c.kind === 'income'))
const expenseList = computed(() => list.value.filter((c) => c.kind === 'expense'))

async function load() {
  loading.value = true
  try {
    list.value = await categoryApi.list()
  } finally {
    loading.value = false
  }
}

function openDialog(cat = null) {
  editing.value = cat
  if (cat) {
    Object.assign(form, { name: cat.name, kind: cat.kind, icon: cat.icon || 'MoreFilled' })
  } else {
    Object.assign(form, { name: '', kind: 'expense', icon: 'MoreFilled' })
  }
  dialogVisible.value = true
}

async function save() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = { name: form.name, kind: form.kind, icon: form.icon }
    if (editing.value) {
      await categoryApi.update(editing.value.id, payload)
      ElMessage.success('分类已更新')
    } else {
      await categoryApi.create(payload)
      ElMessage.success('分类已创建')
    }
    dialogVisible.value = false
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function remove(cat) {
  await ElMessageBox.confirm(`确定删除分类「${cat.name}」?`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    confirmButtonClass: 'el-button--danger',
  })
  await categoryApi.remove(cat.id)
  ElMessage.success('分类已删除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.card-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}
.dot-income {
  background: #67c23a;
}
.dot-expense {
  background: #f56c6c;
}
</style>

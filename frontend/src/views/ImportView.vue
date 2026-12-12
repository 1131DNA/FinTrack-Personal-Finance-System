<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">账单导入</div>
        <div class="page-subtitle">支持微信/支付宝 CSV 与 Excel 账单,自动检测格式、校验数据、识别重复</div>
      </div>
    </div>

    <!-- 第一步:上传与配置 -->
    <div class="card-container step-card">
      <div class="step-title"><span class="step-num">1</span>上传账单文件</div>
      <el-row :gutter="16">
        <el-col :xs="24" :md="12">
          <el-upload
            drag
            :auto-upload="false"
            :limit="1"
            accept=".csv,.xlsx,.xls"
            :on-change="onFileChange"
            :on-remove="() => (file = null)"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽文件到此处,或<em>点击选择</em></div>
            <template #tip>
              <div class="el-upload__tip">支持 .csv / .xlsx / .xls,大小不超过 10MB</div>
            </template>
          </el-upload>
        </el-col>
        <el-col :xs="24" :md="12">
          <el-form label-width="100px">
            <el-form-item label="目标账户" required>
              <el-select v-model="accountId" placeholder="导入到哪个账户" style="width: 100%">
                <el-option v-for="a in accounts" :key="a.id" :label="`${a.name}(¥${a.balance})`" :value="a.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="默认支出分类">
              <el-select v-model="defaultExpenseCategory" placeholder="无法匹配分类时使用" clearable style="width: 100%">
                <el-option v-for="c in expenseCategories" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="parsing" :disabled="!file || !accountId" @click="parse">
                解析预览
              </el-button>
            </el-form-item>
          </el-form>
        </el-col>
      </el-row>
    </div>

    <!-- 第二步:字段映射(需要时显示) -->
    <div class="card-container step-card" v-if="parseResult?.need_mapping">
      <div class="step-title"><span class="step-num">2</span>字段映射</div>
      <el-alert type="warning" :closable="false" show-icon title="无法自动识别该文件的字段,请手动指定关键列" style="margin-bottom: 14px" />
      <el-form label-width="120px" inline>
        <el-form-item label="日期列">
          <el-select v-model="mapping.date" style="width: 180px">
            <el-option v-for="c in parseResult.columns" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="金额列">
          <el-select v-model="mapping.amount" style="width: 180px">
            <el-option v-for="c in parseResult.columns" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="收支列(可选)">
          <el-select v-model="mapping.type" clearable style="width: 180px">
            <el-option v-for="c in parseResult.columns" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注列(可选)">
          <el-select v-model="mapping.note" clearable style="width: 180px">
            <el-option v-for="c in parseResult.columns" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="parsing" @click="parse">应用映射并解析</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 第三步:预览 -->
    <div class="card-container step-card" v-if="parseResult && !parseResult.need_mapping">
      <div class="step-title">
        <span class="step-num">2</span>预览与确认
        <template v-if="parseResult.detected_template">
          <el-tag size="small" type="success" effect="plain">已识别:{{ templateName(parseResult.detected_template) }}格式</el-tag>
        </template>
        <div class="preview-stats">
          <el-tag size="small">共 {{ parseResult.total_rows }} 行</el-tag>
          <el-tag size="small" type="success">有效 {{ parseResult.valid_rows }}</el-tag>
          <el-tag size="small" type="danger">无效 {{ parseResult.invalid_rows }}</el-tag>
          <el-tag size="small" type="warning">疑似重复 {{ parseResult.duplicate_rows }}</el-tag>
        </div>
      </div>
      <el-table :data="parseResult.rows" max-height="420" size="small">
        <el-table-column type="index" label="#" width="50" />
        <el-table-column label="时间" width="165">
          <template #default="{ row }">{{ row.data.transacted_at || '—' }}</template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small" :type="{ income: 'success', expense: 'danger' }[row.data.type]">
              {{ { income: '收入', expense: '支出' }[row.data.type] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="110" align="right">
          <template #default="{ row }">{{ row.data.amount ?? '—' }}</template>
        </el-table-column>
        <el-table-column prop="data.note" label="备注" min-width="120" show-overflow-tooltip />
        <el-table-column label="状态" width="150">
          <template #default="{ row }">
            <el-tag v-if="!row.valid" type="danger" size="small">{{ row.errors.join(';') }}</el-tag>
            <el-tag v-else-if="row.duplicate" type="warning" size="small">疑似重复</el-tag>
            <el-tag v-else type="success" size="small">有效</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="导入" width="70" align="center">
          <template #default="{ row }">
            <el-checkbox v-model="row.selected" :disabled="!row.valid" />
          </template>
        </el-table-column>
      </el-table>
      <div class="confirm-bar">
        <el-button type="primary" :loading="confirming" :disabled="!selectedCount" @click="confirmImport">
          确认导入 {{ selectedCount }} 条记录
        </el-button>
        <span class="text-secondary">无效行不会导入;重复行在写入前会再次核对</span>
      </div>
    </div>

    <!-- 导入结果 -->
    <div class="card-container step-card" v-if="importResult">
      <div class="step-title"><span class="step-num">3</span>导入结果</div>
      <el-result
        :icon="importResult.failed ? 'warning' : 'success'"
        :title="`成功导入 ${importResult.success} 条`"
        :sub-title="`跳过重复 ${importResult.duplicates} 条,失败 ${importResult.failed} 条`"
      >
        <template #extra>
          <el-button type="primary" @click="resetAll">继续导入</el-button>
        </template>
      </el-result>
      <div v-if="importResult.errors.length" class="error-list">
        <div v-for="(e, i) in importResult.errors" :key="i" class="error-item">第 {{ e.row }} 行:{{ e.error }}</div>
      </div>
    </div>

    <!-- 批次历史 -->
    <div class="card-container">
      <div class="card-title">导入历史</div>
      <el-table :data="batches" v-loading="batchesLoading">
        <el-table-column prop="filename" label="文件名" min-width="160" />
        <el-table-column label="类型" width="80">
          <template #default="{ row }">{{ row.file_type === 'csv' ? 'CSV' : 'Excel' }}</template>
        </el-table-column>
        <el-table-column prop="total_rows" label="总行数" width="80" align="center" />
        <el-table-column prop="success_rows" label="成功" width="70" align="center" />
        <el-table-column prop="failed_rows" label="失败" width="70" align="center" />
        <el-table-column prop="duplicate_rows" label="重复" width="70" align="center" />
        <el-table-column prop="created_at" label="导入时间" width="170" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { accountApi, categoryApi, importApi } from '../api'

const accounts = ref([])
const categories = ref([])
const file = ref(null)
const accountId = ref(null)
const defaultExpenseCategory = ref(null)
const parsing = ref(false)
const confirming = ref(false)
const parseResult = ref(null)
const importResult = ref(null)
const batches = ref([])
const batchesLoading = ref(false)
const mapping = ref({ date: '', amount: '', type: '', note: '' })

const expenseCategories = computed(() => categories.value.filter((c) => c.kind === 'expense'))
const selectedCount = computed(() => (parseResult.value?.rows || []).filter((r) => r.selected).length)

function templateName(t) {
  return { wechat: '微信支付', alipay: '支付宝' }[t] || t
}

function onFileChange(uploadFile) {
  file.value = uploadFile.raw
}

async function parse() {
  if (!file.value || !accountId.value) {
    ElMessage.warning('请先选择文件和目标账户')
    return
  }
  parsing.value = true
  importResult.value = null
  try {
    const fd = new FormData()
    fd.append('file', file.value)
    fd.append('account_id', accountId.value)
    if (defaultExpenseCategory.value) fd.append('default_category_id', defaultExpenseCategory.value)
    if (parseResult.value?.need_mapping && mapping.value.date && mapping.value.amount) {
      fd.append('mapping', JSON.stringify(mapping.value))
    }
    const result = await importApi.parse(fd)
    if (result.need_mapping) {
      mapping.value = { date: '', amount: '', type: '', note: '' }
    }
    result.rows?.forEach((r) => (r.selected = r.valid))
    parseResult.value = result
  } catch {
    // 拦截器已提示
  } finally {
    parsing.value = false
  }
}

async function confirmImport() {
  confirming.value = true
  try {
    const rows = parseResult.value.rows.filter((r) => r.selected).map((r) => ({ data: r.data }))
    const result = await importApi.confirm({
      rows,
      account_id: accountId.value,
      filename: file.value.name,
      file_type: file.value.name.toLowerCase().endsWith('.csv') ? 'csv' : 'excel',
    })
    importResult.value = result
    ElMessage.success(`成功导入 ${result.success} 条记录`)
    loadBatches()
  } catch {
    // 拦截器已提示
  } finally {
    confirming.value = false
  }
}

function resetAll() {
  file.value = null
  parseResult.value = null
  importResult.value = null
}

async function loadBatches() {
  batchesLoading.value = true
  try {
    const data = await importApi.batches()
    batches.value = data.results
  } finally {
    batchesLoading.value = false
  }
}

onMounted(async () => {
  const [accs, cats] = await Promise.all([accountApi.list(), categoryApi.list()])
  accounts.value = accs
  categories.value = cats
  await loadBatches()
})
</script>

<style scoped>
.step-card {
  margin-bottom: 16px;
}
.step-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.step-num {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.preview-stats {
  margin-left: auto;
  display: flex;
  gap: 6px;
}
.confirm-bar {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
}
.error-list {
  margin-top: 10px;
}
.error-item {
  font-size: 12px;
  color: #f56c6c;
  padding: 2px 0;
}
</style>

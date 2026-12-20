<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getCalibers, postStats, downloadTable, downloadFakeExcel } from '../api/mock'
import { DEFAULT_CALIBER } from '../utils/stats'
import StateBlock from '../components/StateBlock.vue'

const file = ref(null)
const caliber = ref(DEFAULT_CALIBER) // 传 id，不传中文标签
const calibers = ref([])             // 下拉选项来自 GET /stats/calibers
const state = ref('idle')
const errMsg = ref('')
const result = ref(null)

onMounted(async () => {
  try {
    calibers.value = await getCalibers()
  } catch (e) {
    calibers.value = []
  }
})

// 口径说明：优先 caliber_text（字符串），兼容对象/字符串，避免 [object Object]
function calText(r) {
  if (!r) return ''
  return r.caliber_text
    || (typeof r.caliber === 'string' ? r.caliber : '')
    || (r.caliber && r.caliber.description) || ''
}

function onFileChange(f) {
  file.value = f
  result.value = null
  state.value = 'idle'
}

async function runStats() {
  if (!file.value) {
    ElMessage.warning('请先选择 Excel 文件，或点右侧下载示例数据')
    return
  }
  state.value = 'loading'
  errMsg.value = ''
  try {
    const data = await postStats({ file: file.value, caliber: caliber.value })
    result.value = data
    state.value = data.table?.length ? 'idle' : 'empty'
  } catch (e) {
    errMsg.value = e.message || '统计失败'
    state.value = e.message?.includes('超时') ? 'timeout' : 'error'
  }
}

function doDownload(format) {
  if (!result.value) {
    ElMessage.warning('请先生成统计结果')
    return
  }
  downloadTable(result.value.table, result.value.columns, format)
  ElMessage.success(`已下载 ${format.toUpperCase()}`)
}
</script>

<template>
  <div class="page">
    <div class="card">
      <div class="card-head">
        <div>
          <h2>报表 · 上传 → 统计 → 下载</h2>
          <p class="sub">电脑端最核心的一页（R1.3）。上传假 Excel，按口径统计，结果可下载。</p>
        </div>
        <el-button size="small" @click="downloadFakeExcel">
          <el-icon><Download /></el-icon> 下载示例数据
        </el-button>
      </div>

      <el-form label-position="top" class="form">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="1. 选择 Excel（含 学院 / 班级 / 成绩 列）">
              <el-upload
                :auto-upload="false"
                :show-file-list="true"
                accept=".xlsx,.xls,.csv"
                :on-change="(f) => onFileChange(f.raw)"
                :limit="1"
              >
                <el-button type="primary" plain><el-icon><Upload /></el-icon> 选择文件</el-button>
              </el-upload>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="2. 统计口径（选项来自 GET /stats/calibers）">
              <el-select v-model="caliber" style="width:100%">
                <el-option
                  v-for="c in calibers"
                  :key="c.id"
                  :label="c.name || c.caliber_text"
                  :value="c.id"
                />
              </el-select>
              <div class="caliber-note">{{ caliber }}</div>
            </el-form-item>
          </el-col>
        </el-row>
        <el-button type="primary" :loading="state === 'loading'" @click="runStats">
          <el-icon><DataAnalysis /></el-icon> 生成统计
        </el-button>
      </el-form>
    </div>

    <div class="card" v-if="state !== 'idle' && state !== 'loading'">
      <StateBlock :state="state" :message="errMsg" @retry="runStats" />
    </div>

    <div class="card" v-if="result">
      <div class="card-head">
        <div>
          <h2>统计结果</h2>
          <p class="sub">
            口径：<b>{{ calText(result) }}</b> · 共 {{ result.rows ?? result.total ?? 0 }} 行 ·
            {{ result.took_ms ? `${result.took_ms} ms` : '' }}
          </p>
        </div>
        <div class="dl">
          <el-button size="small" @click="doDownload('xlsx')"><el-icon><Download /></el-icon> Excel</el-button>
          <el-button size="small" @click="doDownload('csv')"><el-icon><Download /></el-icon> CSV</el-button>
        </div>
      </div>
      <el-alert
        v-if="result.warnings && result.warnings.length"
        type="warning" :closable="false" show-icon style="margin-bottom:10px"
        :title="result.warnings.map((w) => (typeof w === 'string' ? w : w.message)).join('；')"
      />
      <el-table :data="result.table" border stripe height="420" style="width:100%">
        <el-table-column
          v-for="col in result.columns"
          :key="col.key"
          :prop="col.key"
          :label="col.title"
          sortable
          min-width="120"
        />
      </el-table>
    </div>
  </div>
</template>

<style scoped>
.card { background:#fff; border:1px solid #E6EBEE; border-radius:12px; padding:18px 20px; margin-bottom:14px; box-shadow:0 2px 0 rgba(11,34,54,.03); }
.card-head { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; margin-bottom:14px; }
h2 { font-size:17px; color:#10202E; margin:0 0 4px; }
.sub { color:#6F8090; font-size:12px; margin:0; }
.form { margin-top:6px; }
.caliber-note { color:#0F766E; font-size:11px; margin-top:4px; }
.dl { display:flex; gap:8px; }
</style>

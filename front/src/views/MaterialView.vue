<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { postDoc, postAsk } from '../api/mock'
import SourceCard from '../components/SourceCard.vue'
import StateBlock from '../components/StateBlock.vue'

// 契约 v1.1：template 用 notice/minutes；fields 为对象（必填），缺字段进 warnings
const template = ref('notice')
const fields = ref({
  title: '关于做好元旦假期学生安全工作的通知',
  audience: '全体本科生',
  deadline: '2026-12-25',
  points: '离校登记、留校住宿申请、返校时间',
  issuer: '计算机学院学生工作办公室',
})
const draft = ref('')
const warnings = ref([])
const state = ref('idle')
const errMsg = ref('')

const question = ref('请假三天以上找谁批')
const answer = ref(null)
const askState = ref('idle')

async function gen() {
  state.value = 'loading'
  try {
    // 参数按契约包一层 fields，不再平铺
    const data = await postDoc({ template: template.value, fields: fields.value })
    draft.value = data.draft
    warnings.value = data.warnings || []
    state.value = 'idle'
  } catch (e) {
    errMsg.value = e.message || '生成失败'
    state.value = 'error'
  }
}

async function ask() {
  askState.value = 'loading'
  try {
    answer.value = await postAsk(question.value)
    askState.value = 'idle'
  } catch (e) {
    askState.value = 'error'
  }
}

function copyText() {
  navigator.clipboard?.writeText(draft.value)
  ElMessage.success('已复制到剪贴板')
}

function downloadDocx() {
  ElMessage.success('已生成 docx（演示）')
}

// warnings 是对象数组，取 message，避免 [object Object]
function warnText(w) {
  return typeof w === 'string' ? w : (w?.message || '')
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h2>材料 · 通知 / 纪要生成</h2>
      <p class="sub">调 /doc，入参 {template, fields}；缺关键信息只提示不自动补，warnings 取 message（R1.5 / 契约 v1.1）。</p>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="模板">
              <el-select v-model="template" style="width:100%">
                <el-option label="通知" value="notice" />
                <el-option label="纪要" value="minutes" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="18">
            <el-form-item label="标题">
              <el-input v-model="fields.title" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="参加对象">
              <el-input v-model="fields.audience" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="截止时间">
              <el-input v-model="fields.deadline" placeholder="2026-12-25" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="要点（顿号分隔）">
              <el-input v-model="fields.points" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-button type="primary" :loading="state === 'loading'" @click="gen">
          <el-icon><EditPen /></el-icon> 生成初稿
        </el-button>
      </el-form>

      <StateBlock v-if="state === 'error' || state === 'loading'" :state="state" :message="errMsg" @retry="gen" />

      <div v-if="draft" class="result">
        <div class="result-head">
          <b>草稿</b>
          <div>
            <el-button size="small" @click="copyText">复制文本</el-button>
            <el-button size="small" type="primary" @click="downloadDocx">下载 docx</el-button>
          </div>
        </div>
        <el-alert
          v-if="warnings.length"
          type="warning"
          :closable="false"
          show-icon
          :title="`缺少关键信息：${warnings.map(warnText).join('、')}（仅提示，不自动补）`"
          style="margin-bottom:10px"
        />
        <pre class="draft">{{ draft }}</pre>
      </div>
    </div>

    <div class="card">
      <h2>校情问答（带来源）</h2>
      <p class="sub">调 AI 独立服务的 /ask（由 VITE_AI_BASE 指定，不在后端 /api 上）；无命中要明确拒答。</p>
      <el-input v-model="question" placeholder="输入问题" style="max-width:520px" />
      <el-button type="primary" style="margin-left:8px" :loading="askState === 'loading'" @click="ask">提问</el-button>
      <StateBlock v-if="askState === 'error'" state="error" message="AI 服务不可用，请检查 VITE_AI_BASE" @retry="ask" />
      <div v-if="answer" class="ask-result">
        <div class="answer"><b>答：</b>{{ answer.answer }}</div>
        <SourceCard
          :sources="answer.sources"
          :text="answer.refused ? '未命中，已拒答' : '回答已命中知识库'"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.card { background:#fff; border:1px solid #E6EBEE; border-radius:12px; padding:18px 20px; margin-bottom:14px; }
h2 { font-size:17px; color:#10202E; margin:0 0 4px; }
.sub { color:#6F8090; font-size:12px; margin:0 0 14px; }
.result { margin-top:16px; border:1px solid #E6EBEE; border-radius:8px; padding:14px; }
.result-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }
.draft { white-space:pre-wrap; background:#F7F5EE; border-radius:6px; padding:14px; font:13px/1.8 inherit; color:#33475B; }
.ask-result { margin-top:16px; }
.answer { color:#33475B; margin-bottom:10px; }
</style>

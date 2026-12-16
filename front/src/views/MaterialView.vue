<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { postDoc, postAsk } from '../api/mock'
import SourceCard from '../components/SourceCard.vue'
import StateBlock from '../components/StateBlock.vue'

const type = ref('通知')
const points = ref('时间：12月20日 14:00\n地点：学生活动中心 301\n对象：全体班委')
const draft = ref('')
const warnings = ref([])
const state = ref('idle')

const question = ref('请假超过几天需要学院审批？')
const answer = ref(null)
const askState = ref('idle')

async function gen() {
  state.value = 'loading'
  try {
    const data = await postDoc({ type: type.value, points: points.value })
    draft.value = data.draft
    warnings.value = data.warnings
    state.value = 'idle'
  } catch (e) {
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
</script>

<template>
  <div class="page">
    <div class="card">
      <h2>材料 · 通知 / 纪要生成</h2>
      <p class="sub">填要点后调 /doc，展示草稿和 warnings；缺关键信息只提示，不自动补（R1.5）。</p>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="类型">
              <el-select v-model="type" style="width:100%">
                <el-option label="通知" value="通知" />
                <el-option label="纪要" value="纪要" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="18">
            <el-form-item label="要点（每行一项）">
              <el-input v-model="points" type="textarea" :rows="3" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-button type="primary" :loading="state === 'loading'" @click="gen">
          <el-icon><EditPen /></el-icon> 生成初稿
        </el-button>
      </el-form>

      <StateBlock v-if="state === 'error' || state === 'loading'" :state="state" @retry="gen" />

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
          :title="`缺少关键信息：${warnings.join('、')}（仅提示，不自动补）`"
          style="margin-bottom:10px"
        />
        <pre class="draft">{{ draft }}</pre>
      </div>
    </div>

    <div class="card">
      <h2>校情问答（带来源）</h2>
      <p class="sub">调 /ask，无命中要明确拒答并给出来源状态。</p>
      <el-input v-model="question" placeholder="输入问题" style="max-width:520px" />
      <el-button type="primary" style="margin-left:8px" :loading="askState === 'loading'" @click="ask">提问</el-button>
      <div v-if="answer" class="ask-result">
        <div class="answer"><b>答：</b>{{ answer.answer }}</div>
        <SourceCard :sources="answer.sources" :text="answer.hit ? '回答已命中知识库' : '未命中，已拒答'" />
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

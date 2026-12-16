<script setup>
// 五态组件（R1.6）：loading / empty / error / timeout / disabled
defineProps({
  state: { type: String, default: 'idle' }, // idle|loading|empty|error|timeout|disabled
  message: { type: String, default: '' },
})
const emit = defineEmits(['retry'])
</script>

<template>
  <div v-if="state === 'loading'" class="state">
    <el-skeleton :rows="3" animated />
    <div class="state-tip">加载中…</div>
  </div>
  <div v-else-if="state === 'empty'" class="state">
    <el-empty description="今天没有需要关注的学生" :image-size="70" />
  </div>
  <div v-else-if="state === 'error'" class="state">
    <el-result icon="error" title="出错了" :sub-title="message || '请检查输入后重试'">
      <template #extra><el-button type="primary" size="small" @click="emit('retry')">重试</el-button></template>
    </el-result>
  </div>
  <div v-else-if="state === 'timeout'" class="state">
    <el-result icon="warning" title="请求超时" sub-title="服务响应过慢，请稍后重试">
      <template #extra><el-button type="primary" size="small" @click="emit('retry')">重试</el-button></template>
    </el-result>
  </div>
  <div v-else-if="state === 'disabled'" class="state">
    <el-alert type="info" :closable="false" :title="message || '当前无权限，功能已禁用'" show-icon />
  </div>
</template>

<style scoped>
.state { padding:18px 8px; }
.state-tip { color:#6F8090; font-size:12px; text-align:center; margin-top:8px; }
</style>

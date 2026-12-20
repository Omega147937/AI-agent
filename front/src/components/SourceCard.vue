<script setup>
// 来源卡组件（R1.2 三组件之一）：展示问答 / 提示的依据来源
defineProps({
  sources: { type: Array, default: () => [] },
  text: { type: String, default: '' },
})
</script>

<template>
  <div class="source-card">
    <div class="head"><el-icon><Link /></el-icon> 来源</div>
    <div v-if="sources.length" class="list">
      <el-tag v-for="s in sources" :key="s" type="info" size="small" effect="plain">{{ s }}</el-tag>
    </div>
    <div v-else class="none">无来源 · 未命中知识库</div>
    <div v-if="text" class="desc">{{ text }}</div>
  </div>
</template>

<style scoped>
.source-card { background:#F1F6F5; border:1px solid #D6E7E3; border-radius:8px; padding:12px 14px; }
.head { color:#0F766E; font-size:12px; font-weight:700; display:flex; gap:5px; align-items:center; margin-bottom:8px; }
.list { display:flex; flex-wrap:wrap; gap:6px; }
.none { color:#B45309; font-size:12px; }
.desc { color:#33475B; font-size:12px; margin-top:10px; line-height:1.7; }
</style>

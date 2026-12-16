<script setup>
import { ref, onMounted, computed } from 'vue'
import { getFocus } from '../api/mock'
import StateBlock from '../components/StateBlock.vue'

const state = ref('loading')
const list = ref([])
const filter = ref('全部')
const types = ['全部', '请假到期', '通报', '晚归', '考勤异常']

const shown = computed(() => filter.value === '全部' ? list.value : list.value.filter((x) => x.type === filter.value || x.类型 === filter.value))

async function load() {
  state.value = 'loading'
  try {
    const data = await getFocus()
    list.value = data.list
    state.value = data.list.length ? 'idle' : 'empty'
  } catch (e) {
    state.value = 'error'
  }
}
onMounted(load)
</script>

<template>
  <div class="page">
    <div class="card">
      <div class="card-head">
        <div>
          <h2>关注 · 今天该联系谁</h2>
          <p class="sub">把提示直接列到人（R1.4）。每条可展开依据，字段与后端 /stats 对齐，不自己造字段。</p>
        </div>
        <el-select v-model="filter" size="small" style="width:140px">
          <el-option v-for="t in types" :key="t" :label="t" :value="t" />
        </el-select>
      </div>

      <StateBlock v-if="state !== 'idle'" :state="state" @retry="load" />

      <el-collapse v-else>
        <el-collapse-item v-for="item in shown" :key="item.id" :name="item.id">
          <template #title>
            <div class="row">
              <el-tag :type="item.类型 === '通报' ? 'danger' : item.类型 === '晚归' ? 'warning' : 'primary'" size="small">
                {{ item.类型 }}
              </el-tag>
              <b>{{ item.姓名 }}</b>
              <span class="muted">{{ item.学院 }} · {{ item.班级 }}</span>
              <span class="date">{{ item.日期 }}</span>
            </div>
          </template>
          <div class="detail">
            <p>{{ item.依据 }}</p>
            <div class="src">来源：<el-tag size="small" type="info" effect="plain">{{ item.来源 }}</el-tag></div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
  </div>
</template>

<style scoped>
.card { background:#fff; border:1px solid #E6EBEE; border-radius:12px; padding:18px 20px; }
.card-head { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; margin-bottom:10px; }
h2 { font-size:17px; color:#10202E; margin:0 0 4px; }
.sub { color:#6F8090; font-size:12px; margin:0; }
.row { display:flex; align-items:center; gap:10px; width:100%; }
.muted { color:#6F8090; font-size:12px; }
.date { margin-left:auto; color:#9AA9B2; font-size:12px; }
.detail { color:#33475B; font-size:13px; padding:0 8px 6px; }
.detail p { margin:0 0 8px; }
.src { color:#6F8090; font-size:12px; }
</style>

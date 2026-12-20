import { createRouter, createWebHistory } from 'vue-router'
import ReportView from '../views/ReportView.vue'
import FocusView from '../views/FocusView.vue'
import MaterialView from '../views/MaterialView.vue'

// 报表 / 关注 / 材料 三条主路由（R1.1 桌面端信息架构）
const routes = [
  { path: '/', redirect: '/report' },
  { path: '/report', name: 'report', component: ReportView, meta: { title: '报表', desc: '上传 → 统计 → 下载' } },
  { path: '/focus', name: 'focus', component: FocusView, meta: { title: '关注', desc: '今天该联系谁' } },
  { path: '/material', name: 'material', component: MaterialView, meta: { title: '材料', desc: '通知 / 纪要生成' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router

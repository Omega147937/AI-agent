<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

// 角色控制（R1.6）：演示用，默认辅导员；越权菜单隐藏并提示
const role = ref(localStorage.getItem('omega_role') || 'counselor')
const menus = [
  { path: '/report', title: '报表', icon: 'DataAnalysis', roles: ['counselor', 'admin'] },
  { path: '/focus', title: '关注', icon: 'Bell', roles: ['counselor', 'admin'] },
  { path: '/material', title: '材料', icon: 'Document', roles: ['counselor', 'admin'] },
]
const visibleMenus = computed(() => menus.filter((m) => m.roles.includes(role.value)))

function setRole(r) {
  role.value = r
  localStorage.setItem('omega_role', r)
  if (!visibleMenus.value.some((m) => m.path === route.path)) {
    router.push(visibleMenus.value[0]?.path || '/report')
  }
}
</script>

<template>
  <el-container class="app-shell">
    <el-aside width="210px" class="side">
      <div class="brand">
        <span class="dot"></span>
        <div>
          <div class="brand-name">WUT 学生助手</div>
          <div class="brand-sub">学生工作智能助手 · v1</div>
        </div>
      </div>
      <el-menu
        :default-active="route.path"
        router
        background-color="#0B2236"
        text-color="#C9D6DB"
        active-text-color="#7FD8CC"
      >
        <el-menu-item v-for="m in visibleMenus" :key="m.path" :index="m.path">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.title }}</span>
        </el-menu-item>
      </el-menu>
      <div v-if="!visibleMenus.length" class="no-perm">当前角色无可用菜单（越权提示）</div>
      <div class="role-box">
        <div class="role-label">演示角色</div>
        <el-select :model-value="role" size="small" @change="setRole" style="width:100%">
          <el-option label="辅导员" value="counselor" />
          <el-option label="管理员" value="admin" />
          <el-option label="访客（越权）" value="guest" />
        </el-select>
      </div>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div class="crumb">
          <b>{{ route.meta.title }}</b>
          <span class="muted"> · {{ route.meta.desc }}</span>
        </div>
        <div class="top-right"></div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.app-shell { min-height: 100vh; }
.side { background:#0B2236; display:flex; flex-direction:column; }
.brand { display:flex; gap:10px; align-items:center; padding:18px 16px; border-bottom:1px solid rgba(255,255,255,.1); }
.brand .dot { width:12px; height:12px; border-radius:50%; background:#7FD8CC; box-shadow:0 0 0 4px rgba(127,216,204,.2); }
.brand-name { color:#fff; font-weight:800; letter-spacing:1px; }
.brand-sub { color:#7FD8CC; font-size:11px; }
.side :deep(.el-menu) { border-right:0; flex:1; }
.no-perm { color:#F0A020; font-size:12px; padding:10px 16px; }
.role-box { padding:14px 16px; border-top:1px solid rgba(255,255,255,.1); }
.role-label { color:#7FD8CC; font-size:11px; margin-bottom:6px; letter-spacing:1px; }
.topbar { display:flex; align-items:center; justify-content:space-between; background:#fff; border-bottom:1px solid #E6EBEE; }
.crumb b { font-size:16px; color:#10202E; }
.muted { color:#6F8090; font-size:12px; }
.top-right { display:flex; align-items:center; gap:10px; }
.badge { background:#E6F4F1; color:#0F766E; font-size:11px; font-weight:700; padding:3px 9px; border-radius:12px; }
.main { background:#F7F5EE; }
</style>

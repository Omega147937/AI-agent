/**
 * 应用外壳：三 Tab 路由 + 顶栏文案 + 接口设置 + 在线状态
 * 路由用 hash（#/report），微信内置浏览器与 iOS 主屏模式都能正常返回。
 */

import * as reportView from './views/report.js';
import * as followView from './views/follow.js';
import * as materialsView from './views/materials.js';
import { getApiBase, setApiBase, ping } from './api.js';

const VIEWS = {
  report: { mod: reportView, title: '报表', sub: '上传 Excel，手机上直接看统计' },
  follow: { mod: followView, title: '关注', sub: '今天该找谁，一眼看到' },
  materials: { mod: materialsView, title: '材料', sub: '选模板，生成能直接发的草稿' },
};

const screen = document.getElementById('screen');
const titleEl = document.getElementById('viewTitle');
const subEl = document.getElementById('viewSub');
const tabs = Array.from(document.querySelectorAll('.tab'));

let currentKey = null;

function currentRoute() {
  const hash = location.hash.replace(/^#\/?/, '').trim();
  return VIEWS[hash] ? hash : 'report';
}

function render() {
  const key = currentRoute();
  if (key === currentKey) return;

  if (currentKey && VIEWS[currentKey].mod.unmount) VIEWS[currentKey].mod.unmount();

  const view = VIEWS[key];
  screen.innerHTML = '';
  screen.scrollTop = 0;
  view.mod.mount(screen);

  titleEl.textContent = view.title;
  subEl.textContent = view.sub;

  tabs.forEach((t) => t.setAttribute('aria-selected', String(t.dataset.tab === key)));
  document.title = `${view.title} · Omega 移动端`;

  currentKey = key;
}

window.addEventListener('hashchange', render);

/* ---------------- 接口设置 ---------------- */

const dialog = document.getElementById('settingsDialog');
const apiInput = document.getElementById('apiBaseInput');
const apiState = document.getElementById('apiState');

document.getElementById('btnSettings').addEventListener('click', async () => {
  apiInput.value = getApiBase();
  apiState.textContent = getApiBase() ? '正在检查接口…' : '当前未配置，使用内置演示数据';
  dialog.showModal();
  if (!getApiBase()) return;
  const r = await ping();
  apiState.textContent = (r.ok ? '✓ ' : '✗ ') + r.message;
  apiState.style.color = r.ok ? '#0B6B3A' : '#B42318';
});

document.getElementById('settingsForm').addEventListener('submit', async (e) => {
  if (e.submitter && e.submitter.value !== 'save') return; // 取消：让 dialog 按默认行为关闭
  e.preventDefault();                                      // 保存：先拦住，探活通过再关

  const next = setApiBase(apiInput.value);
  if (!next) {
    apiState.textContent = '已清空，改用内置演示数据';
    apiState.style.color = '#64748B';
    dialog.close();
    currentKey = null;
    render();
    return;
  }

  apiState.textContent = '正在检查接口…';
  apiState.style.color = '#64748B';
  const r = await ping();
  apiState.textContent = (r.ok ? '✓ ' : '✗ ') + r.message;
  apiState.style.color = r.ok ? '#0B6B3A' : '#B42318';
  if (!r.ok) return;               // 探活失败：留在弹层里，方便改地址

  currentKey = null;               // 强制重挂当前页，让新地址生效
  render();
  dialog.close();
});

/* ---------------- 在线状态 ---------------- */

const netbar = document.getElementById('netbar');
function syncNet() {
  netbar.hidden = navigator.onLine;
}
window.addEventListener('online', syncNet);
window.addEventListener('offline', syncNet);
syncNet();

/* ---------------- PWA ---------------- */

if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('sw.js').catch(() => { /* 本地调试环境忽略 */ });
  });
}

render();

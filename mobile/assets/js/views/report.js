/**
 * 报表页（W2 报表骨架 + W4 接 /stats）
 * 主链路：选文件 → 校验 → 带进度上传 → 渲染卡片+明细 → 导出
 * 弱网：进度可见、超时 15s、失败给错误码 + 重试按钮，不清空已选文件
 */

import { uploadStats, hasApi, ApiError } from '../api.js';
import { demoStats } from '../mock.js';

const MAX_BYTES = 10 * 1024 * 1024; // 10MB，手机上超了基本传不动
const OK_EXT = ['.xlsx', '.xls', '.csv'];

let state = {
  file: null,
  status: 'idle', // idle | uploading | done | error
  progress: 0,
  result: null,
  isDemo: false,
  error: null,
  dragOver: false,
};

let root = null;

export function mount(container) {
  root = container;
  root.innerHTML = shell();
  bindStatic();
  paint();
}

export function unmount() {
  root = null;
}

function shell() {
  return `
    <div class="stack">
      <section class="card">
        <div class="card__head">
          <h2 class="card__title">上传报表</h2>
          <p class="card__note">≤ 10MB</p>
        </div>

        <button class="dropzone" id="dropzone" type="button">
          <span class="dropzone__icon">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V4M8 8l4-4 4 4"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg>
          </span>
          <span class="dropzone__main">
            <span class="dropzone__t1">选择 Excel 文件</span>
            <span class="dropzone__t2">微信里从「聊天记录」选文件也可以</span>
          </span>
        </button>
        <input type="file" id="fileInput" accept=".xlsx,.xls,.csv,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" hidden>

        <div id="fileSlot"></div>
        <div id="progressSlot"></div>
        <div id="alertSlot"></div>

        <div style="margin-top:12px">
          <button class="btn btn--primary btn--block" id="btnUpload" type="button" disabled>上传并统计</button>
        </div>
      </section>

      <section id="resultSlot"></section>
    </div>
  `;
}

function bindStatic() {
  const input = root.querySelector('#fileInput');
  const dz = root.querySelector('#dropzone');

  dz.addEventListener('click', () => input.click());
  input.addEventListener('change', () => {
    if (input.files && input.files[0]) pick(input.files[0]);
    input.value = ''; // 允许重复选同一个文件
  });

  // 桌面预览时也支持拖入
  ['dragenter', 'dragover'].forEach((ev) =>
    dz.addEventListener(ev, (e) => {
      e.preventDefault();
      state.dragOver = true;
      dz.classList.add('is-dragover');
    })
  );
  ['dragleave', 'drop'].forEach((ev) =>
    dz.addEventListener(ev, (e) => {
      e.preventDefault();
      state.dragOver = false;
      dz.classList.remove('is-dragover');
    })
  );
  dz.addEventListener('drop', (e) => {
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) pick(f);
  });

  root.querySelector('#btnUpload').addEventListener('click', start);
}

function pick(file) {
  const name = file.name || '';
  const dot = name.lastIndexOf('.');
  const ext = dot >= 0 ? name.slice(dot).toLowerCase() : '';

  if (!OK_EXT.includes(ext)) {
    state.file = null;
    state.error = new ApiError(`只支持 ${OK_EXT.join(' / ')}，当前是 ${ext || '未知格式'}`, 'BAD_EXT');
    state.status = 'error';
    paint();
    return;
  }
  if (file.size > MAX_BYTES) {
    state.file = null;
    state.error = new ApiError(`文件 ${fmtSize(file.size)}，超过 10MB 上限。请先在电脑上拆分`, 'TOO_LARGE');
    state.status = 'error';
    paint();
    return;
  }

  state.file = file;
  state.error = null;
  state.result = null;
  state.status = 'idle';
  state.progress = 0;
  paint();
}

async function start() {
  if (!state.file || state.status === 'uploading') return;

  state.status = 'uploading';
  state.progress = 0;
  state.error = null;
  paint();

  if (!hasApi()) {
    await simulate();
    return;
  }

  try {
    const result = await uploadStats(state.file, {
      onProgress: (r) => {
        state.progress = Math.min(0.99, r);
        paintProgress();
      },
    });
    finish(result, false);
  } catch (err) {
    state.status = 'error';
    state.error = err instanceof ApiError ? err : new ApiError('上传失败，请重试', 'UNKNOWN');
    paint();
  }
}

/** 没配接口时走演示链路，但仍然把"上传→统计→出结果"的手感跑完整 */
function simulate() {
  return new Promise((resolve) => {
    let p = 0;
    const tick = setInterval(() => {
      p += 0.08 + Math.random() * 0.12;
      if (p >= 1) {
        clearInterval(tick);
        state.progress = 1;
        paintProgress();
        setTimeout(() => {
          finish(demoStats, true);
          resolve();
        }, 180);
      } else {
        state.progress = p;
        paintProgress();
      }
    }, 90);
  });
}

function finish(result, isDemo) {
  state.status = 'done';
  state.progress = 1;
  state.result = result;
  state.isDemo = isDemo;
  state.error = null;
  paint();
}

function paint() {
  if (!root) return;
  paintFile();
  paintProgress();
  paintAlert();
  paintResult();

  const btn = root.querySelector('#btnUpload');
  if (btn) {
    btn.disabled = !state.file || state.status === 'uploading';
    btn.textContent = state.status === 'uploading' ? '正在上传…' : '上传并统计';
  }
}

function paintFile() {
  const slot = root.querySelector('#fileSlot');
  if (!slot) return;
  if (!state.file) {
    slot.innerHTML = '';
    return;
  }
  slot.innerHTML = `
    <div class="filechip">
      <span class="filechip__name">${esc(state.file.name)}</span>
      <span class="filechip__meta">${fmtSize(state.file.size)}</span>
      <button class="filechip__x" type="button" aria-label="移除文件">×</button>
    </div>
  `;
  slot.querySelector('.filechip__x').addEventListener('click', () => {
    state.file = null;
    state.status = 'idle';
    state.result = null;
    state.error = null;
    state.progress = 0;
    paint();
  });
}

function paintProgress() {
  const slot = root.querySelector('#progressSlot');
  if (!slot) return;

  if (state.status !== 'uploading' && state.status !== 'done') {
    slot.innerHTML = '';
    return;
  }
  if (state.status === 'done') {
    slot.innerHTML = '';
    return;
  }

  const pct = Math.round(state.progress * 100);
  slot.innerHTML = `
    <div class="progress">
      <div class="progress__track"><div class="progress__bar" style="width:${pct}%"></div></div>
      <div class="progress__text"><span>${pct < 100 ? '上传中' : '解析中'}</span><span>${pct}%</span></div>
    </div>
  `;
}

function paintAlert() {
  const slot = root.querySelector('#alertSlot');
  if (!slot) return;
  if (!state.error) {
    slot.innerHTML = '';
    return;
  }
  const retryable = ['NETWORK', 'TIMEOUT', 'HTTP_500', 'HTTP_502', 'HTTP_503', 'UNKNOWN'].includes(state.error.code);
  slot.innerHTML = `
    <div class="alert alert--error">
      <span class="alert__text">${esc(state.error.message)}</span>
      ${retryable ? '<button class="btn btn--sm btn--ghost" id="btnRetry" type="button">重试</button>' : ''}
    </div>
  `;
  const r = slot.querySelector('#btnRetry');
  if (r) r.addEventListener('click', start);
}

function paintResult() {
  const slot = root.querySelector('#resultSlot');
  if (!slot) return;

  if (state.status === 'uploading') {
    slot.innerHTML = `
      <section class="card">
        <div class="card__head"><h2 class="card__title">统计结果</h2></div>
        <div class="skeleton" style="height:56px;margin-bottom:8px"></div>
        <div class="skeleton" style="height:120px"></div>
      </section>
    `;
    return;
  }

  if (!state.result) {
    slot.innerHTML = `
      <section class="card">
        <div class="card__head"><h2 class="card__title">统计结果</h2></div>
        <div class="empty">
          <span class="empty__title">还没有结果</span>
          <span class="empty__text">选一个 Excel，点「上传并统计」<br>统计口径与电脑端一致</span>
        </div>
      </section>
    `;
    return;
  }

  const r = state.result;
  const cols = r.columns || [];
  const rows = r.rows || [];
  const clsCol = pickCol(cols, ['班级', 'class', '学生班级']);
  const classCount = clsCol ? new Set(rows.map((x) => x[clsCol])).size : null;
  const absentCol = pickCol(cols, ['缺勤', '缺勤次数', 'absent']);
  const absentSum = absentCol
    ? rows.reduce((s, x) => s + (Number(x[absentCol]) || 0), 0)
    : null;

  slot.innerHTML = `
    <section class="card">
      <div class="card__head">
        <h2 class="card__title">统计结果</h2>
        <span class="badge ${state.isDemo ? 'badge--demo' : 'badge--live'}">
          ${state.isDemo ? '演示数据' : '接口数据'}
        </span>
      </div>

      <div class="stats">
        <div class="stat">
          <span class="stat__num">${r.total ?? rows.length}</span>
          <span class="stat__label">数据条数</span>
        </div>
        <div class="stat">
          <span class="stat__num">${classCount ?? '—'}</span>
          <span class="stat__label">涉及班级</span>
        </div>
        <div class="stat">
          <span class="stat__num">${absentSum ?? '—'}</span>
          <span class="stat__label">缺勤合计</span>
        </div>
      </div>

      <div class="tablewrap">
        <table class="grid">
          <thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead>
          <tbody>
            ${rows
              .slice(0, 50)
              .map(
                (row) =>
                  `<tr>${cols
                    .map((c) => {
                      const v = row[c];
                      const isNum = typeof v === 'number' || (v !== '' && v != null && !isNaN(Number(v)));
                      return `<td class="${isNum ? 'num' : ''}">${esc(v == null ? '—' : String(v))}</td>`;
                    })
                    .join('')}</tr>`
              )
              .join('')}
          </tbody>
        </table>
      </div>

      ${rows.length > 50 ? `<p class="card__note" style="margin-top:8px">仅显示前 50 条，共 ${rows.length} 条；完整数据请导出</p>` : ''}

      <div style="margin-top:12px">
        <button class="btn btn--soft btn--block" id="btnExport" type="button">导出 CSV</button>
      </div>

      ${calText(r) ? `<p class="card__foot">口径：${esc(calText(r))}</p>` : ''}
    </section>
  `;

  // 宽表格：只在真的溢出时提示可以左右滑
  const wrap = slot.querySelector('.tablewrap');
  if (wrap && wrap.scrollWidth > wrap.clientWidth + 1) {
    const tip = document.createElement('p');
    tip.className = 'swipehint';
    tip.textContent = '表格可左右滑动查看完整列';
    wrap.after(tip);
  }

  const ex = slot.querySelector('#btnExport');
  if (ex) ex.addEventListener('click', () => exportCsv(r));
}

/* ---------------- 工具 ---------------- */

function pickCol(cols, candidates) {
  for (const c of candidates) {
    const hit = cols.find((x) => String(x).replace(/\s/g, '') === c);
    if (hit) return hit;
  }
  for (const c of candidates) {
    const hit = cols.find((x) => String(x).includes(c));
    if (hit) return hit;
  }
  return null;
}

function exportCsv(result) {
  const cols = result.columns || [];
  const rows = result.rows || [];
  const cell = (v) => {
    const s = v == null ? '' : String(v);
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  const lines = [cols.map(cell).join(',')];
  rows.forEach((r) => lines.push(cols.map((c) => cell(r[c])).join(',')));

  const blob = new Blob(['\uFEFF' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const stamp = new Date().toISOString().slice(0, 10);
  a.href = url;
  a.download = `统计结果_${stamp}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}

function fmtSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

// 口径一句话：优先顶层 caliber_text，再兼容老格式字符串 caliber，最后取对象里的 description
// 约定见 docs/契约v1.1-决议.md ①
function calText(r) {
  return r.caliber_text
    || (typeof r.caliber === 'string' ? r.caliber : '')
    || (r.caliber && r.caliber.description) || '';
}

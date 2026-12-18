/**
 * 关注页（R2.4 · W5）
 * 验收口径：按日期看提示列表、红点标未处理、点开看依据（请假/通报/考勤）、
 * 支持「已联系 / 稍后处理」、状态保存刷新不丢、空日期不空白。
 *
 * 数据：后端契约里目前没有 /follow，先用 mock.js 的 demoFollowDays()（按天组织，相对今天生成）；
 * 接接口时只换 loadDays() 的数据源，渲染与状态存取都不用改。
 * 状态：localStorage 的 omega.follow.state，键为「日期|姓名」，按天隔离，刷新/重开都不丢。
 */

import { demoFollowDays } from '../mock.js';

const STORE_KEY = 'omega.follow.state';
const REASON_ORDER = [
  ['请假', 'leave'],
  ['通报', 'notice'],
  ['考勤', 'attend'],
];
const STATUS_LABEL = { contacted: '已联系', later: '稍后处理' };

let root = null;
let days = [];
let selected = '';
let openSet = new Set();

export function mount(container) {
  root = container;
  days = loadDays();
  selected = days[days.length - 1]?.date || todayStr();
  openSet = new Set();

  root.innerHTML = `
    <div class="stack">
      <section class="card">
        <div class="card__head">
          <h2 class="card__title">今天找谁</h2>
          <p class="card__note" id="followCount"></p>
        </div>

        <div class="daystrip" id="daystrip" role="tablist" aria-label="按日期查看"></div>
        <p class="daytitle" id="daytitle"></p>

        <div class="people" id="people"></div>

        <p class="card__foot">依据固定三类：请假 / 通报 / 考勤。处理状态只存在本机（按日期保存），刷新不丢。</p>
      </section>
    </div>
  `;

  renderStrip(true);
  renderList();
}

export function unmount() {
  root = null;
  days = [];
  selected = '';
  openSet = new Set();
}

/* ---------------- 数据与状态 ---------------- */

function loadDays() {
  // 固定给最近 14 天（含今天），没有提示的日期 items 为空、走空状态——保证「按日期看」每个日子都能点
  const byDate = new Map(demoFollowDays().map((d) => [d.date, d.items]));
  const now = new Date();
  const out = [];
  for (let i = 13; i >= 0; i -= 1) {
    const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
    const ds = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    out.push({ date: ds, items: byDate.get(ds) || [] });
  }
  return out;
}

function store() {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY) || '{}');
  } catch {
    return {};
  }
}

const keyOf = (date, name) => `${date}|${name}`;

function getStatus(date, name) {
  return store()[keyOf(date, name)] || '';
}

function save(date, name, status) {
  const s = store();
  const k = keyOf(date, name);
  if (status) s[k] = status;
  else delete s[k];
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(s));
  } catch {
    // 隐私模式/配额满：状态不落盘也不影响本次会话操作
  }
}

/** 某一天的统计：共几人、已联系、稍后、未处理（待处理 + 稍后都算「还没联系上」） */
function tally(day) {
  const s = store();
  let contacted = 0;
  let later = 0;
  day.items.forEach((p) => {
    const st = s[keyOf(day.date, p.name)] || '';
    if (st === 'contacted') contacted += 1;
    else if (st === 'later') later += 1;
  });
  return { total: day.items.length, contacted, later, pending: day.items.length - contacted };
}

/* ---------------- 渲染 ---------------- */

function renderStrip(scrollToEnd) {
  const box = root.querySelector('#daystrip');
  const s = store();
  box.innerHTML = days
    .map((d) => {
      const t = tally(d);
      const dot = t.total === 0 ? '' : t.pending > 0 ? 'day__dot--pending' : 'day__dot--done';
      const isToday = d.date === todayStr();
      return `
        <button class="day" type="button" role="tab" data-date="${d.date}"
          aria-selected="${d.date === selected}" aria-label="${fmtFull(d.date)}，${t.total ? `${t.pending} 人待处理` : '无提示'}">
          <span class="day__w">${isToday ? '今天' : weekday(d.date)}</span>
          <span class="day__d">${Number(d.date.slice(8))}</span>
          <span class="day__dot ${dot}"></span>
        </button>`;
    })
    .join('');

  box.querySelectorAll('.day').forEach((b) =>
    b.addEventListener('click', () => {
      selected = b.dataset.date;
      openSet = new Set();
      renderStrip(false);
      renderList();
    })
  );

  if (scrollToEnd) {
    box.scrollLeft = box.scrollWidth;         // 首次进入把「今天」露出来
  } else {
    const sel = box.querySelector('.day[aria-selected="true"]');
    if (sel) {
      const l = sel.offsetLeft;
      const r = l + sel.offsetWidth;
      if (l < box.scrollLeft) box.scrollLeft = l - 8;
      else if (r > box.scrollLeft + box.clientWidth) box.scrollLeft = r - box.clientWidth + 8;
    }
  }
}

function renderList() {
  const box = root.querySelector('#people');
  const titleEl = root.querySelector('#daytitle');
  const countEl = root.querySelector('#followCount');
  const day = days.find((d) => d.date === selected) || { date: selected, items: [] };
  const isToday = day.date === todayStr();

  titleEl.innerHTML = `<span>${fmtFull(day.date)}</span>${isToday ? '<span class="daytitle__tag">今天</span>' : ''}`;

  if (!day.items.length) {
    countEl.textContent = '没有提示';
    box.innerHTML = `
      <div class="empty">
        <p class="empty__title">${isToday ? '今天没有需要关注的学生' : '这一天没有需要关注的学生'}</p>
        <p class="empty__text">换个日期看看，或等新的请假 / 通报 / 考勤数据进来。</p>
      </div>`;
    return;
  }

  const t = tally(day);
  countEl.textContent = t.pending
    ? `${t.pending} 人待联系${t.later ? `（${t.later} 人稍后）` : ''}`
    : '都已联系';

  box.innerHTML = day.items
    .map((p) => {
      const status = getStatus(day.date, p.name);
      const label = STATUS_LABEL[status] || '待处理';
      const cls = status === 'contacted' ? 'person__state--contacted' : status === 'later' ? 'person__state--later' : '';
      const dot = status === 'contacted' ? 'person__dot--done' : status === 'later' ? 'person__dot--later' : '';
      const open = openSet.has(p.name);
      const rows = REASON_ORDER.map(([label2, k]) => {
        const v = p.reasons?.[k] ?? '';
        const none = v === '无';
        return `<li><span class="k">${label2}</span><span class="${none ? 'is-none' : ''}">${esc(v || '无')}</span></li>`;
      }).join('');

      return `
        <div class="person ${open ? 'is-open' : ''}" data-name="${esc(p.name)}">
          <button class="person__head" type="button" aria-expanded="${open}">
            <span class="person__dot ${dot}"></span>
            <span class="person__name">${esc(p.name)}<small>${esc(p.cls)}</small></span>
            <span class="person__state ${cls}">${label}</span>
          </button>
          <div class="person__body">
            <ul class="reasons">${rows}</ul>
            <div class="person__actions">
              <button class="btn btn--sm btn--soft" data-act="contacted" type="button">已联系</button>
              <button class="btn btn--sm btn--ghost" data-act="later" type="button">稍后处理</button>
              <button class="btn btn--sm btn--ghost" data-act="reset" type="button">撤销</button>
            </div>
          </div>
        </div>`;
    })
    .join('');

  box.querySelectorAll('.person').forEach((el) => {
    const name = el.dataset.name;
    el.querySelector('.person__head').addEventListener('click', () => {
      if (openSet.has(name)) openSet.delete(name);
      else openSet.add(name);
      renderList();
    });
    el.querySelectorAll('[data-act]').forEach((b) =>
      b.addEventListener('click', (e) => {
        e.stopPropagation();
        const act = b.dataset.act;
        save(day.date, name, act === 'reset' ? '' : act);
        if (act !== 'reset') openSet.delete(name);
        renderStrip(false);
        renderList();
      })
    );
  });
}

/* ---------------- 日期工具 ---------------- */

function pad(n) {
  return String(n).padStart(2, '0');
}

function todayStr() {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function parseDate(s) {
  const [y, m, d] = s.split('-').map(Number);
  return new Date(y, (m || 1) - 1, d || 1);
}

function weekday(s) {
  return '周' + '日一二三四五六'[parseDate(s).getDay()];
}

function fmtFull(s) {
  const d = parseDate(s);
  return `${d.getMonth() + 1} 月 ${d.getDate()} 日 · ${weekday(s)}`;
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

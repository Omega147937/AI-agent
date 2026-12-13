/**
 * 关注页（骨架）
 * 计划里排在 W5（12/14–12/20），这里先按同一套交互跑通示例数据：
 * 提示到人 → 展开看依据（请假/通报/考勤）→ 标「已联系 / 稍后处理」→ 状态留在本机。
 * 后端 /follow 上线后，把 demoPeople 换成接口返回即可，交互不用改。
 */

import { demoPeople } from '../mock.js';

const STORE_KEY = 'omega.follow.state';

let root = null;
let openSet = new Set();

export function mount(container) {
  root = container;
  root.innerHTML = `
    <div class="stack">
      <section class="card">
        <div class="card__head">
          <h2 class="card__title">今天找谁</h2>
          <p class="card__note" id="followCount"></p>
        </div>

        <div class="segmented" role="tablist" id="seg">
          <button type="button" role="tab" aria-selected="true" data-range="today">今天</button>
          <button type="button" role="tab" aria-selected="false" data-range="week">本周</button>
        </div>

        <div class="people" id="people"></div>

        <p class="card__foot">本页按 W5 计划（12/14–12/20）排期，先用示例数据跑通交互；处理状态只存在本机，不受网络影响。</p>
      </section>
    </div>
  `;

  root.querySelectorAll('#seg button').forEach((b) =>
    b.addEventListener('click', () => {
      root.querySelectorAll('#seg button').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
      renderList();
    })
  );

  renderList();
}

export function unmount() {
  root = null;
  openSet = new Set();
}

function store() {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY) || '{}');
  } catch {
    return {};
  }
}

function save(name, status) {
  const s = store();
  if (status) s[name] = status;
  else delete s[name];
  localStorage.setItem(STORE_KEY, JSON.stringify(s));
}

function renderList() {
  const box = root.querySelector('#people');
  const s = store();
  const range = root.querySelector('#seg button[aria-selected="true"]').dataset.range;
  const list = range === 'week' ? demoPeople : demoPeople.filter((p) => p.level !== 'low');
  const pending = list.filter((p) => !s[p.name]).length;

  root.querySelector('#followCount').textContent = pending ? `${pending} 人待处理` : '都已处理';

  box.innerHTML = list
    .map((p) => {
      const status = s[p.name] || '';
      const label = status === 'contacted' ? '已联系' : status === 'later' ? '稍后处理' : '待处理';
      const cls = status === 'contacted' ? 'person__state--contacted' : status === 'later' ? 'person__state--later' : '';
      const open = openSet.has(p.name);
      return `
        <div class="person ${open ? 'is-open' : ''}" data-name="${esc(p.name)}">
          <button class="person__head" type="button" aria-expanded="${open}">
            <span class="person__dot ${status ? 'person__dot--done' : ''}"></span>
            <span class="person__name">${esc(p.name)}<small>${esc(p.cls)}</small></span>
            <span class="person__state ${cls}">${label}</span>
          </button>
          <div class="person__body">
            <ul class="reasons">
              ${p.reasons.map(([k, v]) => `<li><span class="k">${esc(k)}</span><span>${esc(v)}</span></li>`).join('')}
            </ul>
            <div class="person__actions">
              <button class="btn btn--sm btn--soft" data-act="contacted" type="button">已联系</button>
              <button class="btn btn--sm btn--ghost" data-act="later" type="button">稍后处理</button>
              <button class="btn btn--sm btn--ghost" data-act="reset" type="button">撤销</button>
            </div>
          </div>
        </div>
      `;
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
        save(name, act === 'reset' ? '' : act);
        if (act !== 'reset') openSet.delete(name);
        renderList();
      })
    );
  });
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

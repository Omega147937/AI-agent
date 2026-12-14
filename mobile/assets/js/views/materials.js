/**
 * 材料页（骨架）
 * 计划里排在 W6（12/21–12/27）。这里先用本地模板跑通「生成 → 复制 → 系统分享」，
 * 后端 /doc 通了之后，把生成动作换成 requestDoc() 即可，缺字段告警仍然由 warnings 给出。
 */

import { demoTemplates } from '../mock.js';
import { requestDoc, hasApi, ApiError } from '../api.js';

let root = null;
let current = demoTemplates[0].id;
let lastText = '';

export function mount(container) {
  root = container;
  const today = new Date();
  const pad = (n) => String(n).padStart(2, '0');

  root.innerHTML = `
    <div class="stack">
      <section class="card">
        <div class="card__head">
          <h2 class="card__title">选模板</h2>
          <p class="card__note">敏感内容只发校内</p>
        </div>
        <div class="tpllist" role="radiogroup" id="tpls">
          ${demoTemplates
            .map(
              (t, i) => `
            <button class="tpl" type="button" role="radio" aria-checked="${i === 0}" data-id="${t.id}">
              <span class="tpl__radio"></span>
              <span class="tpl__name">${esc(t.name)}<span class="tpl__desc">${esc(t.desc)}</span></span>
            </button>`
            )
            .join('')}
        </div>

        <div style="margin-top:14px" id="fields">
          <label class="field"><span class="field__label">日期</span>
            <input class="field__input" id="f-date" type="date" value="${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}">
          </label>
          <label class="field"><span class="field__label">时间</span>
            <input class="field__input" id="f-time" type="time" value="19:00">
          </label>
          <label class="field"><span class="field__label">地点</span>
            <input class="field__input" id="f-place" type="text" placeholder="如 3 教 301" value="3 教 301">
          </label>
          <label class="field"><span class="field__label">班级</span>
            <input class="field__input" id="f-cls" type="text" inputmode="numeric" value="2603">
          </label>
        </div>

        <button class="btn btn--primary btn--block" id="btnGen" type="button">生成草稿</button>
        <div id="warnSlot"></div>
      </section>

      <section class="card" id="outCard" hidden>
        <div class="card__head">
          <h2 class="card__title">草稿</h2>
          <span class="badge badge--live" id="srcBadge">本地模板</span>
        </div>
        <div class="preview" id="preview"></div>
        <div style="display:flex;gap:8px;margin-top:12px">
          <button class="btn btn--soft" style="flex:1" id="btnCopy" type="button">复制</button>
          <button class="btn btn--ghost" style="flex:1" id="btnShare" type="button">分享</button>
        </div>
        <p class="card__foot">分享走系统面板；含学生信息的材料请只发给校内同事，不要转发到外部群。</p>
      </section>
    </div>
  `;

  root.querySelectorAll('.tpl').forEach((el) =>
    el.addEventListener('click', () => {
      current = el.dataset.id;
      root.querySelectorAll('.tpl').forEach((x) => x.setAttribute('aria-checked', String(x === el)));
      root.querySelector('#outCard').hidden = true;
    })
  );

  root.querySelector('#btnGen').addEventListener('click', generate);
  root.querySelector('#btnCopy').addEventListener('click', copy);
  root.querySelector('#btnShare').addEventListener('click', share);
}

export function unmount() {
  root = null;
}

function humanDate(iso) {
  if (!iso) return '';
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!m) return iso;
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const week = '日一二三四五六'[d.getDay()];
  return `${d.getMonth() + 1} 月 ${d.getDate()} 日（周${week}）`;
}

function values() {
  const g = (id) => (root.querySelector(id)?.value || '').trim();
  return {
    date: humanDate(g('#f-date')),
    time: g('#f-time'),
    place: g('#f-place'),
    cls: g('#f-cls'),
    total: '',
    actual: '',
  };
}

async function generate() {
  const tpl = demoTemplates.find((t) => t.id === current);
  const v = values();
  const btn = root.querySelector('#btnGen');
  btn.disabled = true;
  btn.textContent = '生成中…';

  let text = '';
  let warnings = tpl.warnings(v);
  let fromApi = false;

  if (hasApi()) {
    try {
      const res = await requestDoc({ template: current, fields: v });
      text = res.text || res.draft || '';
      if (Array.isArray(res.warnings)) warnings = res.warnings;
      fromApi = !!text;
    } catch (err) {
      if (!(err instanceof ApiError)) throw err;
      warnings = [...warnings, `接口未就绪（${err.code}），已改用本地模板生成`];
    }
  }

  if (!text) text = tpl.body(v);

  lastText = text;
  root.querySelector('#preview').textContent = text;
  root.querySelector('#outCard').hidden = false;
  root.querySelector('#srcBadge').textContent = fromApi ? '接口生成' : '本地模板';
  root.querySelector('#srcBadge').className = 'badge ' + (fromApi ? 'badge--live' : 'badge--demo');

  const slot = root.querySelector('#warnSlot');
  slot.innerHTML = warnings.length
    ? `<div class="alert alert--warn"><span class="alert__text">${warnings.map((w) => esc(typeof w === 'string' ? w : w.message || '')).join('<br>')}</span></div>`
    : '';

  btn.disabled = false;
  btn.textContent = '生成草稿';
}

async function copy() {
  if (!lastText) return;
  try {
    await navigator.clipboard.writeText(lastText);
  } catch {
    // 老 WebView 兜底
    const ta = document.createElement('textarea');
    ta.value = lastText;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
  }
  const b = root.querySelector('#btnCopy');
  const old = b.textContent;
  b.textContent = '已复制';
  setTimeout(() => { b.textContent = old; }, 1400);
}

async function share() {
  if (!lastText) return;
  if (navigator.share) {
    try {
      await navigator.share({ title: '材料草稿', text: lastText });
    } catch { /* 用户取消，不处理 */ }
  } else {
    await copy();
    alert('当前浏览器不支持系统分享，已复制到剪贴板');
  }
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

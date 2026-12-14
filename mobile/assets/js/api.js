/**
 * 接口层：与电脑端共用同一套 API（见 docs/mobile.md 的接口契约）
 * - POST /stats  上传 Excel → 统计结果 JSON
 * - POST /doc    选模板 → 生成 docx / 文本草稿
 * - GET  /health 联调探活
 *
 * 移动端特有能力要求：
 * 1) 上传要有真实进度（XHR 才能拿到 upload.onprogress，fetch 不能）
 * 2) 弱网要能超时中断并给出可重试的错误码
 * 3) 没配地址 / 后端没上线时，绝不能白屏 —— 由调用方兜底演示数据
 */

const API_BASE_KEY = 'omega.apiBase';
const TIMEOUT_MS = 15000;

export class ApiError extends Error {
  constructor(message, code) {
    super(message);
    this.name = 'ApiError';
    this.code = code || 'UNKNOWN';
  }
}

export function getApiBase() {
  return (localStorage.getItem(API_BASE_KEY) || '').trim().replace(/\/+$/, '');
}

export function setApiBase(value) {
  const v = (value || '').trim().replace(/\/+$/, '');
  if (v) localStorage.setItem(API_BASE_KEY, v);
  else localStorage.removeItem(API_BASE_KEY);
  return v;
}

export function hasApi() {
  return !!getApiBase();
}

/** 统一把后端可能出现的几种包法抹平成 { columns, rows, caliber, extra } */
export function normalizeStats(raw) {
  const body = raw && raw.data && !Array.isArray(raw.data) ? raw.data : raw;
  if (!body) throw new ApiError('接口返回为空', 'EMPTY');

  let rows = [];
  if (Array.isArray(body)) rows = body;
  else if (Array.isArray(body.table)) rows = body.table;
  else if (Array.isArray(body.rows)) rows = body.rows;
  else if (Array.isArray(body.items)) rows = body.items;

  let columns = [];
  if (Array.isArray(body.columns) && body.columns.length) {
    columns = body.columns.map((c) => (typeof c === 'string' ? c : c.key || c.name || c.title));
  } else if (rows.length && typeof rows[0] === 'object' && !Array.isArray(rows[0])) {
    columns = Object.keys(rows[0]);
  }

  if (!rows.length) throw new ApiError('接口返回 0 条数据，请检查上传文件的口径', 'NO_ROWS');

  // 数组形式的行 → 对象形式，保证渲染时统一
  if (Array.isArray(rows[0])) {
    rows = rows.map((arr) => {
      const obj = {};
      columns.forEach((c, i) => { obj[c] = arr[i]; });
      return obj;
    });
  }

  const summary = Array.isArray(body.summary) ? body.summary : null;

  return {
    columns,
    rows,
    summary,
    caliber: body.caliber || body.note || '',
    caliber_text: body.caliber_text || '',   // 后端若提供纯文案口径，单独透传，优先显示
    total: Number(body.total) || rows.length,
  };
}

/**
 * 上传并统计。用 XHR 以拿到上传进度。
 * @param {File} file
 * @param {{ onProgress?: (ratio:number)=>void }} opts
 */
export function uploadStats(file, opts = {}) {
  const base = getApiBase();
  if (!base) return Promise.reject(new ApiError('还没配置接口地址', 'NO_BASE'));

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', base + '/stats', true);
    xhr.timeout = TIMEOUT_MS;
    xhr.responseType = 'text';

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && opts.onProgress) opts.onProgress(e.loaded / e.total);
    };

    xhr.onload = () => {
      if (xhr.status < 200 || xhr.status >= 300) {
        reject(new ApiError(`接口返回 ${xhr.status}，请董适琦确认 /stats 是否已上线`, 'HTTP_' + xhr.status));
        return;
      }
      let parsed;
      try {
        parsed = JSON.parse(xhr.responseText);
      } catch {
        reject(new ApiError('返回内容不是合法 JSON', 'BAD_JSON'));
        return;
      }
      try {
        if (opts.onProgress) opts.onProgress(1);
        resolve(normalizeStats(parsed));
      } catch (err) {
        reject(err);
      }
    };

    xhr.onerror = () => reject(new ApiError('网络中断，没拿到响应。请检查是否连了校园网', 'NETWORK'));
    xhr.ontimeout = () => reject(new ApiError(`请求超时（${TIMEOUT_MS / 1000}s），网络较弱`, 'TIMEOUT'));
    xhr.onabort = () => reject(new ApiError('已取消上传', 'ABORTED'));

    const form = new FormData();
    form.append('file', file);
    xhr.send(form);
  });
}

/** 生成材料草稿；后端未就绪时抛 NO_BASE，由页面改用本地模板 */
export async function requestDoc(payload) {
  const base = getApiBase();
  if (!base) throw new ApiError('还没配置接口地址', 'NO_BASE');

  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(base + '/doc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: ctrl.signal,
    });
    if (!res.ok) throw new ApiError(`接口返回 ${res.status}`, 'HTTP_' + res.status);
    return await res.json();
  } catch (err) {
    if (err.name === 'AbortError') throw new ApiError('生成超时，稍后重试', 'TIMEOUT');
    if (err instanceof ApiError) throw err;
    throw new ApiError('网络中断，没拿到响应', 'NETWORK');
  } finally {
    clearTimeout(timer);
  }
}

/** 联调探活：设置页里给一个"接口通不通"的即时反馈 */
export async function ping() {
  const base = getApiBase();
  if (!base) return { ok: false, code: 'NO_BASE', message: '未配置地址，当前用演示数据' };
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const res = await fetch(base + '/health', { signal: ctrl.signal, cache: 'no-store' });
    if (!res.ok) return { ok: false, code: 'HTTP_' + res.status, message: `地址可达，但 /health 返回 ${res.status}` };
    return { ok: true, code: 'OK', message: '接口正常' };
  } catch (err) {
    if (err.name === 'AbortError') return { ok: false, code: 'TIMEOUT', message: '5s 内没响应，检查 IP / 端口 / 防火墙' };
    return { ok: false, code: 'NETWORK', message: '连不上，检查是否同一校园网、地址是否带 http://' };
  } finally {
    clearTimeout(timer);
  }
}

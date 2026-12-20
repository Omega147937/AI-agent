// API 层：契约 v1.1（docs/接口契约.md）
// - VITE_API_BASE：后端基址（/stats、/doc、/stats/calibers）
// - VITE_AI_BASE ：AI 独立服务基址（/ask、/kb/search）——不在后端 8000 上
// - 未配置对应基址时走本地 mock，页面始终可跑。
// 契约要点：口径传 id；返回 caliber 对象 + caliber_text；columns 为 [{key,title,type}]，key 用中文列名。

import * as XLSX from 'xlsx'
import { genStudents, genAttendance, genFocusItems, KB } from '../mock/fakeData'
import {
  CALIBERS, DEFAULT_CALIBER, findCaliber, makeColumns,
  computeRosterStats, computeAttendanceStats,
} from '../utils/stats'

const API_BASE = import.meta.env.VITE_API_BASE || ''
const AI_BASE = import.meta.env.VITE_AI_BASE || ''
const delay = (ms) => new Promise((r) => setTimeout(r, ms))

// 统一错误体（契约 §1.6）：按 code 分支，不按 message
function apiError(code, status, message, detail) {
  return Object.assign(new Error(message || code), { code, status, detail })
}

function parseExcel(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      try {
        const wb = XLSX.read(e.target.result, { type: 'array' })
        const ws = wb.Sheets[wb.SheetNames[0]]
        resolve(XLSX.utils.sheet_to_json(ws, { defval: null }))
      } catch (err) {
        reject(apiError('VALIDATION_ERROR', 422, 'Excel 解析失败：' + err.message))
      }
    }
    reader.onerror = () => reject(apiError('VALIDATION_ERROR', 422, '文件读取失败'))
    reader.readAsArrayBuffer(file)
  })
}

// GET /stats/calibers —— 下拉选项唯一来源；接口不存在时回退本地常量
export async function getCalibers() {
  if (API_BASE) {
    try {
      const res = await fetch(`${API_BASE}/stats/calibers`, { headers: { Accept: 'application/json' } })
      if (res.ok) {
        const data = await res.json()
        const list = Array.isArray(data) ? data : (data.calibers || data.results || [])
        if (list.length) return list
      }
      // 404/不可用 → 静默回退，不让页面白屏
    } catch (e) { /* 回退本地常量 */ }
  }
  await delay(60)
  return CALIBERS
}

// POST /stats —— caliber 传 id（默认 attendance_week，本页默认 by_college_class）
export async function postStats({ file, caliber }) {
  const caliberId = caliber || DEFAULT_CALIBER
  const cal = findCaliber(caliberId)

  if (API_BASE) {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('caliber', caliberId) // 只传 id，不传中文标签
    const res = await fetch(`${API_BASE}/stats`, { method: 'POST', body: fd })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw apiError(data.code || 'INTERNAL_ERROR', res.status, data.message || `接口错误 ${res.status}`, data.detail)
    return data
  }

  await delay(450)
  if (!file) throw apiError('EMPTY_FILE', 400, '未选择文件')

  // 考勤族：用内置考勤假数据；名单族：解析上传的 Excel
  let rows
  if (cal.family === 'attendance') {
    rows = genAttendance()
  } else {
    try {
      rows = await parseExcel(file)
    } catch (e) {
      throw e
    }
    if (!rows.length) throw apiError('EMPTY_FILE', 400, '文件为空或没有数据行')
    const need = cal.group.filter((k) => k !== '周次')
    const missing = need.filter((k) => !(k in rows[0]))
    if (missing.length) throw apiError('MISSING_COLUMN', 400, `缺少必要列：${missing.join('、')}`, { missing })
  }

  const table = cal.family === 'attendance'
    ? computeAttendanceStats(rows, cal.group)
    : computeRosterStats(rows, cal.group)
  const keys = cal.family === 'attendance' && cal.group.includes('周次')
    ? ['班级', '周次', '请假', '缺勤', '迟到', '备注']
    : [...cal.group, ...(cal.family === 'attendance' ? ['请假', '缺勤', '迟到'] : ['人数', '平均分', '缺考'])]

  return {
    table,
    columns: makeColumns(keys),
    caliber: { id: cal.id, name: cal.name, description: cal.caliber_text },
    caliber_text: cal.caliber_text,
    rows: table.length,
    warnings: [],
    took_ms: 320,
  }
}

// GET /focus —— 关注页（契约暂无该接口，先走本地；等 W6 与李相君确认后接真实）
export async function getFocus() {
  await delay(300)
  return { list: genFocusItems(), total: 12 }
}

// POST /ask —— AI 独立服务，不在后端 8000；未配 VITE_AI_BASE 时走本地 mock
export async function postAsk(question) {
  if (AI_BASE) {
    const res = await fetch(`${AI_BASE}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw apiError(data.code || 'INTERNAL_ERROR', res.status, data.message || `AI 服务错误 ${res.status}`)
    // 契约 §6：sources 是对象数组；refused 表示拒答
    return {
      answer: data.answer,
      sources: (data.sources || []).map((s) => (typeof s === 'string' ? s : s.source)),
      hit: !data.refused,
      refused: !!data.refused,
    }
  }
  await delay(350)
  if (!question || !question.trim()) throw apiError('VALIDATION_ERROR', 422, '问题不能为空')
  const hit = KB.find((k) => question.includes(k.q.slice(0, 6)) || k.q.includes(question.slice(0, 4)))
  if (hit) return { answer: hit.a, sources: [hit.source], hit: true, refused: false }
  return { answer: '未找到相关资料，无法回答。建议咨询学工处或查阅校发文件原文。', sources: [], hit: false, refused: true }
}

// POST /doc —— 契约 v1.1：入参 {template, fields}；warnings 为对象数组取 message
export async function postDoc({ template, fields }) {
  if (API_BASE) {
    const res = await fetch(`${API_BASE}/doc`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ template, fields, format: 'text' }),
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw apiError(data.code || 'INTERNAL_ERROR', res.status, data.message || `接口错误 ${res.status}`)
    return data
  }
  await delay(350)
  if (!fields || typeof fields !== 'object') throw apiError('VALIDATION_ERROR', 422, 'fields 必须是对象')
  const warnings = []
  if (!fields.deadline) warnings.push({ field: 'deadline', level: 'warn', message: '未填截止时间' })
  if (!fields.audience) warnings.push({ field: 'audience', level: 'warn', message: '未填参加对象' })
  const title = fields.title || (template === 'minutes' ? '学生工作会议纪要' : '关于开展学生工作的通知')
  const points = Array.isArray(fields.points) ? fields.points.join('、') : (fields.points || '')
  const body = `${title}\n\n${fields.audience || ''}：\n${points}\n\n${fields.issuer || '学生工作办公室'}\n2026年12月`
  return { draft: body, template, warnings, file: null }
}

// 前端把结果导出为 Excel / CSV —— columns 为 [{key,title,type}]，按 key 取值、title 作表头
export function downloadTable(table, columns, format = 'xlsx') {
  const keys = (columns || []).map((c) => (typeof c === 'string' ? c : c.key))
  const header = (columns || []).map((c) => (typeof c === 'string' ? c : c.title))
  const data = table.map((row) => Object.fromEntries(keys.map((k, i) => [header[i], row[k]])))
  const ws = XLSX.utils.json_to_sheet(data, { header })
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '统计结果')
  XLSX.writeFile(wb, format === 'csv' ? 'stats.csv' : 'stats.xlsx', { bookType: format === 'csv' ? 'csv' : 'xlsx' })
}

// 生成可下载的假 Excel（名单族口径示例）
export function downloadFakeExcel() {
  const rows = genStudents(200, 42).map(({ 缺考, ...r }) => r)
  const ws = XLSX.utils.json_to_sheet(rows)
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '学生数据')
  XLSX.writeFile(wb, 'fake-students.xlsx', { bookType: 'xlsx' })
}

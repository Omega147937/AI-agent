// 本地 mock 服务：模拟 后端 /stats、/ask、/doc 三个接口
// 契约字段固定（docs/api.md 为唯一契约），前端按 mock 先行开发。
// 用 VITE_API_BASE 决定走 mock 还是真实后端；未配置即走 mock。

import * as XLSX from 'xlsx'
import { genStudents, genFocusItems, KB } from '../mock/fakeData'
import { computeStats } from '../utils/stats'

const USE_MOCK = !import.meta.env.VITE_API_BASE

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

// 解析上传的 Excel → JSON（也支持直接用内置假数据）
function parseExcel(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      try {
        const wb = XLSX.read(e.target.result, { type: 'array' })
        const ws = wb.Sheets[wb.SheetNames[0]]
        resolve(XLSX.utils.sheet_to_json(ws, { defval: null }))
      } catch (err) {
        reject(new Error('Excel 解析失败：' + err.message))
      }
    }
    reader.onerror = () => reject(new Error('文件读取失败'))
    reader.readAsArrayBuffer(file)
  })
}

export async function postStats({ file, caliber }) {
  if (!USE_MOCK) {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('caliber', caliber)
    const res = await fetch(`${import.meta.env.VITE_API_BASE}/stats`, { method: 'POST', body: fd })
    if (!res.ok) throw new Error(`接口错误 ${res.status}`)
    return res.json()
  }

  await delay(450) // 模拟网络耗时，便于看到 loading 态
  if (!file) throw Object.assign(new Error('未选择文件'), { code: 400 })
  let rows
  try {
    rows = await parseExcel(file)
  } catch (e) {
    throw Object.assign(new Error(e.message), { code: 400 })
  }
  if (!rows.length) throw Object.assign(new Error('文件为空或没有数据行'), { code: 400 })
  const need = ['学院', '班级', '成绩']
  const missing = need.filter((k) => !(k in rows[0]))
  if (missing.length) throw Object.assign(new Error(`缺少必要列：${missing.join('、')}`), { code: 400 })

  const groupKeys = caliber === '学院+班级' ? ['学院', '班级'] : [caliber]
  const table = computeStats(rows, groupKeys)
  return {
    table,
    columns: [...groupKeys, '人数', '平均分', '缺考', '请假'],
    caliber,
    total: rows.length,
  }
}

export async function getFocus() {
  await delay(300)
  return { list: genFocusItems(), total: 12 }
}

export async function postAsk(question) {
  await delay(350)
  if (!question || !question.trim()) throw Object.assign(new Error('问题不能为空'), { code: 400 })
  const hit = KB.find((k) => question.includes(k.q.slice(0, 6)) || k.q.includes(question.slice(0, 4)))
  if (hit) return { answer: hit.a, sources: [hit.source], hit: true }
  return {
    answer: '未检索到相关规定，建议补充关键词或咨询学院教务。',
    sources: [],
    hit: false,
  }
}

export async function postDoc({ type, points }) {
  await delay(350)
  if (!points || !points.trim()) throw Object.assign(new Error('请填写要点'), { code: 400 })
  const warnings = []
  if (!points.includes('时间')) warnings.push('缺少时间')
  if (!points.includes('地点')) warnings.push('缺少地点')
  if (!points.includes('对象')) warnings.push('缺少参加对象')
  const title = type === '通知' ? '关于开展学生工作的通知' : '学生工作会议纪要'
  const body = `${title}\n\n${points}\n\n请相关同学知悉并按时参加。\n\n学生工作办公室\n2026年12月`
  return { draft: body, warnings }
}

// 前端把结果导出为 Excel / CSV
export function downloadTable(table, columns, format = 'xlsx') {
  const ws = XLSX.utils.json_to_sheet(table, { header: columns })
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '统计结果')
  if (format === 'csv') {
    XLSX.writeFile(wb, 'stats.csv', { bookType: 'csv' })
  } else {
    XLSX.writeFile(wb, 'stats.xlsx', { bookType: 'xlsx' })
  }
}

// 生成可下载的假 Excel（供没有数据的人走一遍流程）
export function downloadFakeExcel() {
  const rows = genStudents(200, 42).map(({ 缺考, ...r }) => r)
  const ws = XLSX.utils.json_to_sheet(rows)
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '学生数据')
  XLSX.writeFile(wb, 'fake-students.xlsx', { bookType: 'xlsx' })
}

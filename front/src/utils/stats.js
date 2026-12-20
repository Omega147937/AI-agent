// 口径清单（契约 v1.1 §7，冻结）
// 铁律：前端一律传口径 id（小写英文），不传中文标签。
// 下拉选项优先来自 GET /stats/calibers；接口不可用时回退到这里。
export const CALIBERS = [
  {
    id: 'by_college_class',
    name: '名单统计（学院+班级）',
    caliber_text: '按「学院 + 班级」汇总，口径：人数按学号去重、平均分不含缺考、缺考单独计数',
    family: 'roster', group: ['学院', '班级'],
  },
  {
    id: 'by_class',
    name: '名单统计（按班级）',
    caliber_text: '按「班级」汇总，口径：人数按学号去重、平均分不含缺考、缺考单独计数',
    family: 'roster', group: ['班级'],
  },
  {
    id: 'by_college',
    name: '名单统计（按学院）',
    caliber_text: '按「学院」汇总，口径：人数按学号去重、平均分不含缺考、缺考单独计数',
    family: 'roster', group: ['学院'],
  },
  {
    id: 'attendance_week',
    name: '考勤周报（班级+周次）',
    caliber_text: '按「班级 + 周次」汇总，口径：请假、缺勤、迟到分别计数，不合并',
    family: 'attendance', group: ['班级', '周次'],
  },
  {
    id: 'attendance_by_class',
    name: '考勤汇总（按班级）',
    caliber_text: '按「班级」汇总，口径：请假、缺勤、迟到分别计数，不合并',
    family: 'attendance', group: ['班级'],
  },
]

// 默认口径：名单族（与示例 Excel 的表头一致，上传后可直接跑通）
export const DEFAULT_CALIBER = 'by_college_class'

export function findCaliber(id) {
  return CALIBERS.find((c) => c.id === id) || CALIBERS[0]
}

// 构造契约 v1.1 的 columns：[{key,title,type}]，key 用中文列名，title 作展示别名
export function makeColumns(keys) {
  const numeric = ['人数', '平均分', '请假', '缺勤', '迟到', '缺考']
  return keys.map((k) => ({ key: k, title: k, type: numeric.includes(k) ? 'integer' : 'string' }))
}

// 名单族统计（契约 §7.2）
export function computeRosterStats(rows, groupKeys = ['学院', '班级']) {
  const groups = new Map()
  const absent = (v) => v === null || v === undefined || v === '' || v === '缺考' || v === 'absent'
  for (const r of rows) {
    const key = groupKeys.map((k) => r[k] ?? '未知').join(' / ')
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(r)
  }
  const table = []
  for (const [key, list] of groups) {
    const parts = key.split(' / ')
    const row = {}
    groupKeys.forEach((k, i) => (row[k] = parts[i]))
    // 人数 = 学号去重计数（不是行数）
    row.人数 = new Set(list.map((r) => r.学号).filter(Boolean)).size || list.length
    // 平均分 = 成绩算术平均，缺考不计入分母；0–100 之外的脏数据剔除
    const scores = list.map((r) => r.成绩).filter((v) => !absent(v) && !Number.isNaN(Number(v)))
      .map(Number).filter((v) => v >= 0 && v <= 100)
    row.平均分 = scores.length ? Math.round((scores.reduce((s, v) => s + v, 0) / scores.length) * 10) / 10 : 0
    row.缺考 = list.filter((r) => absent(r.成绩)).length
    table.push(row)
  }
  return table.sort((a, b) =>
    (a.学院 || '').localeCompare(b.学院 || '', 'zh-CN') || (a.班级 || '').localeCompare(b.班级 || '', 'zh-CN'))
}

// 考勤族统计（契约 §7.1）：请假 / 缺勤 / 迟到分别计数，互不折算
export function computeAttendanceStats(rows, groupKeys = ['班级', '周次']) {
  const groups = new Map()
  for (const r of rows) {
    const key = groupKeys.map((k) => r[k] ?? '未知').join(' / ')
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(r)
  }
  const table = []
  for (const [key, list] of groups) {
    const parts = key.split(' / ')
    const row = {}
    groupKeys.forEach((k, i) => (row[k] = parts[i]))
    const sum = (k) => list.reduce((s, r) => s + (Number(r[k]) || 0), 0)
    row.请假 = sum('请假'); row.缺勤 = sum('缺勤'); row.迟到 = sum('迟到')
    if (groupKeys.includes('周次')) row.备注 = '—'
    table.push(row)
  }
  return table.sort((a, b) =>
    (a.班级 || '').localeCompare(b.班级 || '', 'zh-CN') || (a.周次 || '').localeCompare(b.周次 || '', 'zh-CN'))
}

// 兼容旧调用
export const computeStats = computeRosterStats

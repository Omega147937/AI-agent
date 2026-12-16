// 按口径统计（对应 A3.1 pandas groupby 的前端等价实现）
// 口径：按 学院 + 班级 统计 人数 / 平均分 / 缺考人数 / 请假人数

export const CALIBERS = [
  { key: '学院+班级', label: '按学院 + 班级', group: ['学院', '班级'] },
  { key: '学院', label: '按学院', group: ['学院'] },
  { key: '班级', label: '按班级', group: ['班级'] },
]

export function computeStats(rows, groupKeys = ['学院', '班级']) {
  const groups = new Map()
  for (const r of rows) {
    const key = groupKeys.map((k) => r[k] ?? '未知').join(' / ')
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(r)
  }
  const table = []
  for (const [key, list] of groups) {
    const scored = list.filter((r) => r.成绩 !== null && r.成绩 !== undefined && r.成绩 !== '')
    const avg = scored.length ? scored.reduce((s, r) => s + Number(r.成绩), 0) / scored.length : 0
    const parts = key.split(' / ')
    const row = {}
    groupKeys.forEach((k, i) => (row[k] = parts[i]))
    row.人数 = list.length
    row.平均分 = Math.round(avg * 10) / 10
    row.缺考 = list.filter((r) => Number(r.缺考) === 1 || r.成绩 === null || r.成绩 === '').length
    row.请假 = list.filter((r) => Number(r.请假) === 1).length
    table.push(row)
  }
  return table.sort((a, b) => (a.学院 || a.班级 || '').localeCompare(b.学院 || b.班级 || '', 'zh-CN'))
}

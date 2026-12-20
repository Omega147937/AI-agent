// 假数据生成（对应 A3.1 / A7.1）：姓名 / 学号 / 学院 / 班级 / 成绩 / 请假
// 全部为虚构数据，不含真实姓名 / 学号 / 手机号。

const XING = '赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张'
const MING = ['子轩', '雨桐', '浩然', '欣怡', '思远', '若曦', '嘉豪', '梓涵', '一鸣', '梦洁', '宇航', '诗涵']
const COLLEGES = [
  { name: '计算机学院', classes: ['计科2301', '计科2302', '软工2301'] },
  { name: '经管学院', classes: ['会计2301', '工商2301'] },
  { name: '文学院', classes: ['汉语言2301', '新闻2301'] },
]

function pick(arr, i) {
  return arr[i % arr.length]
}

// 可复现的伪随机（同一 seed 结果一致，便于抽查复核）
function seeded(seed) {
  let s = seed >>> 0
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0
    return s / 4294967296
  }
}

export function genStudents(n = 200, seed = 42) {
  const rand = seeded(seed)
  const rows = []
  for (let i = 0; i < n; i++) {
    const college = pick(COLLEGES, Math.floor(rand() * COLLEGES.length))
    const className = pick(college.classes, Math.floor(rand() * college.classes.length))
    const xing = pick([...XING], Math.floor(rand() * XING.length))
    const ming = pick(MING, Math.floor(rand() * MING.length))
    const score = Math.round(rand() * 100)
    // 缺考：成绩为空；请假：随机 0 或 1
    const absent = rand() < 0.08
    rows.push({
      学号: `2023${String(100000 + i).slice(-6)}`,
      姓名: absent ? `${xing}${ming}` : `${xing}${ming}`,
      学院: college.name,
      班级: className,
      成绩: absent ? null : score,
      请假: rand() < 0.15 ? 1 : 0,
      缺考: absent ? 1 : 0,
    })
  }
  return rows
}

// 考勤族假数据（契约 §7.1）：班级 / 周次 / 请假 / 缺勤 / 迟到
export function genAttendance(seed = 7) {
  const rand = seeded(seed)
  const classes = ['计科2301', '计科2302', '软工2301', '会计2301', '汉语言2301']
  const weeks = ['W3', 'W4', 'W5']
  const rows = []
  for (const className of classes) {
    for (const week of weeks) {
      rows.push({
        班级: className,
        周次: week,
        请假: Math.floor(rand() * 5),
        缺勤: Math.floor(rand() * 3),
        迟到: Math.floor(rand() * 4),
      })
    }
  }
  return rows
}

// 关注页假数据：请假到期 / 通报 / 晚归
export function genFocusItems() {
  const students = genStudents(40, 7)
  const types = ['请假到期', '通报', '晚归', '考勤异常']
  const reasons = {
    '请假到期': (s) => `${s.姓名} 的请假将于明天到期，需确认是否返校。`,
    '通报': (s) => `${s.姓名} 所在 ${s.班级} 有校纪通报，需跟进谈话。`,
    '晚归': (s) => `${s.姓名} 昨晚 23:40 晚归，连续第 2 次。`,
    '考勤异常': (s) => `${s.姓名} 本周 ${s.班级} 考勤缺勤 2 次。`,
  }
  return students.slice(0, 12).map((s, i) => {
    const type = pick(types, i)
    return {
      id: i + 1,
      姓名: s.姓名,
      学号: s.学号,
      学院: s.学院,
      班级: s.班级,
      类型: type,
      日期: `2026-12-${String(12 + (i % 2)).padStart(2, '0')}`,
      依据: `${type}｜${reasons[type](s)}`,
      来源: i % 3 === 0 ? '考勤系统' : i % 3 === 1 ? '学工通报' : '请假记录',
    }
  })
}

// 校情问答假数据（带来源）
export const KB = [
  { q: '请假超过几天需要学院审批？', a: '根据《学生管理规定》，请假 3 天及以上需学院审批，1—3 天由辅导员审批。', source: '《学生管理规定》第 12 条' },
  { q: '晚归几次会被通报？', a: '一周内晚归 2 次及以上，或一个月累计 3 次，纳入通报名单。', source: '《宿舍管理办法》第 8 条' },
  { q: '奖学金评定成绩占比多少？', a: '综合测评中学业成绩占 70%，综合素质占 30%。', source: '《奖学金评定细则》' },
  { q: '考试周请假怎么处理？', a: '考试周原则上不批准事假；病假需提供二级甲等及以上医院证明。', source: '《考场规则》第 5 条' },
  { q: '申诉的时限是多久？', a: '学生对处理决定有异议，可在收到决定之日起 5 个工作日内提出书面申诉。', source: '《学生申诉办法》第 9 条' },
]

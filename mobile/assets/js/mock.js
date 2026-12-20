/**
 * 演示数据：后端 /stats、/doc 还没上线时，手机端先用这份跑通链路。
 * 页面上凡是拿到这份数据，都会打「演示数据」标，不会假装是真的。
 */

export const demoStats = {
  caliber: '按「班级 + 周次」汇总，口径：请假、缺勤、迟到分别计数，不合并',
  columns: ['班级', '周次', '请假', '缺勤', '迟到', '备注'],
  rows: [
    { 班级: '计算机类2603', 周次: 'W3', 请假: 2, 缺勤: 1, 迟到: 0, 备注: '缺勤 1 人已联系' },
    { 班级: '计算机类2603', 周次: 'W4', 请假: 3, 缺勤: 0, 迟到: 1, 备注: '—' },
    { 班级: '计算机类2604', 周次: 'W3', 请假: 1, 缺勤: 2, 迟到: 0, 备注: '缺勤 2 人待核实' },
    { 班级: '计算机类2604', 周次: 'W4', 请假: 0, 缺勤: 1, 迟到: 2, 备注: '迟到集中在周一早课' },
    { 班级: '计算机类2605', 周次: 'W4', 请假: 2, 缺勤: 0, 迟到: 0, 备注: '—' },
    { 班级: '计算机类2606', 周次: 'W3', 请假: 0, 缺勤: 1, 迟到: 1, 备注: '—' },
  ],
  total: 6,
};

/**
 * 关注页示例数据（R2.4）——按「天」组织，日期相对今天生成，任何一天打开都有内容可看。
 * 三个依据固定为：请假 / 通报 / 考勤（缺的写「无」，不造第四个字段）。
 * 后端还没有 /follow 契约，接接口时把这个函数换成返回值即可，字段结构不变。
 */
export function demoFollowDays() {
  const day = (offset) => {
    const d = new Date();
    d.setDate(d.getDate() + offset);
    const p = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  };
  const person = (name, cls, leave, notice, attend) => ({
    name,
    cls,
    reasons: {
      leave,
      notice,
      attend,
    },
  });

  return [
    {
      date: day(0),
      items: [
        person(
          '张景态',
          '计算机类2603',
          '本周一、周二连续请假 2 天（病假，已交假条）',
          '无',
          '本周出勤 3/5，缺 2 次'
        ),
        person(
          '朱沁龙',
          '计算机类2603',
          '无',
          '宿舍卫生通报 1 次',
          '本周出勤 3/5，晚自习缺勤 1 次未补假条'
        ),
        person(
          '欧世国',
          '计算机类2604',
          '无',
          '无',
          '本周一早课迟到 1 次，其余全勤'
        ),
      ],
    },
    {
      date: day(-1),
      items: [
        person(
          '周君昊',
          '计算机类2604',
          '事假 1 次（已备案）',
          '无',
          '本周出勤 5/5'
        ),
        person(
          '陈嘉禾',
          '计算机类2605',
          '无',
          '晚归通报 1 次',
          '本周出勤 5/5'
        ),
      ],
    },
    {
      date: day(-2),
      items: [
        person(
          '王梓涵',
          '计算机类2606',
          '病假 1 天（已交条）',
          '无',
          '本周出勤 4/5'
        ),
      ],
    },
  ];
}

export const demoTemplates = [
  {
    id: 'notice',
    name: '通知',
    desc: '面向全班的简短通知，可直接发群',
    body: (v) => {
      const when = [v.date, v.time].filter(Boolean).join(' ') || '（时间待定）';
      const where = v.place || '（地点待定）';
      return (
        `【通知】${v.date} 晚点名安排\n\n` +
        `各位同学：\n` +
        `本周晚点名定于 ${when}，地点 ${where}。\n` +
        `请提前 5 分钟到位，因故不能参加者须提前向辅导员请假。\n\n` +
        `计算机类${v.cls}班`
      );
    },
    fields: ['date', 'time', 'place', 'cls'],
    warnings: (v) => {
      const w = [];
      if (!v.time) w.push('缺「时间」，正文里写成「时间待定」，发之前补上');
      if (!v.place) w.push('缺「地点」，正文里写成「地点待定」，发之前补上');
      return w;
    },
  },
  {
    id: 'minutes',
    name: '纪要',
    desc: '班会后整理成纪要，方便存档',
    body: (v) =>
      `【班会纪要】${v.date}\n\n` +
      `一、时间地点\n${v.date} ${v.time || '（时间待补）'}，${v.place || '（地点待补）'}\n\n` +
      `二、到会情况\n应到 ${v.total || '—'} 人，实到 ${v.actual || '—'} 人。\n\n` +
      `三、议定事项\n1. \n2. \n\n` +
      `记录人：${v.cls} 班委`,
    fields: ['date', 'time', 'place', 'cls', 'total', 'actual'],
    warnings: (v) => {
      const w = [];
      if (!v.total || !v.actual) w.push('缺「应到/实到」，纪要里会是「—」');
      w.push('议定事项为空白占位，发送前请补齐');
      return w;
    },
  },
];

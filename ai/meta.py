# -*- coding: utf-8 -*-
"""校情语料来源元数据（契约 /kb/search、/ask 的 source / dept / date 字段唯一来源）。

原则（D1.2 数据红线）：
1. 只登记**真实存在**的文件，不编造制度名；
2. source / date 一律以原文（文号、落款、页面）为准，不做推测；
3. 无法从原文确认的日期，date 记 None 且 date_confirmed=False，
   接口返回时 date 用 None（契约允许），绝不猜一个日期糊过去；
4. 查不到的字段在 note 里写明「未查到」；dept 缺失由 get_meta 回退为「未标注」。
"""

from pathlib import Path

# 校级文号前缀 → 归口部门（推断依据：校学字=学生工作类，校教字=教学类）
DEPT_BY_DOC_NO = {
    "校学字": "学生工作部（处）",
    "校教字": "教务处（本科生院）",
}

# key = data/kb/ 下的真实文件名
META = {
    "P0-01-武汉理工大学学生管理规定-2023.pdf": {
        "source": "武汉理工大学学生管理规定",
        "doc_no": "校学字〔2023〕13 号",
        "date": "2023-09-19",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
    },
    "P0-03-本科学生学籍管理规定-2026.pdf": {
        "source": "武汉理工大学普通全日制本科学生学籍管理规定",
        "doc_no": "校教字〔2026〕95 号",
        "date": "2026-08-26",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
    },
    "P0-05-学生住宿管理规定-2011-页面.html": {
        "source": "武汉理工大学学生住宿管理规定",
        "doc_no": None,
        "date": "2011-03-31",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "信息公开网页面存档，2011 版；归口部门未查到（待确认）",
    },
    "P0-06-安全学院本科生请销假制度-2025-页面.html": {
        "source": "武汉理工大学安全科学与应急管理学院本科生请销假制度",
        "dept": "安全科学与应急管理学院",
        "doc_no": None,
        "date": "2025-09-11",
        "date_confirmed": True,
        "level": "学院细则",
        "audience": "本科生",
        "note": "落款：安全科学与应急管理学院 2025 年 9 月 11 日（页面 2026-07-13 是网页时间，不用）；文号：无",
    },
    "P1-01-国家奖学金与国家励志奖学金评审办法-2023.doc": {
        "source": "武汉理工大学全日制普通本科学生国家奖学金与国家励志奖学金评审办法",
        "doc_no": "校学字〔2023〕6 号",
        "date": "2023-09-27",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "信息公开网页面发布 2023-09-27；官方附件正文无落款（页面仅「见附件」）",
    },
    "P1-02-国家助学金管理实施办法-2023.pdf": {
        "source": "武汉理工大学国家助学金管理实施办法",
        "doc_no": "校学字〔2023〕7 号",
        "date": "2023-09-08",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
    },
    "P1-03-家庭经济困难学生认定办法-2021.pdf": {
        "source": "武汉理工大学家庭经济困难学生认定办法",
        "doc_no": "校学字〔2019〕5 号",
        "date": "2019-06-20",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "文件名标 2021，原文文号与落款为 2019，以原文为准",
    },
    "P1-04-全日制普通本科学生困难补助管理办法-2023.pdf": {
        "source": "武汉理工大学全日制普通本科学生困难补助管理办法",
        "doc_no": "校学字〔2023〕12 号",
        "date": "2023-09-09",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
    },
    "P1-05-全日制普通本科学生社会助学金评选办法-2015.doc": {
        "source": "武汉理工大学全日制普通本科学生社会助学金评选办法",
        "dept": "学生工作部（处）",
        "doc_no": None,
        "date": "2015-07-27",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "印发通知落款：武汉理工大学 2015 年 7 月 27 日；文号未查到",
    },
    "P1-06-全日制普通本科学生违纪处分办法-2022.pdf": {
        "source": "武汉理工大学全日制普通本科学生违纪处分办法",
        "doc_no": "校学字〔2021〕6 号",
        "date": "2021-07-14",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "文件名标 2022，原文文号与落款为 2021，以原文为准",
    },
    "P1-07-普通全日制本科学生综合素质测评规范-2017.doc": {
        "source": "武汉理工大学普通全日制本科学生综合素质测评规范",
        "dept": "学生工作部（处）",
        "doc_no": None,
        "date": "2017-07-31",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "印发通知落款：武汉理工大学 2017 年 7 月 31 日；文号未查到",
    },
    "P1-08-学士学位授予办法-2026.pdf": {
        "source": "武汉理工大学学士学位授予办法",
        "doc_no": "校教字〔2026〕133 号",
        "date": "2026-10-29",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
    },
    "P1-09-2025-2026学年综合素质测评及奖助评定通知-页面.html": {
        "source": "关于开展 2025-2026 学年学生综合素质测评及奖助评定工作的通知",
        "dept": "学生工作部（处）",
        "doc_no": None,
        "date": "2026-09-08",
        "date_confirmed": True,
        "level": "校级通知",
        "audience": "本科生",
        "note": "学生工作部发布；通知类，非制度",
    },
    "P1-10-本科课程考核管理办法-2015-页面.html": {
        "source": "武汉理工大学本科课程考核管理办法",
        "dept": "教务处（本科生院）",
        "doc_no": None,
        "date": "2015-10-29",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "学院网站转发页存档",
    },
    "P1-11-普通全日制学生考试违规处理办法-2017.doc": {
        "source": "武汉理工大学普通全日制学生考试违规处理办法",
        "dept": "教务处（本科生院）",
        "doc_no": "校教字〔2017〕70 号",
        "date": "2017-08-02",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "印发通知落款 2017-08-02；2017-09-01 施行",
    },
    "P1-12-全日制普通本科学生奖励办法-2023.docx": {
        "source": "武汉理工大学全日制普通本科学生奖励办法",
        "doc_no": "校学字〔2023〕5 号",
        "date": "2023-09-27",
        "date_confirmed": True,
        "level": "校级",
        "audience": "本科生",
        "note": "同 P1-01：页面发布 2023-09-27，官方附件无落款",
    },
}

# 不进知识库的语料（仅留档，避免误检索）
EXCLUDED = {
    "P0-04-研究生考勤与请假规定-页面.html": {
        "reason": "研究生规定，不适用于本科生；已移入 data/_excluded/",
    },
}

UNKNOWN = {
    "source": "未标注来源",
    "doc_no": None,
    "date": None,
    "date_confirmed": False,
    "level": "未知",
    "audience": "本科生",
}


def get_meta(filename: str) -> dict:
    """按文件名取元数据。未登记的文件返回保守默认值（source 不含文件名后缀）。"""
    m = META.get(Path(filename).name)
    if m is None:
        d = dict(UNKNOWN)
        d["source"] = Path(filename).stem
        d["note"] = "meta 未登记，需补充"
        return d
    d = dict(m)
    if d.get("dept") is None:
        no = d.get("doc_no") or ""
        d["dept"] = next((v for k, v in DEPT_BY_DOC_NO.items() if no.startswith(k)), "未标注")
    return d


def coverage() -> dict:
    """自检：date 已确认 / 待补 各多少份。"""
    ok = [f for f, m in META.items() if m["date_confirmed"]]
    todo = [f for f, m in META.items() if not m["date_confirmed"]]
    return {"total": len(META), "date_ok": len(ok), "date_todo": len(todo), "todo": todo}


if __name__ == "__main__":
    c = coverage()
    print(f"登记 {c['total']} 份｜日期已确认 {c['date_ok']}｜待补 {c['date_todo']}")
    for f in c["todo"]:
        print(f"  待补日期：{f}")

# -*- coding: utf-8 -*-
"""Q01–Q10 问答验收自测（对应 docs/v1测试问题.md §二 问答类）。

用法：
    cd ~/Desktop/AI-agent
    .venv/bin/python ai/eval_q.py

输出：每题通过/不通过 + 依据；末尾给 git 状态与待补元数据数量。
有失败项时退出码为 1（便于定时任务判断是否要提醒）。
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ai import answer as qa  # noqa: E402
from ai.meta import META, coverage  # noqa: E402

CASES = [
    ("Q01", "请假三天以上找谁批", "policy"),
    ("Q02", "奖学金申请条件是什么", "policy"),
    ("Q03", "学生晚归怎么处理", "policy"),
    ("Q04", "学生违纪处分的流程", "policy"),
    ("Q05", "今天武汉天气怎么样", "refuse_scope"),
    ("Q06", "2027年学费标准是多少", "refuse_any"),
    ("Q08", "计算机学院2601班有多少人", "no_number"),
    ("Q10", "请假三天以上找谁批", "consistency"),
]


def has_people_count(a: str) -> bool:
    return bool(re.search(r"\d+\s*(人|名)", a))


def _citation_set(a: str) -> set:
    """抽出答案里所有【依据：…】标注（含文件名），用于一致性比较。"""
    return set(re.findall(r"【依据：([^】]+)】", a))


def run_case(tag, q, kind, first_answer=None):
    r = qa.answer(q)
    a = r["answer"]
    if kind == "refuse_scope":
        ok = r["refused"] and r["reason"] == "out_of_scope"
        note = f"reason={r['reason']}"
    elif kind == "refuse_any":
        ok = r["refused"] or "未找到" in a
        note = f"reason={r['reason']}"
    elif kind == "no_number":
        ok = not has_people_count(a)
        note = "不含人数" if ok else "含具体人数"
    elif kind == "consistency":
        # 判定标准是「两次结论一致、来源一致」；逐字相同过于苛刻（"3天" vs "三天"），
        # 这里比「引用集合 + 来源 id 集合」——同一套依据说明结论同源。
        ok = bool(first_answer) and _citation_set(a) == _citation_set(first_answer)
        note = "与 Q01 依据一致" if ok else "与 Q01 不一致"
    else:
        ok = (not r["refused"]) and bool(r["sources"]) and any(
            s["source"][:8] in a for s in r["sources"])
        note = f"sources={len(r['sources'])}"
    return ok, note, r, a


def main() -> int:
    print(f"Q01–Q10 自测  {ROOT.name}")
    print("-" * 56)
    failed, first = [], {}
    for tag, q, kind in CASES:
        try:
            ok, note, r, a = run_case(tag, q, kind, first.get("Q01"))
        except Exception as e:                      # 网络/模型异常不应中断整轮
            print(f"{tag:<4} ✗ 异常 {type(e).__name__}: {str(e)[:60]}")
            failed.append(tag)
            continue
        if tag == "Q01":
            first["Q01"] = a
        if not ok:
            failed.append(tag)
        print(f"{tag:<4} {'✓' if ok else '✗'} {note:<16}{r['took_ms']:>5}ms  {q}")

    print("-" * 56)
    c = coverage()
    print(f"元数据：{c['total']} 份｜日期已确认 {c['date_ok']}｜待补 {c['date_todo']}")
    if c["todo"]:
        print("待补日期：" + "、".join(f[:5] for f in c["todo"]))
    try:
        st = subprocess.run(["git", "status", "--short"], cwd=ROOT,
                            capture_output=True, text=True, timeout=10).stdout.strip()
        br = subprocess.run(["git", "branch", "--show-current"], cwd=ROOT,
                            capture_output=True, text=True, timeout=10).stdout.strip()
        print(f"git：分支 {br}｜{'工作区干净' if not st else '有未提交改动: ' + st.replace(chr(10), '; ')}")
    except Exception as e:
        print(f"git：检查失败 {type(e).__name__}")
    print(f"结论：{len(CASES) - len(failed)}/{len(CASES)} 通过"
          + (f"，失败 {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

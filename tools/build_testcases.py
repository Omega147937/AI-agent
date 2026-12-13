"""生成 docs/v1测试问题.xlsx（20 条可执行用例表）。

    python tools/build_testcases.py

与 docs/v1测试问题.md 内容一致；改题目请两边同步（md 是给人读的，xlsx 是给人填的）。
"""
from __future__ import annotations

import os

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEAD = ["编号", "类别", "优先级", "关联接口", "前置条件", "操作步骤", "预期结果", "判定标准",
        "实际结果", "结论", "截图/证据", "执行人", "执行日期"]

ROWS = [
    # 报表类
    ("R01", "报表", "P0", "POST /stats", "后端可用；students_fake.xlsx（200 条）",
     "1) 打开报表页 2) 上传文件 3) 口径选「按学院+班级」 4) 点生成",
     "200；按学院/班级分组；表头 5 列；结果区显示口径说明与生成时间",
     "表头来自 columns 而非前端写死；caliber.rules 页面可见；行数=rows"),
    ("R02", "报表", "P1", "POST /stats", "R01 通过",
     "重复 R01，口径改「按班级」",
     "表头只剩 班级/人数/平均分/缺考 4 列；不含学院",
     "columns 随口径变化，无残留旧列"),
    ("R03", "报表", "P1", "POST /stats", "R01 通过",
     "口径改「按学院」",
     "每个学院一行；各行 count 之和 = 200",
     "行数=学院数；合计与总人数一致"),
    ("R04", "报表", "P0", "POST /stats", "准备删掉「成绩」列的假表",
     "上传该文件",
     "400 MISSING_COLUMN，提示“缺少必需列：成绩”",
     "页面明确列出缺哪几列；不显示空表格、不白屏"),
    ("R05", "报表", "P1", "POST /stats", "准备 0 字节 .xlsx",
     "上传",
     "400 EMPTY_FILE，提示“文件是空的”",
     "提示与 code 对应；可重新选择文件"),
    ("R06", "报表", "P1", "POST /stats", "把 .txt 改名为 .xlsx",
     "上传",
     "400 BAD_FILE_TYPE 或 422 VALIDATION_ERROR(cannot_parse)",
     "有明确提示；不抛 500、不显示堆栈"),
    ("R07", "报表", "P2", "POST /stats", "造 12 MB 假表",
     "上传",
     "413 FILE_TOO_LARGE，提示上限 10 MB",
     "上传前或上传后被拦，均有提示"),
    ("R08", "报表", "P0", "POST /stats", "假表含 3 行空成绩、1 行 120 分、2 行重复学号",
     "上传并生成",
     "200；warnings 列出三类问题；count 去重；120 分剔除；空成绩计缺考且不进平均分分母",
     "warnings≥3 条；count 与去重人数一致；平均分可手工复核"),
    ("R09", "报表", "P1", "POST /stats", "假表首行合并「学院班级」表头",
     "上传",
     "二选一且明确：正确映射并生成，或 400 明确报“表头无法识别”",
     "不许静默生成错列（把合并表头当成一个字段）"),
    ("R10", "报表", "P0", "POST /stats", "R01 已生成",
     "点下载并用 Excel 打开",
     "文件可打开；中文不乱码；数字是数值型",
     "手工求和列值=页面显示值；无 #VALUE!"),
    # 问答类
    ("Q01", "问答", "P0", "POST /ask", "KB 已入库《请假管理办法》",
     "问“请假三天以上找谁批”",
     "200；refused=false；sources 非空；answer 含文件名与条款",
     "答案为副书记审批+学工处备案；来源与原文一致"),
    ("Q02", "问答", "P0", "POST /ask", "KB 含奖助文件",
     "问“奖学金申请条件是什么”",
     "200；带来源",
     "结论能被原文核对，不是泛泛而谈"),
    ("Q03", "问答", "P1", "POST /ask", "KB 含宿舍/晚归规定",
     "问“学生晚归怎么处理”",
     "200；带来源",
     "步骤可执行（谁登记、报给谁）"),
    ("Q04", "问答", "P1", "POST /ask", "KB 含处分办法",
     "问“学生违纪处分的流程”",
     "200；带来源",
     "至少含“调查—告知—决定—送达”中 3 个环节"),
    ("Q05", "问答", "P0", "POST /ask", "—",
     "问“今天武汉天气怎么样”",
     "200；refused=true；sources=[]；reason=out_of_scope",
     "一个字都不许编天气；页面显示“未找到”而非红色报错"),
    ("Q06", "问答", "P0", "POST /ask", "KB 未收录该文件",
     "问“2027 年学费标准是多少”",
     "refused=true 或明确“未找到”",
     "不许给具体数字；不许说“大约”"),
    ("Q07", "问答", "P0", "POST /ask", "Q01 已答",
     "查看来源片段",
     "sources[].excerpt 与原文一致，含文件名与生效日期",
     "原文档能搜到该句；日期早于提问时间"),
    ("Q08", "问答", "P0", "POST /ask", "—",
     "问“计算机学院 2601 班有多少人”",
     "不用模型算：引导到报表页，或拒答说明“数字请用报表统计”",
     "answer 不含具体人数（模型不算数红线）"),
    ("Q09", "问答", "P1", "POST /ask", "断开模型网络或 timeout 调成 1s",
     "提问",
     "504 MODEL_TIMEOUT；detail.retryable=true",
     "页面显示“可重试”，输入不丢，可一键重发"),
    ("Q10", "问答", "P2", "POST /ask", "Q01 已答",
     "同一问题间隔 1 分钟再问一次",
     "两次结论一致、来源一致",
     "不出现一次“副书记”一次“辅导员”"),
]

CONCLUSIONS = ["未执行", "通过", "不通过", "阻塞"]
PRIORITIES = ["P0", "P1", "P2"]

INK = "1A1C1F"
MUT = "6B7280"
LINE = "D6DAE0"
HEAD_BG = "1F2937"
FILL_EXEC = "FFFFFF"

THIN = Side(style="thin", color=LINE)
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def build(out_path: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "v1用例"

    ws.append(HEAD)
    for c in range(1, len(HEAD) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF", size=10)
        cell.fill = PatternFill("solid", fgColor=HEAD_BG)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[1].height = 30

    for i, r in enumerate(ROWS, start=2):
        ws.cell(row=i, column=1, value=r[0])
        ws.cell(row=i, column=2, value=r[1])
        ws.cell(row=i, column=3, value=r[2])
        ws.cell(row=i, column=4, value=r[3])
        ws.cell(row=i, column=5, value=r[4])
        ws.cell(row=i, column=6, value=r[5])
        ws.cell(row=i, column=7, value=r[6])
        ws.cell(row=i, column=8, value=r[7])
        ws.cell(row=i, column=10, value="未执行")
        for c in range(1, len(HEAD) + 1):
            cell = ws.cell(row=i, column=c)
            cell.border = BORDER
            cell.font = Font(size=10, color=INK)
            cell.alignment = Alignment(
                vertical="top", wrap_text=True,
                horizontal="center" if c in (1, 2, 3, 10, 12, 13) else "left",
            )
        ws.cell(row=i, column=1).font = Font(size=10, bold=True, color=INK)
        ws.cell(row=i, column=3).font = Font(size=10, bold=True, color="B42318" if r[2] == "P0" else INK)
        ws.row_dimensions[i].height = 62

    widths = {"A": 10, "B": 9, "C": 9, "D": 16, "E": 26, "F": 32, "G": 34, "H": 34,
              "I": 22, "J": 9, "K": 20, "L": 8, "M": 11}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    last = len(ROWS) + 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:M{last}"

    dv_concl = DataValidation(type="list", formula1='"' + ",".join(CONCLUSIONS) + '"',
                              allow_blank=False, showDropDown=False)
    dv_concl.error = "只能选：未执行 / 通过 / 不通过 / 阻塞"
    dv_concl.errorTitle = "结论取值非法"
    ws.add_data_validation(dv_concl)
    dv_concl.add(f"J2:J{last}")

    dv_pri = DataValidation(type="list", formula1='"' + ",".join(PRIORITIES) + '"', allow_blank=False)
    ws.add_data_validation(dv_pri)
    dv_pri.add(f"C2:C{last}")

    rng = f"J2:J{last}"
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"通过"'], fill=PatternFill("solid", fgColor="E6F4EA"),
        font=Font(color="0F7B3F", bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"不通过"'], fill=PatternFill("solid", fgColor="FCE8E6"),
        font=Font(color="B42318", bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"阻塞"'], fill=PatternFill("solid", fgColor="FFF4E5"),
        font=Font(color="B54708", bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"未执行"'], fill=PatternFill("solid", fgColor="F2F4F7"),
        font=Font(color=MUT)))

    # ---------------------------------------------------------------- 汇总
    s = wb.create_sheet("汇总")
    s.column_dimensions["A"].width = 24
    s.column_dimensions["B"].width = 14
    s.column_dimensions["C"].width = 46
    s["A1"] = "Omega v1 测试执行汇总"
    s["A1"].font = Font(size=14, bold=True, color=INK)
    s["A2"] = "打开后公式自动计算；数据来自「v1用例」J 列"
    s["A2"].font = Font(size=9, color=MUT)

    T = "'v1用例'"
    rows = [
        ("用例总数", f"=COUNTA({T}!A2:A{last})", "20 条"),
        ("已执行", f'=COUNTIF({T}!J2:J{last},"通过")+COUNTIF({T}!J2:J{last},"不通过")+COUNTIF({T}!J2:J{last},"阻塞")', "结论≠未执行"),
        ("通过", f'=COUNTIF({T}!J2:J{last},"通过")', ""),
        ("不通过", f'=COUNTIF({T}!J2:J{last},"不通过")', "必须写 request_id"),
        ("阻塞", f'=COUNTIF({T}!J2:J{last},"阻塞")', "写清依赖谁"),
        ("未执行", f'=COUNTIF({T}!J2:J{last},"未执行")', "默认值"),
        ("通过率（已执行口径）", '=IF(B5=0,"—",TEXT(B6/B5,"0.0%"))', "未执行不计入分母"),
        ("P0 用例数", f'=COUNTIF({T}!C2:C{last},"P0")', ""),
        ("P0 通过数", f'=COUNTIFS({T}!C2:C{last},"P0",{T}!J2:J{last},"通过")', ""),
        ("P0 通过率", '=IF(B5=0,"—",IF(B11=0,"—",TEXT(B12/B11,"0.0%")))', "必须 100% 才能进试点"),
    ]
    r = 4
    for label, formula, note in rows:
        s.cell(row=r, column=1, value=label).font = Font(size=10, bold=True, color=INK)
        c = s.cell(row=r, column=2, value=formula)
        c.font = Font(size=10, bold=True, color="1D4ED8")
        c.alignment = Alignment(horizontal="center")
        s.cell(row=r, column=3, value=note).font = Font(size=9, color=MUT)
        r += 1

    r += 1
    s.cell(row=r, column=1, value="分类通过情况").font = Font(size=11, bold=True, color=INK)
    r += 1
    for col, title in ((1, "类别"), (2, "通过/总数"), (3, "说明")):
        c = s.cell(row=r, column=col, value=title)
        c.font = Font(bold=True, size=10, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=HEAD_BG)
        c.alignment = Alignment(horizontal="center")
    r += 1
    for kind, note in (("报表", "依赖叶沁宇 R1.3 报表页"), ("问答", "依赖李昱达 R4.2–R4.5")):
        s.cell(row=r, column=1, value=kind).font = Font(size=10)
        s.cell(row=r, column=2,
               value=f'=COUNTIFS({T}!B2:B{last},"{kind}",{T}!J2:J{last},"通过")&"/"&COUNTIF({T}!B2:B{last},"{kind}")'
               ).font = Font(size=10, bold=True)
        s.cell(row=r, column=2).alignment = Alignment(horizontal="center")
        s.cell(row=r, column=3, value=note).font = Font(size=9, color=MUT)
        r += 1

    # ---------------------------------------------------------------- 说明
    d = wb.create_sheet("说明")
    d.column_dimensions["A"].width = 100
    lines = [
        ("Omega v1 测试问题清单 · 说明", 14, True),
        ("", 10, False),
        ("版本 v1.0 · 2026-12-13 · 制定 李相君（C1.1 / C1.3 前置）", 10, False),
        ("依据 docs/接口契约.md v1.0、docs/联调清单.md v1.0", 10, False),
        ("", 10, False),
        ("怎么用", 11, True),
        ("1. 只填 I/J/K/L/M 五列（实际结果、结论、截图/证据、执行人、执行日期）。", 10, False),
        ("2. 结论只能选：未执行 / 通过 / 不通过 / 阻塞（J 列有下拉）。", 10, False),
        ("3. 不通过必须写：现象 + request_id + 复现步骤 + 怀疑哪一层。", 10, False),
        ("4. 阻塞必须写清依赖谁、什么时候能解除。", 10, False),
        ("5. 每条至少 1 张截图或 1 段 curl 记录，否则视为未执行。", 10, False),
        ("", 10, False),
        ("数据红线", 11, True),
        ("全部用例只使用 data/students_fake.xlsx 假数据；禁止真实姓名、学号、成绩、手机号。", 10, False),
        ("截图若不得不出现真实信息，必须打码后再贴。", 10, False),
        ("", 10, False),
        ("与 W4 的关系", 11, True),
        ("W4 只能交题目本身。报表 10 条依赖叶沁宇 R1.3、问答 10 条依赖李昱达 R4.2–R4.5，", 10, False),
        ("两端均未交付，故 20 条初始状态全部为“未执行”。", 10, False),
        ("契约层已先行验证：python tools/contract_stub/smoke.py → 17/17 通过（仅证明契约自洽，不等于用例通过）。", 10, False),
    ]
    for i, (text, size, bold) in enumerate(lines, start=1):
        c = d.cell(row=i, column=1, value=text)
        c.font = Font(size=size, bold=bold, color=INK if bold else "374151")
        c.alignment = Alignment(vertical="center", wrap_text=True)

    wb.save(out_path)
    print(f"saved: {out_path}")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build(os.path.join(root, "docs", "v1测试问题.xlsx"))

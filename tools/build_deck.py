"""生成 W4 交付说明 PPT（6 页，16:9），并输出可贴进自己 PPT 的版式。

    python tools/build_deck.py
"""
from __future__ import annotations

import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

FONT = "微软雅黑"
INK = RGBColor(0x16, 0x18, 0x1D)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0x0F, 0x76, 0x6E)
WARN = RGBColor(0xB4, 0x53, 0x09)
PAPER = RGBColor(0xF3, 0xF6, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xDC, 0xE2, 0xE8)

W, H = 13.333, 7.5
M = 0.85


def _ea(run, name: str = FONT) -> None:
    rPr = run.font._rPr
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def text(slide, x, y, w, h, s, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.0, space_after=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    lines = s.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
        _ea(r)
    return box


def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0, round_=False):
    from pptx.enum.shapes import MSO_SHAPE
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    if round_:
        shape.adjustments[0] = 0.04
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(lw)
    shape.shadow.inherit = False
    return shape


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def header(slide, kicker, title, page, total=6):
    rect(slide, M, 0.62, 0.075, 0.52, fill=ACCENT)
    text(slide, M + 0.22, 0.60, 9.5, 0.3, kicker, 11, False, MUTED)
    text(slide, M + 0.22, 0.86, 10.8, 0.7, title, 30, True, INK)
    rect(slide, M, 1.72, W - 2 * M, 0.012, fill=LINE)
    text(slide, W - M - 1.2, H - 0.62, 1.2, 0.3, f"{page:02d} / {total:02d}", 10, False, MUTED,
         align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------- slide 1 封面
def s1(prs):
    s = blank(prs)
    rect(s, 0, 0, 0.14, H, fill=ACCENT)
    text(s, M + 0.35, 1.55, 8, 0.35, "OMEGA · 2026.12.07 – 12.13 · W4", 12, False, ACCENT)
    text(s, M + 0.35, 2.05, 11.2, 1.0, "这一周我做的事", 54, True, INK)
    text(s, M + 0.35, 3.05, 11.2, 0.6,
         "给五个人定规矩 · 造一把量人的尺子 · 出 20 道考题", 22, False, MUTED)
    rect(s, M + 0.35, 4.05, 4.6, 0.015, fill=LINE)
    text(s, M + 0.35, 4.35, 6, 0.35, "李相君 · 对接 / 外勤（R5）", 16, True, INK)
    text(s, M + 0.35, 4.78, 8, 0.35, "交付在仓库 feat/lixiangjun-w4 分支", 13, False, MUTED)
    for i, (k, v) in enumerate([("5", "接口定稿"), ("17", "项自检通过"), ("20", "条验收用例")]):
        x = M + 0.35 + i * 3.1
        text(s, x, 5.75, 2.4, 0.7, k, 40, True, ACCENT)
        text(s, x + 0.02, 6.42, 2.4, 0.3, v, 12, False, MUTED)


# ---------------------------------------------------------------- slide 2 四件事
def s2(prs):
    s = blank(prs)
    header(s, "总览", "四件事，一条线", 2)
    cards = [
        ("01", "定规矩", "5 个接口传什么、回什么、\n出错报什么错，全部写死。", ACCENT),
        ("02", "造尺子", "假接口服务，后端没上线\n前端先用；17 项检查全过。", ACCENT),
        ("03", "出考题", "20 条验收用例，报表 10 + 问答 10，\n每条写明怎样算过。", ACCENT),
        ("04", "排顺序", "数据库 → AI → 电脑端 → 手机端 → 部署，\n每步一条命令 30 秒能测。", ACCENT),
    ]
    cw, ch, gap = 5.55, 2.05, 0.42
    for i, (num, name, desc, c) in enumerate(cards):
        x = M + (i % 2) * (cw + gap)
        y = 2.05 + (i // 2) * (ch + gap)
        rect(s, x, y, cw, ch, fill=PAPER, round_=True)
        rect(s, x, y, 0.055, ch, fill=c)
        text(s, x + 0.35, y + 0.24, 1.2, 0.3, num, 12, True, c)
        text(s, x + 0.35, y + 0.55, 4.6, 0.45, name, 21, True, INK)
        text(s, x + 0.35, y + 1.18, 4.85, 0.75, desc, 12.5, False, MUTED, spacing=1.25)
    text(s, M, 6.72, 10.1, 0.35,
         "一句话：把「能不能用」变成 30 秒能验证的事。", 14, True, ACCENT)


# ---------------------------------------------------------------- slide 3 接口表
def s3(prs):
    s = blank(prs)
    header(s, "01 定规矩", "5 个接口，就是一张菜单", 3)
    rows = [
        ("GET", "/health", "看服务活没活", "status · version · time"),
        ("POST", "/stats", "传 Excel，出统计表", "table · columns · caliber"),
        ("POST", "/doc", "写通知 / 纪要草稿", "draft · warnings · file"),
        ("POST", "/kb/search", "查校情资料", "results[ content·source·score ]"),
        ("POST", "/ask", "问问题，带引用", "answer · sources · refused"),
    ]
    x0, y0 = M, 1.95
    widths = [1.15, 2.55, 3.55, 4.35]
    # 表头
    x = x0
    for w, h in zip(widths, ["方法", "路径", "干什么", "关键返回"]):
        text(s, x + 0.12, y0, w, 0.3, h, 11, True, MUTED)
        x += w
    rect(s, x0, y0 + 0.36, sum(widths), 0.012, fill=LINE)
    for i, (m, p, what, ret) in enumerate(rows):
        y = y0 + 0.50 + i * 0.84
        if i % 2 == 0:
            rect(s, x0 - 0.1, y - 0.10, sum(widths) + 0.2, 0.74, fill=PAPER, round_=True)
        cur = x0
        text(s, cur + 0.12, y, 1.0, 0.3, m, 12, True, ACCENT if m == "GET" else WARN)
        cur += widths[0]
        text(s, cur + 0.12, y, 2.4, 0.35, p, 15, True, INK, spacing=1.1)
        cur += widths[1]
        text(s, cur + 0.12, y, 3.4, 0.35, what, 13, False, INK)
        cur += widths[2]
        text(s, cur + 0.12, y - 0.04, 4.2, 0.5, ret, 10.5, False, MUTED, spacing=1.15)
    rect(s, M, 6.72, W - 2 * M, 0.012, fill=LINE)
    text(s, M, 6.86, 10.1, 0.35,
         "改字段必须先改文档、群里说一声、前后端一起改 —— 不许“先兼容一下”。",
         13, False, MUTED)


# ---------------------------------------------------------------- slide 4 两条铁律
def s4(prs):
    s = blank(prs)
    header(s, "01 定规矩", "两条必须写死的：错怎么报、数怎么算", 4)
    cw = 5.55
    # 左：错误码
    rect(s, M, 2.02, cw, 4.35, fill=PAPER, round_=True)
    text(s, M + 0.35, 2.26, 5, 0.35, "一、错怎么报", 17, True, INK)
    text(s, M + 0.35, 2.68, 4.95, 0.9,
         "所有错误都长一样，前端只看 code，\n不去猜中文提示。", 12.5, False, MUTED, spacing=1.3)
    errs = [
        ("400", "文件空 / 缺列 / 类型不对"),
        ("413", "超过 10 MB"),
        ("422", "参数或口径不存在"),
        ("504", "模型超时，可重试"),
    ]
    for i, (code, desc) in enumerate(errs):
        y = 3.62 + i * 0.62
        text(s, M + 0.35, y, 0.85, 0.32, code, 15, True, WARN)
        text(s, M + 1.25, y + 0.02, 4.1, 0.32, desc, 12.5, False, INK)
    # 右：口径
    x2 = M + cw + 0.42
    rect(s, x2, 2.02, cw, 4.35, fill=PAPER, round_=True)
    text(s, x2 + 0.35, 2.26, 5, 0.35, "二、数怎么算", 17, True, INK)
    text(s, x2 + 0.35, 2.68, 4.9, 0.9,
         "同一份名单，两个人算出两个数，\n试点时最没法解释。", 12.5, False, MUTED, spacing=1.3)
    rules = [
        ("人数", "学号去重，不是数行"),
        ("平均分", "缺考的人不进分母"),
        ("缺考", "成绩为空 或 填了“缺考”"),
    ]
    for i, (k, v) in enumerate(rules):
        y = 3.62 + i * 0.72
        text(s, x2 + 0.35, y, 1.3, 0.32, k, 13, True, ACCENT)
        text(s, x2 + 1.65, y, 3.75, 0.32, v, 12.5, False, INK)
    text(s, M, 6.72, 10.1, 0.35,
         "这两条不写死，后面所有测试都是在测一个没有标准的东西。", 13, False, MUTED)


# ---------------------------------------------------------------- slide 5 用例
def s5(prs):
    s = blank(prs)
    header(s, "03 出考题", "20 条，每条都写清「怎样算过」", 5)
    left = [
        ("R01", "正常出表", "表头来自接口，不是前端写死"),
        ("R04", "缺一列", "明确说缺“成绩”，不白屏"),
        ("R08", "脏数据", "120 分剔除、空成绩算缺考"),
        ("R05", "空文件", "提示“文件是空的”，能重选"),
    ]
    right = [
        ("Q01", "政策问答", "答案带文件名和条款"),
        ("Q05", "问天气", "拒答，一个字都不编"),
        ("Q08", "问人数", "不给数字，引导去报表"),
        ("Q09", "模型超时", "可重试，输入不丢"),
    ]
    for side, (title, items, color) in enumerate([
        ("报表 10 条 · 叶沁宇 R1.3 / 董适琦 R3.4", left, ACCENT),
        ("问答 10 条 · 李昱达 R4.5", right, WARN),
    ]):
        x = M + side * 5.95
        text(s, x, 2.02, 5.6, 0.3, title, 11.5, False, MUTED)
        for i, (code, name, crit) in enumerate(items):
            y = 2.48 + i * 1.02
            rect(s, x, y, 5.5, 0.86, fill=PAPER, round_=True)
            text(s, x + 0.22, y + 0.14, 0.75, 0.3, code, 11, True, color)
            text(s, x + 1.02, y + 0.11, 1.9, 0.3, name, 13, True, INK)
            text(s, x + 1.02, y + 0.46, 4.2, 0.3, crit, 10.5, False, MUTED)
    rect(s, M, 6.72, W - 2 * M, 0.012, fill=LINE)
    text(s, M, 6.86, 10.1, 0.35,
         "标记 P0 的 10 条必须 100% 通过，才允许进入试点。", 13, False, MUTED)


# ---------------------------------------------------------------- slide 6 顺序与结论
def s6(prs):
    s = blank(prs)
    header(s, "04 排顺序", "一步一步接，不一次性全接", 6)
    steps = [("数据库", "董"), ("AI", "李昱达"), ("电脑端", "叶"), ("手机端", "苗"), ("部署", "董")]
    bw, gap = 2.12, 0.16
    for i, (name, who) in enumerate(steps):
        x = M + i * (bw + gap)
        fill = ACCENT if i < 2 else PAPER
        rect(s, x, 2.05, bw, 0.92, fill=fill, round_=True)
        text(s, x, 2.22, bw, 0.3, name, 13, True, WHITE if i < 2 else INK, align=PP_ALIGN.CENTER)
        text(s, x, 2.58, bw, 0.28, who, 10, False, WHITE if i < 2 else MUTED, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            text(s, x + bw, 2.28, gap + 0.02, 0.3, "›", 16, True, LINE, align=PP_ALIGN.CENTER)
    text(s, M, 3.18, 11.6, 0.3,
         "每步一条命令：回 200 就过，不回就当场查 —— 别等五个人全接完才排错。", 11.5, False, MUTED)

    # 发现
    rect(s, M, 3.72, 5.55, 2.85, fill=PAPER, round_=True)
    text(s, M + 0.32, 3.94, 5, 0.32, "顺带发现 4 处对不上", 15, True, WARN)
    finds = [
        "手机端上传没带统计口径 → 会报错",
        "两边对“怎么算”理解不同 → 数字对不上",
        "前端把口径当文字 → 页面显示乱码",
        "front 分支缺启动文件 → 可能还没推",
    ]
    for i, f in enumerate(finds):
        text(s, M + 0.32, 4.38 + i * 0.5, 5.0, 0.3, "· " + f, 11, False, INK)

    # 下周
    x2 = M + 5.55 + 0.42
    rect(s, x2, 3.72, 5.55, 2.85, fill=None, line=ACCENT, lw=1.25, round_=True)
    text(s, x2 + 0.32, 3.94, 5, 0.32, "下周做三件", 15, True, ACCENT)
    nxt = [
        "口径拉齐，契约升 v1.1",
        "按 20 条用例逐条验收",
        "约 5 位试点辅导员",
    ]
    for i, n in enumerate(nxt):
        text(s, x2 + 0.32, 4.42 + i * 0.5, 5.0, 0.3, f"{i + 1}. {n}", 11.5, False, INK)
    text(s, M, 6.78, 10.1, 0.32,
         "结论：契约与假接口已通过；真后端与页面尚未交付，K 列证据顺延到 W5。", 11.5, False, MUTED)


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    for fn in (s1, s2, s3, s4, s5, s6):
        fn(prs)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "docs", "W4-交付说明.pptx")
    prs.save(out)
    print(f"saved: {out}  ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")


if __name__ == "__main__":
    main()

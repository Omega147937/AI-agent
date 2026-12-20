# -*- coding: utf-8 -*-
"""校情语料 → 知识块（R4.2 文档解析与切分）。

支持 data/kb/ 下四类文件：
    .pdf   pypdfium2 逐页抽字（页码可追溯）
    .docx  python-docx（段落 + 表格）
    .doc   macOS textutil 转纯文本（老二进制格式，Python 库读不了）
    .html  beautifulsoup4 去脚本/样式/导航后取正文

切块策略：**按「第X条」切**（一条一块，超长再按句切），页/篇边界不再劈断条款。
输出 chunks.json：{ id, file, page, article, text }
    - page 仅 .pdf 有真实页码；其余按整篇记 1（契约的 sources 不含 page，页码只内部用）
    - 来源信息（source/dept/date）不写入块，检索时由 ai/meta.py 补齐，改元数据无需重跑
"""

import json
import re
import subprocess
from pathlib import Path

import pypdfium2 as pdfium
from bs4 import BeautifulSoup
import docx

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "kb"
OUT_PATH = ROOT / "chunks.json"

CHUNK_SIZE = 700   # 单块目标字数（超过则按句切）
OVERLAP = 100      # 相邻块重叠字数（仅超长条内部需要）

SUPPORTED = {".pdf", ".docx", ".doc", ".html", ".htm"}


def clean(t: str) -> str:
    """合并 PDF/网页抽出的排版硬换行，避免「后/面」被拆开；保留列表项前的换行。"""
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"(?<=[^\n])\n(?=[^\n0-9\-•·（(【#])", "", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def split_page(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP):
    """超长文本按中文句末标点切，块间保留 overlap 字重叠。"""
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    out, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            w = text[start:end]
            cut = max(w.rfind(p) for p in ("。", "！", "？", "\n"))
            if cut > size * 0.5:
                end = start + cut + 1
        out.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in out if c]


ARTICLE = re.compile(r"第\s*[一二三四五六七八九十百零]+\s*条")
ARTICLE_AT_START = re.compile(r"^第\s*[一二三四五六七八九十百零]+\s*条")

SENT_END = "。！？；"


def is_junk(text: str, min_cn: int = 40) -> bool:
    """判断是否为网页表单/页脚残留。

    两类命中：
    1) 整块没有任何句末标点（「签名： 销假记录 销假时间： 年」这类表格碎片）；
    2) 汉字不足 min_cn 且无句读。
    正文短条款（如「第十条 本办法由学生工作部（处）负责解释。」）带「。」，
    不会被误杀。
    """
    cn = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    punct = sum(1 for ch in text if ch in SENT_END)
    if punct == 0 and cn < 200:
        return True
    return cn < min_cn and punct == 0


def split_by_article(paged_texts, size: int = CHUNK_SIZE, overlap: int = OVERLAP):
    """[(页码, 该页/整篇文字)] -> [(页码, 块文字)]，按「第X条」切。

    只在「第X条」前一个字符是行首或句末标点时切，避免把正文里
    「按照第十条的规定……」这类引用句当成条款起点。
    """
    full, page_at = "", []
    for pno, t in paged_texts:
        page_at.append((len(full), pno))
        full += t + "\n"

    cuts = [m.start() for m in ARTICLE.finditer(full)
            if m.start() == 0 or full[m.start() - 1] in "\n。；：！？"]
    if not cuts:
        pno = paged_texts[0][0] if paged_texts else 1
        return [(pno, c) for c in split_page(full, size, overlap)]

    bounds = [0] + cuts + [len(full)]
    out = []
    for a, b in zip(bounds, bounds[1:]):
        seg = full[a:b].strip()
        if not seg:
            continue
        pno = next(p for off, p in reversed(page_at) if off <= a)
        for c in split_page(seg, size, overlap):
            out.append((pno, clean(c)))
    return out


# ---------- 四类读取器：统一返回 [(页码, 文字)] ----------

def read_pdf(path: Path):
    doc = pdfium.PdfDocument(str(path))
    try:
        return [(i + 1, clean(doc[i].get_textpage().get_text_range()))
                for i in range(len(doc))]
    finally:
        doc.close()


def read_docx(path: Path):
    d = docx.Document(str(path))
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for tb in d.tables:                       # python-docx 的 paragraphs 读不到表格
        for row in tb.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return [(1, clean("\n".join(parts)))]


def read_doc(path: Path):
    """.doc 是老二进制格式，Python 库读不了；macOS 自带 textutil 一行转换。"""
    r = subprocess.run(
        ["textutil", "-convert", "txt", "-stdout", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    if r.returncode != 0:
        raise RuntimeError(f"textutil 转换失败：{r.stderr.strip()[:120]}")
    return [(1, clean(r.stdout))]


def read_html(path: Path):
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript",
                     "form", "button", "aside", "select"]):
        tag.decompose()                       # 不删会把这些标签里的 JS/CSS/表单当正文
    text = _strip_nav_lines(soup.get_text("\n"))
    return [(1, clean(_strip_page_header(text)))]


def _strip_page_header(text: str) -> str:
    """去掉网页正文前的站点抬头，如「欢迎光临…学院！时间：2026-07-13」。"""
    text = re.sub(r"^\s*欢迎光临[^！!]{0,40}[！!]\s*", "", text)
    text = re.sub(r"时间：\s*\d{4}-\d{1,2}-\d{1,2}\s*", "", text, count=1)
    return text.lstrip()


def _strip_nav_lines(text: str, min_cn: int = 30) -> str:
    """丢掉网页导航/版权行：无任何句读、且汉字数偏少的短行。

    学院站点的导航常是 div 列表（不是 <nav>），decompose 抓不到，
    只能按行判断：「首页 / 学院概况 / 通知公告 / 版权所有 © …」这类整行剔除。
    """
    keep = []
    for line in text.split("\n"):
        s = line.replace("\xa0", " ").strip()
        if not s:
            continue
        cn = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
        if cn < min_cn and not any(ch in s for ch in "。！？；："):
            continue
        keep.append(s)
    return "\n".join(keep)


READERS = {".pdf": read_pdf, ".docx": read_docx, ".doc": read_doc,
           ".html": read_html, ".htm": read_html}


def main():
    if not DATA_DIR.exists():
        print(f"[!] 语料目录不存在：{DATA_DIR}")
        return

    files = sorted(p for p in DATA_DIR.iterdir()
                   if p.is_file() and p.suffix.lower() in SUPPORTED)
    if not files:
        print(f"[!] {DATA_DIR} 里没有可解析文件")
        return

    try:
        from ai.meta import META
    except Exception:
        META = {}

    chunks, skipped, dropped = [], [], 0
    print("=" * 64)
    for idx, path in enumerate(files, 1):
        if META and path.name not in META:
            # 未登记来源的文件不入库：source 只能是制度名称，退回文件名属不合格返回
            print(f"[跳过] 未登记 meta：{path.name}")
            skipped.append(path.name)
            continue
        try:
            paged = READERS[path.suffix.lower()](path)
        except Exception as e:
            print(f"[×] {path.name} 解析失败：{e}")
            skipped.append(path.name)
            continue

        pieces = split_by_article(paged)
        chars = sum(len(t) for _, t in pieces)
        kept = 0
        for j, (pno, text) in enumerate(pieces):
            if is_junk(text):
                dropped += 1
                continue
            m = ARTICLE_AT_START.match(text)
            chunks.append({
                "id": f"kb_{idx:04d}_{j:02d}",
                "file": path.name,
                "page": pno,
                "article": m.group(0).replace(" ", "") if m else None,
                "text": text,
            })
            kept += 1
        pages = len(paged) if path.suffix.lower() == ".pdf" else 1
        print(f"{path.name}\n   {pages} 页 -> {kept} 块 / {chars} 字")

    print("=" * 64)
    total = sum(len(c["text"]) for c in chunks)
    print(f"合计 {len(chunks)} 块 / {total} 字 / 平均 {total // max(len(chunks), 1)} 字"
          f"｜入库文件 {len(files) - len(skipped)}/{len(files)}｜过滤碎片 {dropped}")
    if skipped:
        print(f"[!] 跳过 {len(skipped)} 个（未登记 meta 或解析失败）：")
        for s in skipped:
            print(f"    - {s}")

    OUT_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已写入 {OUT_PATH.name}\n")

    for c in chunks[:2]:
        print("-" * 64)
        print(f"【{c['id']}】{c['file']} 第{c['page']}页｜{c['article'] or '（无条款号）'}")
        print(c["text"][:160].replace("\n", " "))


if __name__ == "__main__":
    main()

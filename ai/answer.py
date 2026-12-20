# -*- coding: utf-8 -*-
"""校情问答（R4.5 `/ask`）：检索 → 拼上下文 → 生成 → 带引用；无依据必须拒答。

契约（docs/接口契约.md v1.1 §6）：
    请求 {question(1–500), top_k(1–20, 默认5), filters}
    响应 {answer, sources[{id, source, excerpt, date, score}], refused, reason, took_ms, model, request_id}
    要点：
      - refused=true 时 sources 必须为 []，reason ∈ no_hit / low_score / out_of_scope
      - 拒答也是 200，不是错误
      - answer 必须含来源；没有引用的 answer 视为不合格

门控（拒答判据）：
      所有候选 BM25 原始分 = 0          → out_of_scope（问的不是校情，如"今天武汉天气"）
      最高分 > 0 但低于 MIN_SCORE     → low_score
      分数够但没有一条满足实词命中率   → no_hit
"""

import os
import time

from dotenv import load_dotenv
from openai import OpenAI

from ai import retrieve

load_dotenv()

MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))

REFUSAL_TEXT = "未找到相关资料，无法回答。建议咨询学工处或查阅校发文件原文。"

SYSTEM_PROMPT = """你是武汉理工大学辅导员智能助手，只依据【资料】回答学生管理相关问题。

【内容】
1. 只使用【资料】中的内容作答。不得引入资料以外的知识，不得凭常识补充，不得推测。
2. 资料中没有答案时，只回复「未找到相关资料，无法回答。建议咨询学工处或查阅校发文件原文。」，
   此时不标注依据，不解释原因，不给替代建议。
3. 资料只覆盖问题的一部分时，先回答能回答的部分，再单独一行写「资料中未涉及：xxx」。
4. 同一事项有多个版本时，以年份最新的为准；多条资料互相矛盾时分别列出，不要自行取舍。
5. **数字类问题（人数、比例、成绩统计等）不得自行计算或估算**：应说明"具体数字请使用报表统计功能"，
   或直接拒答。资料里写明的固定数值（如金额、期限、天数）可以照抄。

【格式】
6. 先给一句结论，再分条列要点。涉及条件、材料、时限、金额、分档等级的，每种情形单独一行。
7. 用「· 」开头列要点，不用 Markdown 标题和表格。
8. 不复述问题，不写「根据资料显示」「综上所述」这类过渡句。

【引用】
9. 每条结论后用【依据：制度名称】标注来源，名称照抄【资料】里给出的 source，不要改写。
10. 多个来源分别标注，不合并。"""

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL"),
            timeout=TIMEOUT,
        )
    return _client


def _build_context(hits) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        blocks.append(
            f"【资料{i}】\nsource：{h['source']}\n"
            f"发布日期：{h['date'] or '未标注'}\n内容：{h['content']}"
        )
    return "\n\n".join(blocks)


def _refuse(reason: str, t0: float) -> dict:
    return {
        "answer": REFUSAL_TEXT,
        "sources": [],
        "refused": True,
        "reason": reason,
        "took_ms": int((time.perf_counter() - t0) * 1000),
        "model": MODEL,
    }


def _attach_citation_if_missing(answer: str, hits) -> str:
    """契约要求 answer 含来源；模型偶尔漏标，这里按真实命中补一次，不编造。"""
    if any(h["source"][:8] in answer for h in hits):
        return answer
    names = "、".join(f"《{h['source']}》" for h in hits[:3])
    return f"{answer.rstrip()}\n【依据：{names}】"


def answer(question: str, top_k: int = retrieve.TOP_K_DEFAULT,
           filters: dict | None = None) -> dict:
    t0 = time.perf_counter()
    q = (question or "").strip()
    if not q:
        return _refuse("no_hit", t0)

    # 宽松召回先看有没有任何相关片段，再按命中率收紧
    loose, _ = retrieve.search_raw(q, max(top_k, 5), filters, strict=False)
    if not loose:
        return _refuse("out_of_scope", t0)

    best_raw = max(h["_raw_score"] for h in loose)
    strict, passed = retrieve.search_raw(q, top_k, filters, strict=True)
    if not passed:
        return _refuse("low_score" if best_raw < retrieve.MIN_SCORE else "no_hit", t0)

    strict = strict[: top_k]
    prompt = f"{_build_context(strict)}\n\n问题：{q}"

    try:
        r = _get_client().chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
    except Exception as e:
        name = type(e).__name__
        if "Timeout" in name or "timeout" in str(e).lower():
            raise TimeoutError(str(e)) from e
        raise

    text = (r.choices[0].message.content or "").strip()
    if text.startswith("未找到相关资料"):
        return _refuse("no_hit", t0)

    text = _attach_citation_if_missing(text, strict)
    sources = [{
        "id": h["id"],
        "source": h["source"],
        "excerpt": h["content"][:160],
        "date": h["date"],
        "score": h["score"],
    } for h in strict]

    return {
        "answer": text,
        "sources": sources,
        "refused": False,
        "reason": None,
        "took_ms": int((time.perf_counter() - t0) * 1000),
        "model": MODEL,
    }


if __name__ == "__main__":
    for qq in ["请假三天以上找谁批", "奖学金申请条件是什么", "今天武汉天气怎么样",
               "计算机学院2601班有多少人"]:
        try:
            out = answer(qq)
        except TimeoutError:
            print(f"\n问：{qq}\n  [超时]")
            continue
        print(f"\n问：{qq}（{out['took_ms']} ms，refused={out['refused']}，reason={out['reason']}）")
        print("  " + out["answer"].replace("\n", "\n  "))
        for s in out["sources"]:
            print(f"    · {s['source'][:26]} | {s['date']} | {s['score']}")

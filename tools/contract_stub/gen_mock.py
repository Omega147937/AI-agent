"""把 data.py 的规范样例导出成 mock/*.json（静态假数据，给前端直接 import）。

    python tools/contract_stub/gen_mock.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mock")


def dump(name: str, obj: dict) -> None:
    path = os.path.normpath(os.path.join(OUT, name))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"  {name}  ({len(json.dumps(obj, ensure_ascii=False))} chars)")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    print("导出契约样例 → mock/")
    dump("health.json", D.health())
    dump("stats.json", D.stats())
    dump("stats_by_class.json", D.stats("by_class"))
    dump("doc.json", D.doc())
    dump("kb_search.json", D.kb_search("请假超过三天怎么批", 5))
    dump("ask.json", D.ask("请假三天以上找谁批"))
    dump("ask_refused.json", D.ask_refused("out_of_scope"))
    dump("error_missing_column.json", D.ERR_MISSING_COLUMN(["学号", "成绩"]))
    dump("error_model_timeout.json", D.ERR_MODEL_TIMEOUT())


if __name__ == "__main__":
    main()

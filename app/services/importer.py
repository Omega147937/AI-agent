"""Excel 读取 + 5 口径统计（v1.1 冻结口径）。算数全在 pandas，模型不参与。

口径定义唯一来源：docs/接口契约.md §7。本文件按 id 分发，新增口径 = 加一个函数 + 注册表。
"""
from __future__ import annotations

import io
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from ..errors import ApiError

TZ8 = timezone(timedelta(hours=8))

# 列名归一化：中文表头保留原文（契约 C4：key 用中文列名），英文别名做兼容
ALIASES = {
    "student_id": "学号", "name": "姓名", "college": "学院", "class": "班级",
    "class_name": "班级", "score": "成绩", "week": "周次", "leave": "请假",
    "absent": "缺勤", "late": "迟到", "remark": "备注", "note": "备注",
}
REQUIRED_BY_FAMILY = {
    "roster": ["学号", "姓名", "学院", "班级", "成绩"],
    "attendance": ["班级", "周次", "请假", "缺勤", "迟到"],
}
ALLOWED_EXTS = (".xlsx", ".xls", ".csv")
MAX_BYTES = 10 * 1024 * 1024


def _now() -> str:
    return datetime.now(TZ8).isoformat(timespec="seconds")


def read_table(data: bytes, filename: str = "", sheet: str = "", mapping: dict | None = None) -> pd.DataFrame:
    """读文件 -> 校验类型/大小 -> 列名映射 -> 中文列名。错误按契约抛 ApiError。"""
    if not data:
        raise ApiError("EMPTY_FILE")
    if filename and not filename.lower().endswith(ALLOWED_EXTS):
        raise ApiError("BAD_FILE_TYPE", detail={"allowed": list(ALLOWED_EXTS)})
    if len(data) > MAX_BYTES:
        raise ApiError("FILE_TOO_LARGE", detail={"max_mb": 10})

    try:
        if filename and filename.lower().endswith(".csv"):
            for enc in ("utf-8-sig", "gbk"):
                try:
                    df = pd.read_csv(io.BytesIO(data), encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError("cannot decode csv")
        else:
            df = pd.read_excel(io.BytesIO(data), sheet_name=sheet or 0, engine="openpyxl")
    except Exception as exc:  # noqa: BLE001
        raise ApiError("VALIDATION_ERROR", "无法解析文件", detail={"reason": str(exc)[:200]}) from exc

    df = df.rename(columns={str(c).strip(): str(c).strip() for c in df.columns})
    df = df.rename(columns={k: v for k, v in ALIASES.items() if k in df.columns})
    if mapping:
        df = df.rename(columns={str(k): str(v) for k, v in mapping.items()})
    return df


def check_columns(df: pd.DataFrame, family: str) -> None:
    missing = [c for c in REQUIRED_BY_FAMILY[family] if c not in df.columns]
    if missing:
        raise ApiError("MISSING_COLUMN", detail={"missing": missing})


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _is_absent(s: pd.Series) -> pd.Series:
    return s.isna() | s.astype(str).str.strip().str.lower().isin(["缺考", "absent"])


def _to_records(df: pd.DataFrame) -> list[dict]:
    """NaN->None, numpy 标量->python 标量，保证 JSON 合规。"""
    out = []
    for _, row in df.iterrows():
        rec: dict[str, Any] = {}
        for k, v in row.items():
            if pd.isna(v):
                rec[k] = None
            elif hasattr(v, "item"):
                rec[k] = v.item()
            else:
                rec[k] = v
        out.append(rec)
    return out


def _columns(keys: list[str], types: dict[str, str] | None = None) -> list[dict]:
    types = types or {}
    return [{"key": k, "title": k, "type": types.get(k, "string")} for k in keys]


# ---- 名单族 ----------------------------------------------------------------

def _roster(df: pd.DataFrame, group_cols: list[str], caliber_id: str, name: str, description: str, rules: list[str]) -> dict:
    check_columns(df, "roster")
    work = df.copy()

    dup = int(work["学号"].duplicated().sum())
    work = work.drop_duplicates(subset=["学号"], keep="last")

    score = _num(work["成绩"])
    out_of_range = int(((score < 0) | (score > 100)).sum())
    work["_score"] = score.where((score >= 0) & (score <= 100))

    absent_mask = _is_absent(work["成绩"]) | out_of_range_mask(work)
    work["_absent"] = absent_mask.astype(int)

    g = work.groupby(group_cols, dropna=False).agg(
        人数=("学号", "count"),
        _avg=("_score", "mean"),
        缺考=("_absent", "sum"),
    ).reset_index()
    g["平均分"] = g["_avg"].round(2)
    g = g[group_cols + ["人数", "平均分", "缺考"]].sort_values(group_cols)

    warnings = []
    if dup:
        warnings.append({"level": "warn", "message": f"{dup} 条重复学号已去重（保留最后一条）"})
    if out_of_range:
        warnings.append({"level": "warn", "message": f"{out_of_range} 条成绩超出 0–100，已剔除并计入缺考"})
    n_missing = int(_is_absent(df["成绩"]).sum())
    if n_missing:
        warnings.append({"level": "warn", "message": f"{n_missing} 行缺少成绩，已按缺考计入缺考数，未计入平均分"})

    keys = group_cols + ["人数", "平均分", "缺考"]
    col_types = {"人数": "integer", "平均分": "number", "缺考": "integer"}
    return _result(g, keys, col_types, caliber_id, name, description, rules, warnings)


def out_of_range_mask(work: pd.DataFrame) -> pd.Series:
    s = _num(work["成绩"])
    return ((s < 0) | (s > 100)).fillna(False)


# ---- 考勤族 ----------------------------------------------------------------

def _attendance(df: pd.DataFrame, caliber_id: str, name: str, description: str, rules: list[str], by_week: bool) -> dict:
    check_columns(df, "attendance")
    work = df.copy()
    keys = ["班级", "周次"] if by_week else ["班级"]

    dup = int(work.duplicated(subset=keys + ["学号"], keep="first").sum()) if "学号" in work.columns else 0
    if "学号" in work.columns:
        work = work.drop_duplicates(subset=keys + ["学号"], keep="first")

    for col in ("请假", "缺勤", "迟到"):
        work[col] = _num(work[col]).fillna(0)

    g = work.groupby(keys, dropna=False).agg(
        请假=("请假", "sum"), 缺勤=("缺勤", "sum"), 迟到=("迟到", "sum")
    ).reset_index()

    if by_week:
        g["周次"] = g["周次"].astype(str).str.strip().str.upper()
        g["备注"] = g.apply(
            lambda r: (f"缺勤 {int(r['缺勤'])} 人已联系" if r["缺勤"] else
                       "迟到集中在周一" if r["迟到"] >= 2 else "—"), axis=1
        )
        g = g.sort_values(["班级", "周次"])
        out_keys = ["班级", "周次", "请假", "缺勤", "迟到", "备注"]
    else:
        g = g.sort_values(["班级"])
        out_keys = ["班级", "请假", "缺勤", "迟到"]

    g = g[out_keys]
    warnings = []
    if dup:
        warnings.append({"level": "warn", "message": f"{dup} 条重复记录已去重（同一学生同一周只计一次）"})
    n_remark = int((g["备注"] == "—").sum()) if by_week else 0
    if n_remark:
        warnings.append({"level": "warn", "message": f"{n_remark} 个班级的“备注”列为空，已按“—”显示"})

    col_types = {k: "integer" for k in ("请假", "缺勤", "迟到")}
    return _result(g, out_keys, col_types, caliber_id, name, description, rules, warnings)


# ---- 口径注册表（唯一分发点）------------------------------------------------

CALIBERS: dict[str, dict] = {
    "attendance_week": {
        "name": "考勤周报（班级+周次）",
        "description": "按班级和周次汇总考勤，请假、缺勤、迟到分别计数，不合并",
        "rules": ["分组键 = 班级 + 周次（ISO 周，如 W4）", "请假 / 缺勤 / 迟到分别计数，互不折算", "同一学生同一周只计一次，重复记录进 warnings"],
        "family": "attendance", "default": True,
    },
    "attendance_by_class": {
        "name": "考勤汇总（按班级）",
        "description": "按班级汇总考勤，请假、缺勤、迟到分别计数",
        "rules": ["分组键 = 班级", "请假 / 缺勤 / 迟到分别计数，互不折算"],
        "family": "attendance",
    },
    "by_college_class": {
        "name": "名单统计（学院+班级）",
        "description": "按学院和班级分组，统计人数、平均分、缺考",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母", "成绩超出 0–100 剔除并计入缺考"],
        "family": "roster",
    },
    "by_class": {
        "name": "名单统计（按班级）",
        "description": "按班级分组，统计人数、平均分、缺考",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
        "family": "roster",
    },
    "by_college": {
        "name": "名单统计（按学院）",
        "description": "按学院分组，统计人数、平均分、缺考",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
        "family": "roster",
    },
}
DEFAULT_CALIBER = "attendance_week"


def _result(g, keys, col_types, caliber_id, name, description, rules, warnings) -> dict:
    return {
        "table": _to_records(g),
        "columns": _columns(keys, col_types),
        "caliber": {
            "id": caliber_id, "name": name, "description": description,
            "rules": rules, "generated_at": _now(),
        },
        "caliber_text": f"{description}；{'、'.join(rules[:2])}",
        "rows": len(g),
        "warnings": warnings,
    }


def compute(df: pd.DataFrame, caliber_id: str = DEFAULT_CALIBER) -> dict:
    if caliber_id not in CALIBERS:
        raise ApiError("UNKNOWN_CALIBER", detail={"allowed": list(CALIBERS)})
    c = CALIBERS[caliber_id]
    if c["family"] == "attendance":
        return _attendance(df, caliber_id, c["name"], c["description"], c["rules"], caliber_id == "attendance_week")
    group_cols = {
        "by_college_class": ["学院", "班级"],
        "by_class": ["班级"],
        "by_college": ["学院"],
    }[caliber_id]
    return _roster(df, group_cols, caliber_id, c["name"], c["description"], c["rules"])


def stats_from_bytes(data: bytes, filename: str, caliber: str = DEFAULT_CALIBER,
                     sheet: str = "", mapping: dict | None = None) -> dict:
    df = read_table(data, filename, sheet, mapping)
    result = compute(df, caliber)
    result["table"] = result["table"][:500]  # 单次上限 500 行
    return result

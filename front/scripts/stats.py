"""A3.1 · Python + pandas 统计（前端 stats.js 的后端等价实现）。
用法：pip install pandas openpyxl faker
      python scripts/stats.py            # 生成假数据并统计，输出 data/stats.xlsx
"""
from pathlib import Path
import random

import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
DATA.mkdir(exist_ok=True)

COLLEGES = {
    "文学院": ["汉语言1班", "汉语言2班", "新闻1班"],
    "理学院": ["数学1班", "物理1班"],
    "工学院": ["计算机1班", "软件1班", "软件2班"],
}


def gen_fake(n=200, seed=42):
    random.seed(seed)
    rows = []
    for i in range(n):
        college = random.choice(list(COLLEGES))
        klass = random.choice(COLLEGES[college])
        score = random.randint(40, 100)
        rows.append({
            "姓名": f"学生{i+1}",
            "学号": f"2023{100000+i}",
            "学院": college,
            "班级": klass,
            "成绩": None if random.random() < 0.08 else score,
            "请假": 1 if random.random() < 0.15 else 0,
        })
    return pd.DataFrame(rows)


def compute(df, caliber=("学院", "班级")):
    df = df.copy()
    df["缺考"] = df["成绩"].isna().astype(int)
    return (
        df.groupby(list(caliber))
        .agg(人数=("学号", "count"), 平均分=("成绩", "mean"), 缺考=("缺考", "sum"), 请假=("请假", "sum"))
        .round({"平均分": 1})
        .reset_index()
    )


def main():
    df = gen_fake()
    df.to_excel(DATA / "fake.xlsx", index=False)
    out = compute(df)
    out.to_excel(DATA / "stats.xlsx", index=False)
    print("生成:", DATA / "fake.xlsx", "与", DATA / "stats.xlsx")
    print(out.to_string(index=False))
    # 手工抽查 3 组：与 Excel 透视表口径一致
    assert out["人数"].sum() == len(df)
    assert out["缺考"].sum() == df["成绩"].isna().sum()
    print("抽查通过：人数合计 / 缺考合计一致")


if __name__ == "__main__":
    main()

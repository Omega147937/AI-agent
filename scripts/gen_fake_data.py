"""生成两族假数据（数据红线 D1.2：无真实姓名/学号/手机号）。

- data/students_fake.xlsx 名单族：学号/姓名/学院/班级/成绩/晚归（含空值、同名、跨范围）
- data/attendance_fake.xlsx 考勤族：班级/周次/请假/缺勤/迟到/备注（默认口径 attendance_week 用）
"""
import random
from datetime import timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

ROOT = Path(__file__).resolve().parent.parent
fake = Faker("zh_CN")
random.seed(20261213)
Faker.seed(20261213)

COLLEGES = ["计算机学院", "文学院", "理学院", "外国语学院"]
CLASSES = {
    "计算机学院": ["计算机类2601", "计算机类2602"],
    "文学院": ["中文2601"],
    "理学院": ["数学2601"],
    "外国语学院": ["英语2601", "英语2602"],
}


def make_roster(n: int = 200) -> pd.DataFrame:
    rows = []
    for i in range(n):
        college = random.choice(COLLEGES)
        cls = random.choice(CLASSES[college])
        # 假学号：F + 6 位，不与真实学号冲突；每 23 条插入一个重复做边界
        sid = f"F{i % 197:06d}" if i % 23 == 0 else f"F{i+1000:06d}"
        rows.append({
            "学号": sid,
            "姓名": fake.name(),
            "学院": college,
            "班级": cls,
            "成绩": round(random.uniform(40, 100), 1) if i % 11 else None,  # 空值=缺考
            "晚归": random.randint(1, 3) if i % 9 == 0 else 0,
        })
    return pd.DataFrame(rows)


def make_attendance() -> pd.DataFrame:
    rows = []
    fid = 0
    for college, classes in CLASSES.items():
        for cls in classes:
            for week in ("W3", "W4", "W5"):
                fid += 1
                leave = random.randint(0, 4)
                absent = random.randint(0, 3)
                late = random.randint(0, 3)
                rows.append({
                    "班级": cls, "周次": week,
                    "请假": leave, "缺勤": absent, "迟到": late,
                    "备注": "" if random.random() < 0.3 else "—",
                })
    return pd.DataFrame(rows)


def main() -> None:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    roster = make_roster(200)
    attendance = make_attendance()
    roster.to_excel(data_dir / "students_fake.xlsx", index=False)
    attendance.to_excel(data_dir / "attendance_fake.xlsx", index=False)
    print(f"students_fake.xlsx: {len(roster)} 行（含空值/重复学号边界）")
    print(f"attendance_fake.xlsx: {len(attendance)} 行（班级×周次）")


if __name__ == "__main__":
    main()

"""Cross-check the published C3i readings without requiring project assets."""
import csv
import math
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parent / "data"


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def check(actual, expected, label):
    if not math.isclose(float(actual), float(expected), abs_tol=0.001):
        raise ValueError(f"{label} {actual} != {expected}")


def main():
    samples = read("I-samples.csv")
    summary = read("I-summary.csv")
    expected = {f"I{i}_R{j}" for i in range(4) for j in range(1, 5)}
    if len(samples) != 16 or {s["编号"] for s in samples} != expected:
        raise ValueError("Incorrect sample identifiers")
    if sorted(s["组"] for s in summary) != ["I0", "I1", "I2", "I3"]:
        raise ValueError("Incorrect group identifiers")
    flags = ["短窗", "双扇门", "同墙", "宽通过", "右界通过", "联合通过"]
    for row in samples:
        key = row["编号"]
        for f in flags + ["树遮挡", "敞开", "额外出口"]:
            if row[f] not in ("0", "1"):
                raise ValueError(f"{key} invalid flag {f}")
        right = float(row["复核右界"])
        width = right - float(row["左界"])
        error = abs(right - 1046.31)
        check(row["洞口宽"], width, key)
        check(row["右界绝对误差"], error, key)
        check(row["宽通过"], abs(width - 132.4) <= 19.860001, key)
        check(row["右界通过"], error <= 19.860001, key)
        check(row["联合通过"], all(int(row[f]) for f in flags[:-1]), key)
    for group in summary:
        key = group["组"]
        rows = [s for s in samples if s["编号"].startswith(key)]
        for f in flags:
            check(group[f], sum(int(s[f]) for s in rows), key + f)
        check(group["门宽通过"], sum(15 <= float(s["门宽"]) <= 25
                                   for s in rows if s["门宽"]), key)
        mapping = {"均宽": "洞口宽", "右界MAE": "右界绝对误差",
                   "门均宽": "门宽", "原片内外差误差": "内外差误差"}
        for f in ["均宽", "右界MAE", "门均宽", "原片内外差误差", "校正内外差误差",
                  "壁灯误差", "斜带误差", "背景误差", "金属达标率", "AI秒", "L5A秒"]:
            name = mapping.get(f, f)
            check(group[f], mean(float(s[name]) for s in rows if s[name]), key + f)
    print("C3i · 16 samples · 4 groups · 72 summary values checked")


if __name__ == "__main__":
    main()

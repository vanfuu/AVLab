"""核对历史判读与汇总表。只用标准库，不读工程或图像。"""
import csv
from math import isclose
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parent / "data"
RIGHT = 1046.31
WIDTH = 132.4
LIMIT = WIDTH * 0.15


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def aggregate(group, rows):
    def total(key):
        return sum(int(r[key]) for r in rows)

    def avg(key):
        return mean(float(r[key]) for r in rows)

    light = [avg(k) for k in ("壁灯误差", "斜带误差", "背景均差", "金属达标百分比")]
    timing = [avg("AI秒"), avg("L5A秒")]
    if group.startswith("G"):
        keys = ("入口", "短窗", "双扇门", "树木")
        joint = sum(all(int(r[k]) for k in keys) for r in rows)
        automatic = mean(abs(float(r["自动右界"]) - RIGHT) for r in rows)
        return [*map(total, keys), joint, total("额外出口"), total("同墙通过"),
                automatic, avg("右界误差"), *timing, light[0], avg("固定内外误差"), *light[1:]]
    return [total("短窗"), total("双扇门"), total("同墙通过"), avg("洞口宽度"),
            avg("右界误差"), avg("门宽"),
            sum(abs(float(r["洞口宽度"]) - WIDTH) <= LIMIT for r in rows),
            sum(float(r["右界误差"]) <= LIMIT for r in rows),
            avg("动态内外误差"), avg("校正动态内外误差"), *light, *timing]


def main():
    records = read("samples.csv")
    samples = {r["编号"]: r for r in records}
    groups = [f"{stage}{i}" for stage in "GH" for i in range(4)]
    expected = {f"{g}_R{i}" for g in groups for i in range(1, 5)}
    check(len(records) == len(expected) and set(samples) == expected, "缺号或重号")
    for key, r in samples.items():
        source = key.replace("H0_", "G1_")
        check(r["原片来源"] == source, key + " 来源不符")
        for field in ("AI秒", "L5A秒", "复核右界", "门宽", "金属达标百分比"):
            check(key == source or float(r[field]) == float(samples[source][field]), key + " 复用差异 " + field)
        delta = abs(float(r["复核右界"]) - RIGHT)
        check(isclose(delta, float(r["右界误差"]), abs_tol=0.011), key + " 右界误差不符")
    summaries = read("G-summary.csv") + read("H-summary.csv")
    check([r["组"] for r in summaries] == groups, "汇总组别不符")
    count = 0
    for entry in summaries:
        group = entry["组"]
        rows = [samples[f"{group}_R{i}"] for i in range(1, 5)]
        values = aggregate(group, rows)
        fields = list(entry)[1:]
        check(len(values) == len(fields), group + " 列数不符")
        for field, value in zip(fields, values):
            # 逐张记录与原汇总分别四舍五入，像素坐标最粗到 0.01。
            check(isclose(value, float(entry[field]), abs_tol=0.006),
                  f"{group} {field} 复算 {value}，历史 {entry[field]}")
            count += 1
    unique = len({r["原片来源"] for r in records})
    print(f"通过 · {len(records)} 条记录 · {unique} 个原片来源 · {count} 个汇总值")


if __name__ == "__main__":
    main()

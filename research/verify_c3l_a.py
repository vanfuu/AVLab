"""Check the anonymous two-view measurements. Does not re-render private inputs."""
import csv
from math import isfinite
from pathlib import Path
from statistics import mean


def load(name):
    file = Path(__file__).parent / "data" / ("L-" + name + ".csv")
    with file.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def verify():
    rows = load("sampling")
    spots = load("spots")
    data = {row["id"]: row for row in rows}
    assert len(rows) == len(data) == 14 and len(spots) == 49
    ref = {}
    print("group  seconds   crop    window    door   seam   lamps   lamp MAE")
    for i, spp in enumerate([16, 4, 8, 16, 32, 64, 64]):
        pair = [data[v + "A" + str(i)] for v in "PQ"]
        delta = []
        for row, count in zip(pair, [4, 3]):
            assert (int(row["spp"]), int(row["OIDN"]), int(row["adaptive"])) == (spp, int(i > 0), int(i == 6))
            assert float(row["seconds"]) > 0 and int(row["lamp_n"]) == count
            assert all(isfinite(float(value)) for k, value in row.items() if k != "id")
            subset = [pt for pt in spots if pt["id"] == row["id"]]
            assert sorted(int(pt["point"]) for pt in subset) == list(range(1, count + 1))
            for pt in subset:
                value, target = float(pt["delta"]), float(pt["ref"])
                key = (pt["id"][0], pt["point"])
                assert -255 <= value <= 255 and 20 < target <= 255
                assert target == ref.setdefault(key, target)
                delta.append(abs(value - target))
            assert sum(float(pt["delta"]) > 20 for pt in subset) == float(row["lamp_hits"])
        avgs = [mean(float(row[k]) for row in pair) for k in
                ("seconds", "roi_err", "window_err", "door_err", "seam_delta")]
        hits = sum(int(float(row["lamp_hits"])) for row in pair)
        print(f"A{i}    " + " ".join(f"{v:7.2f}" for v in avgs) + f"   {hits}/7   {mean(delta):7.2f}")


if __name__ == "__main__":
    verify()

"""Recompute C3j paired summaries. Does not replace visual review."""
import csv
from statistics import mean, pstdev
from pathlib import Path

with (Path(__file__).parent/'data'/'J-results.csv').open(encoding='utf-8') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({v['output'] for v in rows}) == 22
for key, count, sources in [('A',4,1), ('B',4,4), ('C',4,4), ('D',10,4)]:
    group = [a for a in rows if a['output'].startswith(key)]
    donors = {a['donor']:a for a in group}
    assert len(group)==count and len(donors)==sources
    assert len({a['host'] for a in group})==count
    for a in group:
        assert int(a['right'])-int(a['left'])==int(a['width'])
        assert a['outside_changed']=='0'
        assert all(a[c]=='1' for c in ['same_wall','window','double_door','opening','tree'])
        assert abs(float(a['right'])-1046.31)<=19.86 and abs(float(a['width'])-132.4)<=19.86
        assert abs(float(a['local_right'])-1046.31)<=19.86 and abs(float(a['local_width'])-132.4)<=19.86
    stats = [mean(float(a[c]) for a in group) for c in ['host_L5_error','patch_error','L5_error']]
    stats.append(pstdev(float(a['L5_error']) for a in group))
    better = sum(float(a['L5_error'])<float(a['host_L5_error']) for a in group)
    signals = [sum(float(a[c])>20 for a in donors.values() if a[c]) for c in ['min_signal_local','min_signal_final']]
    print(key, count, sources, *[round(x,2) for x in stats], better, signals if key in 'BC' else '-')

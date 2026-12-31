"""Audit cross-stage reuse and count flags in the released C3l-C records."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'


def read(name):
    with (DATA / (name + '-results.csv')).open(encoding='utf-8') as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == 32
    return {r['id']: {k: int(v) for k, v in r.items() if k != 'id'} for r in rows}


def main():
    prev, curr = read('LB'), read('LC')
    assert set(curr) == {v+g+r for v in 'PQ' for g in '0123' for r in '1234'}
    for (v, g, r), row in curr.items():
        if g in '01':
            assert row == prev[v + ('3' if g == '0' else 'M') + r]
        assert all(x in (0, 1) for k, x in row.items() if k not in ('spots', 'n_sites'))
        assert 0 <= row['spots'] <= row['n_sites'] == (4 if v == 'P' else 3)
        assert row['spatial'] == all(row[k] for k in 'size open window doors samewall tree end'.split())
        assert row['strict'] == row['spatial'] * row['leaves']
    fields = 'end window doors samewall spatial strict metal walllamp strip spots'.split()
    print('Group view', *fields)
    for g in '0123':
        for views in ('P', 'Q', 'PQ'):
            totals = [sum(curr[v+g+r][key] for v in views for r in '1234') for key in fields]
            print('C'+g, views, *totals)


if __name__ == '__main__':
    main()

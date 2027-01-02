"""Audit cross-stage reuse and count flags in the released C3l-F records."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'


def read(name):
    with (DATA / (name + '-results.csv')).open(encoding='utf-8') as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == (56 if name=='LE' else 32)
    return {r['id']: {k: int(v) for k, v in r.items() if k != 'id'} for r in rows}


def main():
    prev, curr = read('LE'), read('LF')
    groups = ['E0','E1','D3','F0']
    assert set(curr) == {g[0]+v+g[1]+r for v in 'PQ' for g in groups for r in '1234'}
    for (phase,v,g,r), row in curr.items():
        if phase!='F':
            src = prev[phase+v+g+r]
            assert {k: row[k] for k in src} == src
        assert 0<=row['seam']<=2 and 0<=row['off']<=4
        assert row['solid'] + row['glass'] + row['unclear'] == 1
        assert row['floor'] + row['window'] + row['lost'] == 1
        assert row['joint'] == row['strict'] * row['solid']
        assert all(x in (0, 1) for k, x in row.items() if k not in ('spots', 'n_sites', 'seam', 'off'))
        assert 0 <= row['spots'] <= row['n_sites'] == (4 if v == 'P' else 3)
        assert row['spatial'] == all(row[k] for k in 'size open window doors samewall tree end'.split())
        assert row['strict'] == row['spatial'] * row['leaves']
    for g, pair in zip(groups, [(0,1), (2,2), (2,2), (2,3)]):
        assert tuple(sum(curr[g[0]+v+g[1]+r]['joint'] for r in '1234') for v in 'PQ') == pair
    assert curr['FQ02']['joint'] == 1
    assert sum(row['joint'] for k,row in curr.items() if k.startswith('F') and k != 'FQ02') == 4
    fields = 'end window floor lost doors samewall spatial strict solid glass unclear joint metal walllamp strip spots seam off'.split()
    print('Group view', *fields)
    for g in groups:
        for views in ('P', 'Q', 'PQ'):
            totals = [sum(curr[g[0]+v+g[1]+r][key] for v in views for r in '1234') for key in fields]
            print(g, views, *totals)


if __name__ == '__main__':
    main()

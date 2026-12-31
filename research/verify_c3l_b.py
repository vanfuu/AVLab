"""Validate the released field counts without project images."""
import csv
from pathlib import Path


def main():
    with (Path(__file__).parent / 'data' / 'LB-results.csv').open(encoding='utf-8') as src:
        samples = list(csv.DictReader(src))
    assert len(samples) == 32
    data = {r['id']: {k: int(v) for k, v in r.items() if k != 'id'} for r in samples}
    assert set(data) == {c+g+r for c in 'PQ' for g in '036M' for r in '1234'}
    for key, row in data.items():
        assert all(v in (0, 1) for k, v in row.items() if k not in ('spots', 'n_sites'))
        assert 0 <= row['spots'] <= row['n_sites'] == (4 if key[0] == 'P' else 3)
        assert row['spatial'] == all(row[k] for k in 'size open window doors samewall tree end'.split())
        assert row['strict'] == row['spatial'] * row['leaves']
    expected = {'0': (1, 0, 1, 0, 13, 4), '3': (4, 2, 5, 3, 21, 6),
                '6': (4, 0, 3, 3, 23, 4), 'M': (4, 3, 5, 5, 22, 6)}
    for g, ref in expected.items():
        def count(field, views='PQ', rounds='1234'):
            return sum(data[c+g+r][field] for c in views for r in rounds)
        actual = (count('spatial','P'), count('spatial','Q'), count('spatial',rounds='123'),
                  count('strict'), count('spots'), count('strip'))
        assert actual == ref, (g, actual)
        print(g, actual)


if __name__ == '__main__':
    main()

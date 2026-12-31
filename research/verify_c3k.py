"""Cross-check C3k measurements, without access to private images."""
import csv
from pathlib import Path
from statistics import mean, pstdev

def rows(key):
    with (Path(__file__).parent/'data'/('K-'+key+'.csv')).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

samples = rows('results')
v = {r['id']: r for r in samples}
assert len(samples) == len(v) == 52
assert len(rows('outside')) == 32
assert max(float(r['other_MAE']) for r in rows('outside')) < .0225
for k, r in v.items():
    tol = float(r['ref_width']) * .15
    assert max(float(r['width_error']),float(r['right_error'])) <= tol
    assert int(r['joint']) == int(r['features']) * int(r['occlusion']) * int(r['geometry'])
    if len(k) == 4:
        assert k[:3] in v and r['outside'] == '0'
        assert (int(r['foreground']) == 0) == (k[-1] == 'Z')
controls = rows('controls')
assert len(controls) == 20
assert all(r['new_route'] == r['old_route'] in ('manual','keep') for r in controls)
assert sum(r['screen']=='flag' for k,r in v.items() if len(k)==3)==10
assert sum(int(r['joint']) for k,r in v.items() if len(k)==3)==17
for g, expected in [('B',(9.05,21.78,5.77,3,3)),('C',(17.32,24.68,5.05,26,19))]:
    ids = [c+g+str(i) for c in 'PQ' for i in range(1,5)]
    assert all(v[k+p]['joint']=='1' for k in ids for p in ('','N','Z'))
    after = [float(v[k+'Z']['after']) for k in ids]
    hits = []
    for p in ('','Z'):
        obs=[r for r in rows('spots') if r['id'] in {k+p for k in ids}]
        assert sum(int(r['total']) for r in obs) == 28
        hits.append(sum(int(r['hits']) for r in obs))
    assert (round(mean(float(v[k]['brightness']) for k in ids),2),
            round(mean(after),2), round(pstdev(after),2), *hits) == expected
print('C3k verified: 20 sources, 16 pairs, 2 viewpoints')

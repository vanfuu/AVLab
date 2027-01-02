"""Audit anonymized retrospective screening against the archived LF labels."""
from pathlib import Path
import csv
from collections import Counter
from c3m_checks import screen

def read(filename):
    with (Path(__file__).parent / 'data' / filename).open(encoding='utf-8') as f:
        return {r['id']: r for r in csv.DictReader(f)}

def main():
    old = read('LF-results.csv')
    data = read('M-flags.csv')
    assert len(old)==32 and old.keys()==data.keys()
    counts = Counter()
    for k, r in data.items():
        b = {x:int(v) for x,v in old[k].items() if x!='id'}
        truth = dict(window=-1 if b['lost'] else b['floor'],
                     door=-1 if b['unclear'] else b['glass'],
                     end=1-b['end'], light=b['strip'], seam1=-1, seam2=-1)
        part = 'cal' if k[0]+k[2] in ('D3','E0') else 'check'
        for name, ref in truth.items():
            assert r[name] in ('flag','review','clear')
            for group in ('all',part):
                counts[group,name[:4],ref,r[name]]+=1
    # (abnormal, normal, unclear), with flag / review / clear per triple
    expected = {
        'all': [(2,1,0,0,2,21,0,6,0), (3,0,1,1,0,22,1,0,4),
                (0,0,0,0,1,31,0,0,0), (23,0,0,0,0,9,0,0,0),
                (0,0,0,0,0,0,1,1,62)],
        'check': [(2,0,0,0,2,10,0,2,0), (0,0,1,1,0,12,1,0,1),
                  (0,0,0,0,1,15,0,0,0), (11,0,0,0,0,5,0,0,0),
                  (0,0,0,0,0,0,1,1,30)]
    }
    for group, stats in expected.items():
        for name, target in zip(['wind','door','end','ligh','seam'],stats):
            assert tuple(counts[group,name,x,y] for x in (1,0,-1)
                         for y in ('flag','review','clear'))==target
    # Synthetic feature vectors, no project assets.
    x = dict(jamb=20,ext=20,sill=10,support=.9,under=20,green=.015,
             warm=.6,sky=.1,d1=-4,d2=1,peak1=9,peak2=2,view='P')
    assert screen(x)==dict(window='flag',door='flag',end='flag',light='flag',
                           seam1='flag',seam2='review')
    x.update(view='Q',support=.4,green=0,warm=.1,peak2=10)
    assert screen(x)==dict(window='review',door='clear',end='clear',light='clear',
                           seam1='flag',seam2='clear')
    print('Verified C3m: 32 records, 192 screening decisions, two synthetic cases.')

if __name__=='__main__':
    main()

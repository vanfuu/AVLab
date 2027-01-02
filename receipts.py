"""Single-writer research journal. Offline only. Never dispatches or retries."""
import argparse
import json
from pathlib import Path
import re
from trial import digest, read_image, save, source


def checked(value, message):
    if not value:
        raise ValueError(message)


def load(path):
    def unique(items):
        data = dict(items)
        checked(len(data) == len(items), 'duplicate key')
        return data
    return json.loads(path.read_text(encoding='utf8'), object_pairs_hook=unique)


def plan(root):
    path = source(root, '.', 'plan.json')
    data = load(path)
    token = digest(path)
    jobs = data['jobs']
    checked(jobs and re.fullmatch('[A-Za-z0-9_-]{1,64}',data['batch']), 'invalid batch')
    seen = set()
    for key, job in jobs.items():
        checked(re.fullmatch('[A-Za-z0-9_-]{1,64}',key) and key.lower() not in seen,'invalid id')
        seen.add(key.lower())
        checked(all(isinstance(job[k],str) and job[k].strip() for k in
                    ['view','group','prompt','version']), 'missing metadata')
        checked(type(job['round']) is int and job['round']>0, 'invalid round')
        items = job['inputs']
        checked([v['role'] for v in items] in (['color','light'],['color','light','material']),
                'wrong input order')
        if len(items)==3:
            checked(job.get('legend','').strip(), 'missing legend')
        checked(len(set(v['sha'] for v in items))==len(items), 'duplicate input')
        for v in items:
            checked(v['camera']==data['cameras'][job['view']] and
                    re.fullmatch('[0-9a-f]{64}',v['camera']), 'camera mismatch')
            checked(digest(source(root,'input',v['file']))==v['sha'], 'input mismatch')
    return jobs,token


def journal(root, action='status', key=None, receipt=None, expected=None):
    jobs,token = plan(root)
    events = root/'events'
    checked(not events.is_symlink(), 'invalid events folder')
    if action=='init':
        events.mkdir()
        save({'plan':token},events/'freeze.json')
    checked(load(source(root,'events','freeze.json'))=={'plan':token}, 'plan changed')
    known = {'freeze.json'}
    states = {}
    seen = set()
    def check_result(k,r):
        f = source(root,'ai',k+'.png')
        checked(r['receipt'].strip() and r['sha']==digest(f), 'unbound result')
        image = read_image(f)
        checked(image['rgb'] not in seen,'duplicate RGB')
        seen.add(image['rgb'])
    for k,j in jobs.items():
        state='not_started'
        for verb in ('issue','fail','accept','reuse'):
            path = source(root,'events',k+'.'+verb+'.json')
            if not path.exists():
                continue
            known.add(path.name)
            item = load(path)
            checked((item['plan'],item['key'],item['action'])==(token,k,verb),'wrong event')
            checked(item['receipt'].strip(),'missing receipt')
            if verb in ('accept','fail'):
                checked(state=='issue','no unique dispatch')
                checked(item['dispatch']==dispatch,'wrong dispatch')
            else:
                checked(state=='not_started' and bool(j.get('reuse'))==(verb=='reuse'),'invalid branch')
            if verb=='issue':
                dispatch=item['receipt']
            if verb in ('accept','reuse'):
                check_result(k,item)
                if verb=='reuse':
                    checked(item['receipt']==j['reuse']['source'] and item['sha']==j['reuse']['sha'],
                            'wrong reuse')
            state=verb
        if state not in ('accept','reuse') and source(root,'ai',k+'.png').exists():
            state='quarantine'
        states[k]=state
    checked(known=={f.name for f in events.iterdir()}, 'unknown event')
    if action in ('init','status'):
        extras=sorted(p.name for p in (root/'ai').glob('*.png') if p.stem not in jobs)
        return dict(plan=token,states=states,unassigned=extras)
    checked(key in jobs and receipt and receipt.strip(),'job and receipt required')
    job=jobs[key]
    entry=dict(plan=token,key=key,action=action,receipt=receipt)
    if action in ('accept','reuse'):
        checked(states[key]=='quarantine','missing output or already recorded')
        entry['sha']=expected
        check_result(key,entry)
    issued=source(root,'events',key+'.issue.json')
    checked(not (events/(key+'.fail.json')).exists(),'failed job, start a new revision')
    if action in ('accept','fail'):
        checked(issued.exists() and not job.get('reuse'),'no dispatch')
        checked(action!='fail' or states[key]=='issue','unexpected output')
        entry['dispatch']=load(issued)['receipt']
    elif action=='issue':
        checked(states[key]=='not_started' and not job.get('reuse'),'do not repeat')
    elif action=='reuse':
        checked(not issued.exists() and job.get('reuse')==dict(source=receipt,sha=expected),'wrong source')
    else:
        raise ValueError('unknown action')
    save(entry,events/(key+'.'+action+'.json'))
    return entry


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('action',choices=['init','issue','fail','accept','reuse','status'])
    p.add_argument('key',nargs='?')
    p.add_argument('receipt',nargs='?')
    p.add_argument('expected',nargs='?')
    print(json.dumps(journal(**vars(p.parse_args())),indent=2))

"""Single operator project layer. Use trusted local inputs only."""
from av02 import *
from archive import archive,restore
from contextlib import ExitStack
import zipfile,tempfile,platform
from collections import Counter
BUILD='0.2-dev3'
NEXT={'ready':('待交接','核对双图与权限，再发放一次'),'issued':('待回收','查原渠道与回执，禁止重发'),'received':('待处理','运行本地续算'),'processing':('可续算','运行本地续算'),'review':('待复核','打开局部复核，填八项判断'),'hold':('暂缓','查看上次依据，复查或另立修订'),'approved':('已通过','核对指定交付图')}
def create(root,spec):
 require(not root.exists(),'请使用新项目目录')
 cfg=read(spec);base=spec.parent
 root.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
  p=Path(tmp)/'new';p.mkdir()
  h=dict(build=BUILD,engine=VERSION,created=stamp(),code=ident(cfg['code']),revision=ident(cfg['revision']),owner=cfg['owner'].strip(),project=cfg['project'].strip(),python=platform.python_version(),jobs=[])
  require(h['owner'] and h['project'] and cfg['jobs'],'项目资料不全')
  if cfg.get('bundle'):
   f=base/cfg['bundle']
   require(not f.is_symlink() and f.is_file() and hashfile(f)==cfg['sha256'],'源包指纹错误')
   with zipfile.ZipFile(f)as z:require(any(n.lower().endswith('.blend') for n in z.namelist()) and z.testzip() is None,'源包需含 Blender 工程')
   shutil.copyfile(f,p/'source.zip');h['bundle']=cfg['sha256']
  for j in cfg['jobs']:
   key=ident(j['id']);kind=j['kind']
   require(kind in ['production','research'],'用途未知')
   require(all(key.lower()!=k['id'].lower() for k in h['jobs']),'任务重复')
   s=freeze(p/'work'/key,base/j['source'],key,kind)
   require(s['project']==h['project'],'禁止混入其他项目')
   h['jobs'].append(dict(id=key,kind=kind,request=s['request'],method=j['method']))
  save(p/'register.json',h);atomic(p/'register.sha256',hashfile(p/'register.json'));board(p);p.rename(root)
def registration(p):
 require(hashfile(p/'register.json')==(p/'register.sha256').read_text(),'项目登记被修改')
 h=read(p/'register.json')
 require(h['build']==BUILD and h['engine']==VERSION,'项目版本不匹配')
 ident(h['code']);ident(h['revision'])
 if 'bundle' in h:require(hashfile(p/'source.zip')==h['bundle'],'冻结源包不匹配')
 ids=[ident(j['id']) for j in h['jobs']]
 require(ids and len(ids)==len(set(i.lower() for i in ids)) and sorted(ids)==sorted(f.name for f in (p/'work').iterdir() if f.is_dir() and f.name!='.batch-history'),'任务缺失或多出')
 return h
def inspect_all(p,h):
 used=set();states=[];seen=set()
 for j in h['jobs']:
  d=p/'work'/j['id'];s=read(d/'state.json');integrity(d,s)
  c=read(d/'input/project.json')
  require(s['version']==VERSION and s['project']==h['project']==c['project'] and all(s[k]==j[k] for k in ('id','kind','request')),'登记不匹配')
  require(all(s[k]==c[k]for k in ['camera','view','mode','route']) and s['condition']==c['state'],'任务标签不匹配')
  require(j['method'] in c['methods'] and s['kind'] in ('research','production'),'方法或用途异常')
  require(s['events'][-1][1]==s['phase'],'任务事件不匹配')
  if s['kind']=='production':
   for ref in ('camera','view'):
    label=(ref,s[ref],s['condition']);require(label not in used,'同机位同工况重复生产');used.add(label)
   if s.get('raw'):
    require(s['receipt']['rgb'] not in seen,'生产任务重复原片');seen.add(s['receipt']['rgb'])
  if s['phase']=='approved':
   a=s['reviews'][-1]['form']
   from local_review import regions,verdict
   require(verdict(regions(c),a),'构件复核未通过')
   require(all(s[k]==a[k]for k in ('id','request','raw')) and all(a[k].strip()for k in ('location','reviewer','evidence')) and set(a['checks'])==set(DIM) and a['checks'][DIM[0]]=='通过' and set(a['checks'].values())<={'通过','不适用'},'通过记录缺少有效复核')
   require(j['method']+'.png' in s['outputs'],'缺少指定成片')
  states.append({**s,'method':j['method']})
 return states
def board(p):
 f=p/'index.html'
 try:
  h=registration(p);rows=inspect_all(p,h)
  from panel import render
  atomic(f,render(h,rows,NEXT))
  return dict(project=h['project'],counts=dict(Counter(s['phase'] for s in rows)))
 except Exception as e:
  if (p/'register.json').exists():atomic(f,'<!doctype html><meta charset="utf-8"><h1>项目校验未通过，暂停交付</h1>'+html.escape(str(e)))
  raise
def package(p,dest,release=False):
 require(not dest.exists() and p.resolve() not in dest.resolve().parents,'归档放在项目外，使用新文件名')
 dest.parent.mkdir(parents=True,exist_ok=True)
 with lock(p),tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
  td=Path(tmp);h=registration(p);files={};zout=td/'out.zip'
  if release:
   with ExitStack()as st:
    for j in sorted(h['jobs'],key=lambda j:j['id']):st.enter_context(lock(p/'work'/j['id']))
    rows=[s for s in inspect_all(p,h) if s['kind']=='production']
    require(rows and all(s['phase']=='approved' for s in rows),'必须有生产任务且全部通过复核')
    require('bundle' in h,'先登记冻结工程包')
    items=[]
    for s in rows:
     name=s['method']+'.png';source=p/'work'/s['id']/'result'/name
     key=h['code']+'_'+h['revision']+'_'+s['id']+'.png'
     target=td/key;shutil.copyfile(source,target)
     require(hashfile(target)==s['outputs'][name],'成片变更')
     items.append(dict(file=key,view=s['view'],condition=s['condition'],size=image(source),sha256=hashfile(target)))
     files[key]=target
    save(td/'manifest.json',dict(project=h['project'],revision=h['revision'],images=items))
    files['manifest.json']=td/'manifest.json'
  else:
   inspect_all(p,h);archive(p/'work',td/'tasks.zip')
   files={'tasks.zip':td/'tasks.zip','register.json':p/'register.json','register.sha256':p/'register.sha256'}
   if 'bundle'in h:files['source.zip']=p/'source.zip'
   save(td/'snapshot.json',dict(build=BUILD,at=stamp(),hashes={n:hashfile(f) for n,f in files.items()}));files['snapshot.json']=td/'snapshot.json'
  with zipfile.ZipFile(zout,'x')as z:
   for n,f in files.items():z.write(f,n)
  with zipfile.ZipFile(zout)as z:require(z.testzip() is None,'压缩包无法读取')
  if release:check_delivery(zout)
  else:recover(td/'roundtrip',zout)
  os.link(zout,dest)
 return dict(files=len(files),sha256=hashfile(dest))
def check_delivery(src):
 with zipfile.ZipFile(src)as z:
  a=json.loads(z.read('manifest.json'))['images']
  require(a and len(z.namelist())==len(a)+1==len(set(z.namelist())) and set(z.namelist())=={'manifest.json',*(r['file'] for r in a)},'交付清单异常')
  for r in a:
   require(re.fullmatch('[a-zA-Z0-9_-]+[.]png',r['file']) and hashlib.sha256(z.read(r['file'])).hexdigest()==r['sha256'],'交付图片错误')
  return len(a)
def recover(p,src):
 require(not p.exists(),'恢复到空白新路径');p.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(src) as z,tempfile.TemporaryDirectory(dir=p.parent) as tmp:
  td=Path(tmp);r=td/'new';r.mkdir();a=json.loads(z.read('snapshot.json'));names=z.namelist()
  base={'register.json','register.sha256','tasks.zip'}
  require(a['build']==BUILD and set(a['hashes']) in (base,base|{'source.zip'}) and set(names)=={'snapshot.json',*a['hashes']} and len(names)==len(set(names)),'备份内容异常')
  for n,digest in a['hashes'].items():
   f=(td if n=='tasks.zip' else r)/n
   with z.open(n)as x,f.open('xb') as out:shutil.copyfileobj(x,out)
   require(hashfile(f)==digest,'内部归档指纹错误')
  restore(r/'work',td/'tasks.zip');h=registration(r)
  require(('bundle'in h)==(r/'source.zip').exists(),'工程包状态异常')
  ans=board(r);r.rename(p);return ans
if __name__=='__main__':
 def main():
  a=argparse.ArgumentParser();a.add_argument('action',choices=['init','status','checkpoint','restore','deliver','verify']);a.add_argument('path',type=Path);a.add_argument('file',type=Path,nargs='?')
  args=a.parse_args();p=args.path.resolve();key=args.action
  if key=='status':return board(p)
  if key=='verify':return dict(images=check_delivery(p))
  require(args.file,'缺少清单或归档路径');f=args.file.resolve()
  if key=='init':create(p,f);return board(p)
  if key=='restore':return recover(p,f)
  board(p);return package(p,f,key=='deliver')
 try:print(json.dumps(main(),ensure_ascii=False))
 except Exception as ex:print('停止 ·',ex,file=sys.stderr);sys.exit(1)

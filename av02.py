"""AVLab 0.2 development snapshot. Local orchestration, no remote generation."""
import argparse,fcntl,hashlib,html,json,os,shutil,subprocess,sys,time,uuid,re
from datetime import datetime,timezone
from pathlib import Path
from contextlib import contextmanager
from PIL import Image
HOME=Path(__file__).resolve().parent
ENGINE=HOME/'engine_run.py'
VERSION='0.2-dev3'
def require(v,msg):
 if not v:raise ValueError(msg)
def hashfile(f):
 with Path(f).open('rb')as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def read(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def atomic(f,data):
 tmp=f.with_name('.'+uuid.uuid4().hex)
 with tmp.open('w',encoding='utf-8')as h:
  h.write(data);h.flush();os.fsync(h.fileno())
 os.replace(tmp,f)
def save(f,data):atomic(f,json.dumps(data,ensure_ascii=False,indent=2))
def stamp():return datetime.now(timezone.utc).isoformat()
def image(f):
 with Image.open(f)as im:
  require(im.format=='PNG' and (im.mode in ['L','RGB','RGBA'] or (f.parent.name=='result' and im.mode=='P' and 'transparency' not in im.info))and im.n_frames==1,'需要单帧 PNG')
  require(min(im.size)>=128 and max(im.size)<=8192 and im.width*im.height<=16000000,'图片尺寸超界')
  if im.mode=='RGBA':require(im.getchannel('A').getextrema()==(255,255),'图片不可透明')
  im.load();return im.size
def ident(k):
 require(re.fullmatch('[a-zA-Z0-9_-]{1,80}',k),'任务编号限英文、数字、下划线、短横线');return k
def verify(d):
 q=read(d/'request.json')
 require(q['images']==['on.png','guide.png']and q['count']==1 and q['text']=='prompt.txt','必须为双图单次交接')
 require({'on.png','guide.png','prompt.txt','project.json'}<=q['files'].keys(),'缺交接字段')
 for n,h in q['files'].items():
  require(Path(n).name==n and not (d/n).is_symlink() and hashfile(d/n)==h,'输入变动 '+n)
 require(image(d/'on.png')==image(d/'guide.png')and q['files']['on.png']!=q['files']['guide.png'],'双图重复或尺寸错误')
 cfg=read(d/'project.json')
 from local_review import regions
 regions(cfg)
 require(all(q[x]==cfg[x]for x in ('project','view','state')),'交接项目或工况不符')
 require('occlusion.json' in q['files'] and q['occlusion']==read(d/'occlusion.json')['action']==cfg.get('occlusion',{}).get('action','verify'),'E16 遮挡动作不一致')
 require(q['occlusion'] in ('verify','opaque_proxy','rebuild'),'遮挡操作无效')
 require(q['occlusion']!='opaque_proxy' or (cfg['mode']!='定稿还原' and {'mask.png','before_on.png','before_guide.png'}<=q['files'].keys()),'需提供代理范围证据')
 require(cfg['mode'] in ['定稿还原','创意探索','局部推敲'] and cfg['route'] in ['B','T4','FP'],'设计模式或路线异常')
 require(cfg['mode']!='定稿还原' or cfg['editable']=={},'定稿不开放构件')
 require(cfg['mode']=='定稿还原' or (cfg['editable'] and cfg['methods']==['L3']),'探索或局部须列出开放范围且只输出 L3')
 require(cfg['methods'] and 'L3' in cfg['methods'] and set(cfg['methods'])<={'L3','L5-A','Delta2','Delta5'},'处理方式无效')
 require((d/'prompt.txt').read_text().strip(),'空提示词')
 return q,cfg
@contextmanager
def lock(d):
 d.mkdir(exist_ok=True,parents=True)
 with (d/'.lock').open('a')as fp:
  fcntl.flock(fp,fcntl.LOCK_EX)
  try:yield
  finally:fcntl.flock(fp,fcntl.LOCK_UN)
def commit(d,s,phase,**rest):
 s.update(rest);s['phase']=phase;s['events'].append([stamp(),phase]);save(d/'state.json',s)
def integrity(d,s):
 require(s['phase']in {'ready','issued','received','processing','review','hold','approved'},'未知状态')
 require(s['id']==d.name and all(Path(n).name==n for n in s.get('outputs',{})),'任务或输出路径异常')
 require((s['phase']in ('ready','issued'))==(not s.get('raw')),'回收记录不一致')
 require((s['phase'] in ('review','hold','approved'))==bool(s.get('outputs')),'输出记录不一致')
 require(s['phase']=='ready' or s.get('token'),'缺少交接记录')
 require(hashfile(d/'input/request.json')==s['request'],'请求已变更')
 verify(d/'input')
 if s.get('raw'):
  require(hashfile(d/'raw.png')==s['raw'],'原片已变更')
  rec=s.get('receipt',{})
  require(rec.get('file')==s['raw'] and (s['kind']!='production' or rec.get('confirmed')),'缺少本版收图确认，请使用原版本恢复')
 for n,h in s.get('outputs',{}).items():require(hashfile(d/'result'/n)==h,'输出已变更 '+n)
def freeze(d,src,key,kind='production'):
 with lock(d):
  req,cfg=verify(src);identity=hashfile(src/'request.json')
  if (d/'state.json').exists():
   s=read(d/'state.json');require(s['request']==identity and s['kind']==kind,'同名任务变更被拒绝');integrity(d,s);return s
  if not (d/'input').exists():
   tmp=d/('prepare-'+uuid.uuid4().hex);tmp.mkdir()
   for n in [*req['files'],'request.json']:shutil.copyfile(src/n,tmp/n)
   verify(tmp);tmp.rename(d/'input')
  require(hashfile(d/'input/request.json')==identity,'恢复前核对输入')
  s=dict(version=VERSION,id=ident(key),kind=kind,events=[],request=identity,view=cfg['view'],project=cfg['project'],camera=cfg['camera'],mode=cfg['mode'],route=cfg['route'],condition=cfg['state'])
  commit(d,s,'ready');return s
def reserve(d):
 with lock(d):
  s=read(d/'state.json');integrity(d,s);require(s['phase']=='ready','已交接或已处理，禁止重新提交')
  token=uuid.uuid4().hex;commit(d,s,'issued',token=token)
  return dict(token=token,request=str(d/'input/request.json'),images=[str(d/'input'/n)for n in ['on.png','guide.png']],prompt=str(d/'input/prompt.txt'))
def accept(d,f,token,confirm=None):
 from checkin import check,blocked,rgb
 with lock(d):
  s=read(d/'state.json');integrity(d,s);require(s.get('token')==token,'回执不匹配')
  if s.get('raw'):
   if hashfile(f)==s['raw']:return s
   image(f)
   if rgb(f)==rgb(d/'raw.png'):
    print('像素相同但文件封装不同，沿用首次原片，不重复计算',file=sys.stderr)
    return s
   raise ValueError('拒绝替换原片。需纠错请用 correct.py 建立留痕副本')
  require(s['phase']=='issued','尚未交接')
  a=check(d,s,f);digest=a['file']
  require(not blocked(s,a),'构图结构不符，疑似错图，仍待回收')
  if s['kind']=='production' or (a['similarity'] is not None and a['similarity']<.45) or confirm:
   require(confirm==a['code'],'请先用 preview 并排核对，再用该图的确认码回收')
  a.pop('code');a.update(confirmed=bool(confirm),at=stamp())
  out=d/'raw.png'
  if not out.exists():
   tmp=d/'.raw.tmp';shutil.copyfile(f,tmp);tmp.replace(out)
  require(hashfile(out)==digest,'存在未核实的原片');commit(d,s,'received',raw=digest,receipt=a);return s
def finish(d):
 with lock(d):
  s=read(d/'state.json');integrity(d,s)
  if s.get('outputs'):return s
  require(s['phase']in ['received','processing'],'请先找回已交接的原片，禁止重复生图')
  commit(d,s,'processing')
  out=d/'result'
  if not out.exists():
   work=d/('local-'+uuid.uuid4().hex)
   work.mkdir();atomic(work/'.avlab-local',s['request']);shutil.copytree(d/'input',work,dirs_exist_ok=True)
   with (work/'run.log').open('w') as log:proc=subprocess.run([sys.executable,ENGINE,'run',work,d/'raw.png'],stdout=log,stderr=subprocess.STDOUT)
   require(proc.returncode==0,(work/'run.log').read_text()[-800:])
   page=work/'result/review.html'
   if page.exists():atomic(page,page.read_text().replace('../on.png','../input/on.png').replace('../guide.png','../input/guide.png'))
   from inspect_job import inspect
   inspect(work,{**s,'raw':s['raw']},DIM)
   (work/'result').rename(out);shutil.copyfile(work/'run.log',d/'run.log');shutil.rmtree(work)
  met=read(out/'metrics.json')
  require(met['input']==s['raw'] and hashfile(out/'L3.png')==s['raw'],'原片不匹配')
  for name in read(d/'input/project.json')['methods']: image(out/(name+'.png'))
  # Only remove recognized interrupted copies after the validated result exists.
  for folder in d.glob('local-*'):
   if folder.is_symlink() or not folder.is_dir() or not re.fullmatch('local-[0-9a-f]{32}',folder.name):continue
   flag=folder/'.avlab-local'
   if flag.is_file() and flag.read_text()==s['request']:
    s.setdefault('reclaimed',[]).append([folder.name,sum(f.stat().st_size for f in folder.rglob('*') if f.is_file())])
    shutil.rmtree(folder)
  commit(d,s,'review',outputs={i.name:hashfile(i) for i in out.iterdir() if i.is_file()});return s
DIM=['几何与遮挡','材质','标识','发光面','受光面','反射高光','非目标区稳定性','摄影感']
def review(d,form):
 with lock(d):
  s=read(d/'state.json');integrity(d,s)
  require(s['phase'] in ['review','hold'],'此状态无法复核')
  if (d/'result/inspect.html').exists():
   require(all(form.get(k)==s[k] for k in ['id','raw','request']),'复核单不属于本任务')
   require(form.get('location','').strip(),'请写明位置')
  require(set(form.get('checks',{}))==set(DIM) and all(v in ['通过','存疑','失败','不适用'] for v in form['checks'].values()),'请按模板填完全部维度')
  require(form.get('reviewer','').strip() and form.get('evidence','').strip(),'需要复核人及依据')
  result='approved' if set(form['checks'].values())<= {'通过','不适用'} and form['checks'][DIM[0]]=='通过' else 'hold'
  from local_review import regions,verdict
  if not verdict(regions(read(d/'input/project.json')),form):result='hold'
  s.setdefault('reviews',[]).append(dict(form=form,at=stamp()))
  commit(d,s,result);return s
def status(root):
 data=[];errors=[]
 for f in sorted(root.glob('*/state.json')):
  try:
   with lock(f.parent):
    s=read(f);integrity(f.parent,s)
    require(ident(f.parent.name)==s['id'],'目录不匹配')
    data.append(s)
  except Exception as e:errors.append([f.parent.name,str(e)])
 return data,errors
def dashboard(root):
 data,errors=status(root)
 esc=html.escape
 rows=[]
 phases=dict(ready='待交接',issued='待回收',received='待处理',processing='可续算',review='待复核',hold='暂缓',approved='已通过')
 for s in data:
  k=s['id'];links=[]
  for title,n in [('底图','input/on.png'),('光照','input/guide.png'),('原片','raw.png'),('校正','result/L5-A.png'),('局部复核','result/inspect.html'),('记录','state.json')]:
   if (root/k/n).exists():links.append(f'<a href="{k}/{n}">{title}</a>')
  hints=''
  if 'regions.json' in s.get('outputs',{}):
   hits=read(root/k/'result/regions.json')['flags']
   hints=' · '.join(dict.fromkeys(h['region'] for h in hits)) or '未触发'
  rows.append('<tr>'+''.join('<td>'+esc(str(v))+'</td>' for v in [k,s['kind'],s['camera'],s['condition'],phases[s['phase']],hints])+'<td>'+'　'.join(links)+'</td></tr>')
 doc="""<!doctype html><html lang="zh"><meta charset="utf-8"><title>AVLab · 任务总览</title>
 <style>body{margin:4%;font:16px/1.6 system-ui;color:#152e40}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #ccd9db}th{background:#174356;color:white}a{color:#007870}pre{color:#aa3429}</style>
 <h1>AVLab　/　任务总览</h1>"""
 doc+=f'<p>校验正常 {len(data)}　异常 {len(errors)}　已通过 {sum(s["phase"]=="approved" for s in data)}　·　{stamp()}</p>'
 if errors:doc+='<pre>'+esc(str(errors))+'</pre>'
 doc+='<table><tr>'+''.join('<th>'+a+'</th>'for a in ['编号','用途','相机','工况','状态','复核位置','查看文件'])+'</tr>'+''.join(rows)+'</table></html>'
 atomic(root/'index.html',doc);return dict(count=len(data),errors=errors)
def main():
 p=argparse.ArgumentParser(description='AVLab V0.2 dev3');p.add_argument('root',type=Path)
 sub=p.add_subparsers(dest='action',required=True)
 sub.add_parser('init').add_argument('manifest',type=Path)
 pv=sub.add_parser('preview');pv.add_argument('id');pv.add_argument('file',type=Path);pv.add_argument('output',type=Path)
 for key in ['reserve','accept','finish','review']:
  h=sub.add_parser(key);h.add_argument('id')
  if key=='accept':h.add_argument('token');h.add_argument('--confirm')
  if key in ('accept','review'):h.add_argument('file',type=Path)
 for key in ['resume','status','template']:sub.add_parser(key)
 a=p.parse_args();root=a.root.resolve();root.mkdir(parents=True,exist_ok=True)
 def show(x):print(json.dumps(x,ensure_ascii=False))
 if a.action=='init':
  jobs=read(a.manifest)['jobs'];require(len(jobs)>0 and len(set(ident(j['id'])for j in jobs))==len(jobs),'编号重复或清单空')
  for j in jobs:
   kind=j.get('kind','production');require(kind in ['production','research'],'用途无效')
   freeze(root/j['id'],(a.manifest.parent/j['source']).resolve(),j['id'],kind)
 elif a.action=='template':
  f=root/'review-template.json';require(not f.exists(),'模板已存在');save(f,dict(reviewer='',evidence='',checks={k:'' for k in DIM}))
 elif a.action=='resume':
  data,errors=status(root)
  for s in data:
   if s['phase'] in ('received','processing'):
    try:finish(root/s['id'])
    except Exception as e:errors.append([s['id'],str(e)])
  if errors:dashboard(root);show(errors);return 1
 elif a.action!='status':
  d=root/ident(a.id)
  if a.action=='reserve':show(reserve(d))
  elif a.action=='preview':
   from checkin import preview
   show(preview(d,a.file,a.output))
  elif a.action=='accept':accept(d,a.file,a.token,a.confirm)
  elif a.action=='finish':finish(d)
  elif a.action=='review':review(d,read(a.file))
 result=dashboard(root)
 if a.action!='reserve':show(result)
 return int(bool(result['errors']))
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as e:print('停止 ·',e,file=sys.stderr);sys.exit(1)

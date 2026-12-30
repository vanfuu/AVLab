"""V0.1. Local, file-based handoff. No network calls or package installation."""
from pathlib import Path
from PIL import Image
import os,json,hashlib,tempfile,shutil,sys,time,subprocess as sp,csv,argparse
import numpy as np
HERE=Path(__file__).resolve().parent
os.environ['MAGICK_THREAD_LIMIT']='1'
def check(test,why):
 if not test:raise ValueError(why)
def load(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def dump(f,x):Path(f).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def img(f):
 with Image.open(f)as i:
  check(i.format=='PNG' and i.mode in ('RGB','RGBA','L') and getattr(i,'n_frames',1)==1,'需单帧 PNG '+str(f))
  check(min(i.size)>=128 and max(i.size)<=8192 and i.width*i.height<=16000000,'图像尺寸超范围')
  if i.mode=='RGBA':check(i.getchannel('A').getextrema()==(255,255),'图片不得含透明像素')
  return np.asarray(i.convert('RGB'))
def signature(f):return hashlib.sha256(img(f).tobytes()).hexdigest()
def calc(a):return a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
def small(f):return calc(np.asarray(Image.open(f).convert('RGB').resize((96,54),Image.Resampling.BOX)))
def cpu_target():
 # Explicit target avoids per-host instruction selection and native tuning.
 # The baseline probe itself is compiled without any target-specific flags.
 import platform
 if platform.machine().lower() in ('amd64','x86_64'):
  with tempfile.TemporaryDirectory() as tmp:
   probe=Path(tmp)/'probe'
   src='int main(){return __builtin_cpu_supports("x86-64-v3")?0:1;}'
   res=sp.run(['g++','-x','c++','-','-o',str(probe)],input=src,text=True,capture_output=True)
   if res.returncode==0 and sp.run([str(probe)]).returncode==0:
    return ['-march=x86-64-v3','-mtune=generic']
 print('本机不支持参考编译配置，使用通用目标。请严格核对双案指纹，禁止把差异视作通过。',file=sys.stderr)
 return []
def build():
 cpu=cpu_target()
 print('dev3-r1',cpu or 'compiler default')
 target=HERE/'build';target.mkdir(exist_ok=True)
 for name,flags in [('adaptive',['-Ofast']),('local',['-O3'])]:
  sp.run(['g++','-std=c++17',*cpu,*flags,HERE/'core'/(name+'.cpp'),'-o',target/name],check=True)
 dump(target/'versions.json',{'release':'dev3-r1','cpu_flags':cpu,'optimization':{'adaptive':'-Ofast','local':'-O3'},'binaries':{k:sha(target/k) for k in ['adaptive','local']},'compiler':sp.check_output(['g++','--version'],text=True).splitlines()[0],'converter':sp.check_output(['convert','-version'],text=True).splitlines()[0],'python':sys.version,'numpy':np.__version__,'core':{i.name:sha(i) for i in (HERE/'core').glob('*') if i.is_file()}})
def create(path):
 path.mkdir(parents=True,exist_ok=False);return path
def native(model,cfg,out,inspect=False):
 check(model.is_file(),'未找到模型')
 with (out/'render.log').open('w')as fp:
  sp.run(['blender','--background','--disable-autoexec',model.resolve(),'--python-exit-code','1','-P',HERE/'blender/export.py','--',cfg.resolve(),out.resolve()]+(['inspect']if inspect else []),stdout=fp,stderr=sp.STDOUT,check=True)
def preflight(c,src):
 o=c.get('occlusion',{'action':'verify'})
 check(isinstance(o,dict) and o.get('action') in ('verify','rebuild','opaque_proxy'),'遮挡节点 action 无效')
 act=o['action']
 if act!='opaque_proxy':
  check(set(o)=={'action'},'未启用代理，不应提供代理对象或旧遮挡配置')
  if act=='rebuild':check('assets' not in c and c['route']in ('B','T4'),'模型改动后须从更新模型重渲染双图，不得沿用旧缓存')
  return act
 check(set(o)<=set(['action','targets','transparent_materials','registration']),'未知遮挡参数')
 check(c['mode']in ['创意探索','局部推敲'] and c['methods']==['L3'],'临时实面仅用于探索或局部推敲的 L3，定稿请用更新模型重导')
 check(all(c.get(k) for k in ['blend','camera','width','height']) and isinstance(c.get('frame'),int),'前置投影需要 blend、camera、frame、width、height')
 target=o.get('targets');clear=o.get('transparent_materials')
 check(isinstance(target,dict) and target and set(target)<=set(c['editable']),'代理对象不在可修改清单或未指定')
 def strings(items):return isinstance(items,list) and all(isinstance(a,str)and a.strip()for a in items) and len(set(items))==len(items)
 check(strings(clear) and all(strings(v)and v for v in target.values()),'按对象提供完整材质名，另列透明穿透材质列表')
 check(set(clear).isdisjoint(set().union(*target.values())),'目标与穿透材质不能相同')
 model=src/c['blend'];check(model.is_file(),'遮挡更新缺少源模型')
 if 'assets' in c:
  reg=o.get('registration',{})
  check(reg.get('model_sha256')==sha(model),'缓存绑定的模型不一致')
  for key in ('on','guide'):
   check(reg.get('images',{}).get(key)==sha(src/c['assets'][key]),'缓存登记不匹配 '+key)
 return act

def visibility(c,src,d,act):
 rec=dict(action=act,review='核对目标可见范围、透明边界和受保护构件',automatic_geometry_check=False)
 if act=='opaque_proxy':
  model=src/c['blend'];h=sha(model)
  on,guide=[img(d/(k+'.png'))for k in ['on','guide']]
  check(on.shape==guide.shape==(c['height'],c['width'],3),'双图尺寸与登记相机不一致')
  check(guide.std()>1 and not np.array_equal(on,guide),'更新前双图异常')
  t=time.perf_counter()
  with (d/'visibility.log').open('w')as fp:
   p=sp.run(['blender','--background','--disable-autoexec',model.resolve(),'--python-exit-code','1','-P',HERE/'blender/visibility.py','--',(d/'project.json').resolve(),d.resolve()],stdout=fp,stderr=sp.STDOUT)
  check(p.returncode==0,'可见范围计算失败，见 visibility.log')
  check(sha(model)==h,'源模型在投影期间发生变化')
  v=img(d/'visibility.png');check(v.shape==on.shape,'投影尺寸不符')
  mask=(v[:,:,2]>240)&(v[:,:,1]<10)&(v[:,:,0]>0)
  n=int(mask.sum())
  check(0<n<mask.size,'目标不可见或占满画面，请核对相机、遮挡和对象')
  Image.fromarray(mask.astype('uint8')*255).save(d/'mask.png')
  counts={}
  for key,base in [('on',on),('guide',guide)]:
   path=d/(key+'.png');path.rename(d/('before_'+key+'.png'))
   updated=base.copy();updated[mask]=v[:,:,0][mask,None]
   Image.fromarray(updated).save(path)
   diff=(img(path)!=base).any(2)
   check(not diff[~mask].any(),'掩膜外发生改动')
   counts[key]=int(diff.sum())
  rec.update(model_sha256=h,visible_pixels=n,changed_pixels=counts,outside_changes=0,seconds=time.perf_counter()-t,inputs_before=['before_on.png','before_guide.png'],mask='mask.png',projection=load(d/'projection.json'),scope='仅原位临时不透明代理，不推断背后几何、微孔透光、反射或阴影')
  (d/'visibility.html').write_text('<!doctype html><meta charset="utf-8"><title>遮挡前置复核</title><style>body{margin:3%;font:16px system-ui;color:#14313c}main{display:grid;grid-template-columns:1fr 1fr;gap:1em}img{width:100%}b{display:block;margin-bottom:6px}</style><h1>遮挡更新 · 同机位复核</h1><p>左列为原始输入，右列为更新结果。仅将更新双图交给 AI。检查目标区、板后轮廓和前景构件。</p><main>'+''.join('<section><b>'+title+'</b><a href="'+k+'.png"><img src="'+k+'.png"></a></section>' for k,title in [('before_on','原彩色图'),('on','更新彩色图'),('before_guide','原光照图'),('guide','更新光照图'),('mask','白色为替换范围')])+'</main>',encoding='utf8')
 elif act=='rebuild':
  rec.update(model_sha256=sha(src/c['blend']),scope='从已修改模型重新导出，待复核')
 else:rec['scope']='沿用现状，请人工确认目标设计和底图一致'
 dump(d/'occlusion.json',rec)
 return rec

def prepare(cfg,work):
 c=load(cfg);src=cfg.resolve().parent
 for key in ['project','view','state','route','brief','methods','editable','mode']:check(key in c,'缺字段 '+key)
 check(c['route'] in ['B','T4','FP'],'路线应为 B、T4、FP')
 check(c['mode'] in ['定稿还原','局部推敲','创意探索'],'设计模式无效')
 check(isinstance(c['editable'],dict) and all(isinstance(i,str) and i.strip()for i in c['editable'].values()),'白名单需列出构件和允许修改的内容')
 check((c['mode']=='定稿还原')==(not c['editable']),'定稿白名单应为空，其他模式需明确可改构件')
 ms=c['methods'];check(isinstance(ms,list)and 'L3'in ms and len(ms)==len(set(ms)) and set(ms)<={'L3','L5-A','Delta2','Delta5'},'方法无效')
 need=bool(set(ms)&{'Delta2','Delta5'})
 if c['mode']!='定稿还原':check(not need and ms==['L3'],'探索或局部设计先生成 L3，更新模型和遮挡后再转入定稿校正')
 action=preflight(c,src)
 d=create(work);dump(d/'project.json',c)
 names=['on','guide']+(['off','material']if need else [])+(['step','groups']if 'Delta5'in ms else [])
 if 'assets'in c:
  for n in names:
   f=src/c['assets'][n];check(f.is_file(),'缺资料 '+n)
   ext='.raw' if n in ['step','groups'] or n=='material' and f.suffix=='.raw' else '.png'
   shutil.copyfile(f,d/(n+ext))
  guide='项目提供的原光照图'
 else:
  check(c['route'] in ['B','T4'],'FP 需要已有底图与缓存')
  check('Delta5'not in ms,'Delta5 需要归档遮挡分组和受光掩膜')
  check(128<=min(c['width'],c['height']) and max(c['width'],c['height'])<=8192 and c['width']*c['height']<=16000000,'模型输出尺寸超范围')
  native(src/c['blend'],d/'project.json',d)
  guide='中性漫反射代理图，保留配置中指定材质。与归档 G 算法不同，需先复核'
 record=visibility(c,src,d,action)
 if action=='opaque_proxy':guide+='。已同步更新目标实面的遮挡，详见 visibility.html'
 on=img(d/'on.png');g=img(d/'guide.png')
 check(on.shape==g.shape and g.std()>1 and not np.array_equal(on,g),'双图尺寸不一致、重复或光照图缺乏变化')
 if need:
  off=img(d/'off.png')
  check(off.shape==on.shape and not np.array_equal(off,on),'关灯图尺寸或开关配置错误')
  if (d/'material.png').exists():
   mm=img(d/'material.png')
   check(mm.shape==on.shape and (mm[:,:,0]==mm[:,:,1]).all() and (mm[:,:,0]==mm[:,:,2]).all() and mm.max()>0,'材质索引图错误')
   if (d/'blender.json').exists():check(int(mm.max())<=len(load(d/'blender.json')['material_map']),'材质 ID 超界')
 locks='锁定全部构件及其形态、位置与材质。'if not c['editable']else '仅允许以下构件及属性变化，其他全部锁定。'+json.dumps(c['editable'],ensure_ascii=False)
 prompt='图一确定机位、尺度、材质和遮挡，图二只给出照明参考。按原画幅输出一张无文字、无边框的建筑摄影效果。保持灯带可见范围，区分金属反光、发光面和受光面。'+locks+'项目要求如下。'+c['brief']
 if action=='opaque_proxy':prompt+=' 以双图中更新后的遮挡边界为准。保留前景和外露部分，不得让板后的物体贯穿实面。'
 (d/'prompt.txt').write_text(prompt,encoding='utf-8')
 files={f.name:sha(f) for f in d.iterdir()if f.suffix in ['.png','.raw','.txt','.json']}
 dump(d/'request.json',dict(version='0.1',project=c['project'],view=c['view'],state=c['state'],images=['on.png','guide.png'],text='prompt.txt',guide=guide,count=1,occlusion=record['action'],files=files,manual_review=['构图与遮挡','光照图是否保留灯具','材质与设计白名单','缺失贴图']))
 print('双图就绪 ·',d)
def run(d,raw):
 request=load(d/'request.json')
 for fn,h0 in request['files'].items():
  check(Path(fn).name==fn and sha(d/fn)==h0,'输入已变化，请用新工作目录重新准备')
 c=load(d/'project.json');methods=c['methods']
 a=img(raw);height,width=a.shape[:2]
 fh,fw=img(d/'on.png').shape[:2]
 check(abs((width/height)/(fw/fh)-1)<.003,'画幅不符，拒绝拉伸')
 out=create(d/'result')
 shutil.copyfile(raw,out/'L3.png')
 with tempfile.TemporaryDirectory()as temp:
  w=Path(temp)
  for f in ['on.png','off.png','material.raw','step.raw','groups.raw']:
   if (d/f).exists():shutil.copyfile(d/f,w/f)
  if (d/'material.png').exists():
   mm=img(d/'material.png')[:,:,0]
   mm[((np.arange(height)+.5)*fh/height).astype(int)[:,None],((np.arange(width)+.5)*fw/width).astype(int)].tofile(w/'material.raw')
  for fn,count in [('material.raw',1),('step.raw',1),('groups.raw',3)]:
   if (w/fn).exists():check((w/fn).stat().st_size==width*height*count,fn+' 与成片尺寸不符')
  if (w/'step.raw').exists():check(np.fromfile(w/'step.raw','u1').max()<=1,'step.raw 必须是 0/1')
  shutil.copyfile(out/'L3.png',w/'raw.png')
  dt={'L3':0};t=time.perf_counter()
  if methods!=['L3']:
   sp.run([HERE/'build/adaptive',str(width),str(height),'raw.png','on.png','current.png','area'],cwd=w,check=True,stdout=sp.DEVNULL)
   da=time.perf_counter()-t
   if 'L5-A' in methods:dt['L5-A']=da;shutil.copyfile(w/'current.png',out/'L5-A.png')
   for name,m in [('Delta2','V'),('Delta5','P')]:
    if name not in methods:continue
    t=time.perf_counter()
    sp.run([HERE/'build/local',m,str(width),str(height)],cwd=w,check=True)
    dt[name]=da+time.perf_counter()-t
    shutil.copyfile(w/'res.png',out/(name+'.png'))
  if 'Delta5'in dt and 'Delta2'in dt:
   core=np.fromfile(w/'step.raw','u1').reshape(height,width)>0
   check(not (img(out/'Delta2.png')[~core]!=img(out/'Delta5.png')[~core]).any(),'局部越界')
 rows=[];g=small(d/'on.png');ga=calc(a);gx=np.diff(ga,axis=1)
 for name,sec in dt.items():
  f=out/(name+'.png');im=img(f);v=calc(im);den=np.abs(gx).mean()
  rows.append(dict(method=name,sec_including_A=sec,rgb_sha256=signature(f),base_mae=float(abs(small(f)-g).mean()),nearwhite_pct=float((v>=245).mean()*100),purewhite_px=int((im.min(2)==255).sum()),horizontal_gradient_ratio=float(abs(np.diff(v,axis=1)).mean()/den)if den else None))
 dump(out/'metrics.json',dict(version='0.1',request_sha=sha(d/'request.json'),input=sha(raw),shape=[width,height],results=rows,switch_response=None,review={'构件与遮挡':'待人工复核','材质与反射':'待人工复核','受光和高光':'见明暗指标，需看灯具反差','主观表现':'待盲评'},caution='相对自身底图，不代表真实照度。全图近白未排除灯具。'))
 (out/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>AV Lab · 0.1</title><style>body{background:#15262c;color:white;font:17px system-ui;margin:3%}img{width:100%}a{color:#68d7be}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:14px}</style><h1>单片复核 · V0.1</h1><p>点击图片查看原尺寸。全图近白包含灯具，偏差相对本机位底图。</p><main>'+''.join('<section><b>%s　底图差 %.2f　近白 %.3f%%</b><p><a href="%s.png"><img src="%s.png"></a></p></section>'%(i['method'],i['base_mae'],i['nearwhite_pct'],i['method'],i['method'])for i in rows)+'</main><a href="../on.png">彩色底图</a>　<a href="../guide.png">光照参考</a>',encoding='utf-8')
 print('输出 ·',out)
def main():
 a=argparse.ArgumentParser();a.add_argument('op',choices=['build','inspect','prepare','run','demo']);a.add_argument('first',type=Path,nargs='?');a.add_argument('second',type=Path,nargs='?')
 a.add_argument('--frame',type=int,help='inspect 时指定盘点帧')
 p=a.parse_args()
 if p.op=='build':return build()
 check(p.first is not None,'缺少目录或输入文件')
 if p.op=='demo':
  c=HERE/'examples/preview/project.json';prepare(c,p.first);return run(p.first,c.parent/load(c)['raw'])
 check(p.second is not None,'需两个路径')
 if p.op=='inspect':
  d=create(p.second);dump(d/'inspect.json',{} if p.frame is None else {'frame':p.frame});native(p.first,d/'inspect.json',d,True)
  dump(d/'model.json',{'model_sha256':sha(p.first)});return
 if p.op=='prepare':return prepare(p.first,p.second)
 run(p.first,p.second)
if __name__=='__main__':
 try:main()
 except Exception as e:print('操作未完成 ·',e,file=sys.stderr);sys.exit(1)

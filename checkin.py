"""Offline receipt validation. Contract is single operator on trusted disk."""
from pathlib import Path
import hashlib, json, html, base64
from PIL import Image
import numpy as np

def rgb(f):
 with Image.open(f) as im:
  return [im.width,im.height,hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()]

def check(d,s,f):
 from av02 import require,read,hashfile,image
 a,b=image(f);w,h=image(d/'input/on.png')
 require(abs(a*h/(b*w)-1)<.003,'构图比例不符')
 sha=hashfile(f)
 require(sha not in read(d/'input/request.json')['files'].values(),'禁止将输入当作原片')
 px=rgb(f)
 refs=[d/'input'/n for n in read(d/'input/request.json')['files'] if n.lower().endswith('.png')]
 for p in refs:
  require(px!=rgb(p),'与输入 '+p.name+' 解码像素相同，仍待回收')
 z=pattern(f)
 scores=[score(pattern(d/'input'/n),z) for n in ('on.png','guide.png')]
 valid=[v for v in scores if v is not None]
 similarity=round(max(valid),4) if valid else None
 payload=json.dumps([s['id'],s['request'],s['token'],sha],ensure_ascii=True)
 code=hashlib.sha256(payload.encode()).hexdigest()[:16]
 return dict(file=sha,rgb=px[2],size=px[:2],similarity=similarity,code=code)
def preview(d,f,output):
 from av02 import lock,read,integrity,require,atomic,hashfile
 with lock(d):
  s=read(d/'state.json');integrity(d,s)
  require(s['phase']=='issued','仅待回收任务可预览')
  require(not output.exists() and output.suffix.lower()=='.html' and d.resolve() not in output.resolve().parents,'预览须在任务目录外另存为新 HTML')
  a=check(d,s,f)
  fields='  /  '.join(html.escape(str(s[k])) for k in ('id','project','view','camera','condition','kind'))
  def card(n,p):
   return '<div><h3>'+n+'</h3><img style="width:100%" src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"></div>'
  body='<meta charset="utf-8"><style>body{font:18px/1.6 sans-serif;margin:3%;color:#143549}section{display:grid;grid-template-columns:1fr 1fr;gap:1rem}b{color:#a34118}</style><h2>'+fields+'</h2><section>'+card('冻结彩底',d/'input/on.png')+card('拟回收原片',f)+'</section>'
  body+='<p>请核对项目、机位、视角、开关灯和画面归属。相似分只筛查明显错图。确认不会自动通过图像复核。</p>'
  body+='<p>结构相似分 '+str(a['similarity'])+'　文件 SHA-256　'+a['file']+'</p>'
  body+=('<b>结构差异过大，定稿还原拒收。请找回正确原片。</b>' if blocked(s,a) else '<b>人工核对一致后使用本次确认码　'+a['code']+'</b>')
  require(hashfile(f)==a['file'],'预览期间原片发生变化')
  atomic(output,'<!doctype html>'+body)
 return str(output)
def blocked(s,a):
 return s['mode']=='定稿还原' and a['similarity'] is not None and a['similarity']<FLOOR

FLOOR=0.18
def pattern(f):
 # Normalize a local edge signature, tolerate different exposures
 with Image.open(f)as im:
  x=np.asarray(im.convert('L').resize((192,108),Image.Resampling.BOX),float)
 v,h=np.gradient(x)
 a=[]
 for z in (abs(h),abs(v)):
  b=z.reshape(18,6,32,6).mean((1,3))
  a.append(np.sqrt(b).ravel())
 t=np.concatenate(a)
 return t-t.mean()
def score(a,b):
 d=np.linalg.norm(a)*np.linalg.norm(b)
 return float(a@b/d) if d>1e-5 else None

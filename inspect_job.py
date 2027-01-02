"""Local visual checks. No automatic geometry verdicts."""
from pathlib import Path
from PIL import Image
import json, html
import numpy as np
def gray(p):
 with Image.open(p)as im:
  rgb=np.asarray(im.convert('RGB').resize((960,540),Image.Resampling.BOX),np.float32)
 return rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722
def inspect(work,st,dim):
 out=work/'result';stage='L5-A' if (out/'L5-A.png').exists()else 'L3'
 a=gray(work/'on.png');g=gray(work/'guide.png');b=gray(out/(stage+'.png'));c=gray(out/'L3.png')
 cells=[]
 for i in range(6):
  for j in range(8):
   sl=np.s_[90*i:90*i+90,120*j:120*j+120]
   avg=lambda v:round(float(v[sl].mean()),3)
   cells.append(dict(id='ABCDEF'[i]+str(j+1),box=[j/8,i/6,(j+1)/8,(i+1)/6],mae=avg(abs(b-a)),bias=avg(b-a),raw=avg(abs(c-a)),gain=avg(100.*((b>=245)&(a<225))),guide_missing=avg(100.*((a>=180)&(g<90)))))
 # Separate source-visibility clues, highlight gains and average drift.
 hits=[];allhits=[]
 for key,name,lim in [('guide_missing','图二缺少彩底亮点',0.5),('gain','成片新增近白',0.5),('mae','局部明暗差',18)]:
  allhits.extend((name,v['id'])for v in cells if v[key]>=lim)
  for v in sorted(cells,key=lambda v:-v[key])[:2]:
   if v[key]>=lim:hits.append(dict(region=v['id'],label=name,value=v[key],unit='灰阶' if key=='mae' else '%'))
 from local_review import regions,locate,render
 local=locate(regions(json.loads((work/'project.json').read_text(encoding='utf-8-sig'))),work/'on.png',out/'L3.png')
 data=dict(local=local,all_hits=allhits,stage=stage,cells=cells,flags=hits,thresholds=dict(guide_missing=0.5,gain=0.5,mae=18))
 (out/'regions.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 esc=lambda t:html.escape(str(t))
 opts=[('彩底','../input/on.png'),('光照','../input/guide.png'),('原片','L3.png')]+[(k,k+'.png')for k in ['L5-A','Delta2','Delta5'] if (out/(k+'.png')).is_file()]
 links=''.join(f'<button onclick="choose(this)" data-src="{p}">{t}</button>'for t,p in opts)
 cards=''.join(f"""<button onclick="mark('{v["region"]}')">{v["region"]}　{v["label"]}　{v["value"]:.2f} {v["unit"]}</button>"""for v in hits)
 buttons=''.join(f"""<button title="亮度绝对差 {v['mae']}" data-id="{v['id']}" onclick="mark(this.dataset.id)">{v["id"]}</button>"""for v in cells)
 fields=''.join('<label>'+esc(s)+' <select required data-field="'+esc(s)+'"><option value="">待填</option><option>通过</option><option>存疑</option><option>失败</option><option>不适用</option></select></label>'for s in dim)
 template=(Path(__file__).parent/'review.html').read_text()
 for k,v in dict(ALL=''.join(f"""<button onclick="mark('{r}')">{r} · {t}</button>""" for t,r in allhits) or '未触发',FIELDS=fields,CARDS=cards or '未触发阈值，仍需逐项核对。',BUTTONS=buttons,LINKS=links,STAGE=stage,ID=esc(st['id']),REQ=esc(st['request']),RAW=esc(st['raw'])).items():template=template.replace('@'+k+'@',v)
 with Image.open(work/'on.png') as im:
  template=template.replace('@LOCAL@',render(local,im.width/im.height))
 (out/'inspect.html').write_text(template)

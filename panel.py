from html import escape
from collections import Counter
def render(h,rows,steps):
 e=lambda s:escape(str(s));prod=[r for r in rows if r['kind']=='production']
 passed=sum(s['phase']=='approved' for s in prod)
 msg=('仅研究，不生成交付包' if not prod else '未登记工程包，交付锁定' if not h.get('bundle') else '可以打包，请先核对成片' if passed==len(prod) else f'仍有 {len(prod)-passed} 项生产任务待完成')
 cards=[]
 for s in sorted(rows,key=lambda s:(s['phase']=='approved',s['id'])):
  k=s['id'];path='work/'+k+'/';phase=s['phase'];stage,action=steps[phase];label='生产' if s['kind']=='production' else '研究'
  targets=[('底图','input/on.png'),('光照','input/guide.png')]
  if s.get('raw'):targets.append(('原片','raw.png'))
  if s.get('outputs'):targets.extend([('指定版本','result/'+s['method']+'.png'),('局部复核','result/inspect.html')])
  links=''.join(f'<a href="{path+file}">{title}</a>' for title,file in targets)
  note=''
  if s.get('reviews'):
   form=s['reviews'][-1]['form'];note='<p>'+e(form['location'])+' · '+e(form['evidence'])+'</p>'
  src=targets[-2][1] if s.get('outputs') else 'input/on.png'
  cards.append(f"""<article data-phase="{phase}" data-kind="{s['kind']}"><img loading="lazy" alt="{k}" src="{path+src}"><section><small>{label}　{e(k)}　/　{e(s['method'])}</small><b>{stage}</b><h2>{e(s['view'])}　{e(s['condition'])}</h2><div>{e(s['camera'])} · {e(s['mode'])} · {e(s['route'])}</div><p>{action}</p>{note}<nav>{links}</nav></section></article>""")
 counts=Counter(s['phase'] for s in rows)
 options=''.join(f'<option value="{v}">{steps[v][0]} ({counts[v]})</option>'for v in steps if counts[v])
 return f"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(h['project'])} · 项目进度</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f5;color:#183746;font:16px/1.5 system-ui}}main,header>div{{width:min(94%,1140px);margin:auto}}header{{background:#123947;color:white;padding:28px 0}}header small{{color:#8cdac6}}small{{font-size:14px;letter-spacing:1px;color:#087367}}h1,h2,p{{margin:8px 0}}aside{{padding:15px;background:#ddede9;margin:22px 0}}article{{background:white;margin:16px 0;display:grid;grid-template-columns:30% 1fr;align-items:center;border-bottom:2px solid #d6e0df}}img{{width:100%}}section{{padding:19px;overflow-wrap:anywhere}}section div,footer{{color:#586f79}}a{{color:#00736a;margin-right:18px;text-underline-offset:4px}}b{{float:right;color:#096f65}}[data-phase=hold] b{{color:#ab4119}}article[hidden]{{display:none}}select,input{{padding:9px;border:1px solid #bacbcd;border-radius:5px;font:inherit;max-width:100%;margin:4px 8px 4px 0}}footer{{margin:20px 0 40px}}@media(max-width:660px){{article{{display:block}}h1{{font-size:24px}}h2{{font-size:20px}}}}</style>
<header><div><small>AVLAB　/　{e(h['code'])}　·　{e(h['revision'])}</small><h1>{e(h['project'])}</h1>负责人　{e(h['owner'])}　　　生产通过　{passed} / {len(prod)}　　　研究　{len(rows)-len(prod)} 项</div></header>
<main><aside><strong>{msg}</strong>　·　{'已存源包 '+h['bundle'][:12] if 'bundle' in h else '仅任务备份'}　·　归档前请刷新项目状态</aside>
<select id="kind" aria-label="用途"><option value="">全部用途</option><option value="production">生产</option><option value="research">研究</option></select>
<select id="phase" aria-label="状态"><option value="">全部状态</option>{options}</select><input type="search" id="query" aria-label="查找" placeholder="搜索机位、任务或工况"><span id="total">共 {len(rows)} 项</span>
{''.join(cards)}<footer>缩略图在处理前显示底图，处理后显示指定版本。状态是生成页面时的快照。提交复核单后请执行项目 status 并重新打开。<br>研究任务只纳入内部备份。交付包由执行方另行导出，不会自动发送。</footer></main>
<script>
const get=id=>document.getElementById(id);
function update(){{let n=0;for(let a of document.querySelectorAll('article')){{a.hidden=['kind','phase'].some(k=>get(k).value && get(k).value!==a.dataset[k])||!a.textContent.toLowerCase().includes(get('query').value.trim().toLowerCase());if(!a.hidden)n++}}get('total').textContent='共 '+n+' 项'}}
for(let k of ['kind','phase','query'])get(k).addEventListener('input',update)
</script></html>"""

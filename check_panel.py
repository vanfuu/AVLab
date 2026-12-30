"""Exercise filters in Node with a minimal DOM and verify each local link."""
import json,sys,re,subprocess
from pathlib import Path
from html.parser import HTMLParser
class Page(HTMLParser):
 def __init__(self):
  super().__init__();self.cards=[];self.links=[];self.card=None
 def handle_starttag(self,t,a):
  a=dict(a)
  if t=='article':
   self.card=dict(dataset=dict(phase=a['data-phase'],kind=a['data-kind']),textContent='')
   self.cards.append(self.card)
  if t in ['a','img']:self.links.append(a.get('href',a.get('src')))
 def handle_data(self,d):
  if self.card:self.card['textContent']+=d
 def handle_endtag(self,t):
  if t=='article':self.card=None
p=Path(sys.argv[1]);s=p.read_text();a=Page();a.feed(s)
assert a.cards and all((p.parent/n).is_file()for n in a.links)
print('links OK',len(a.links),'tasks',len(a.cards),flush=True)
body=re.search(r'<script>(.*?)</script>',s,re.S)[1]
script="""const ui={},cards="""+json.dumps(a.cards)+""";
for(const k of ['query','kind','phase','total'])ui[k]={value:'',addEventListener(t,f){this.f=f}}
const document={getElementById:k=>ui[k],querySelectorAll:()=>cards};
"""+body+"""
let count=0;
for(const k of ['', 'production','research'])for(const s of ['', 'review','issued','hold','approved'])for(const q of ['', 'v53','___missing___']){
ui.kind.value=k;ui.phase.value=s;ui.query.value=q;ui.query.f();
const expected=cards.filter(c=>(!k||c.dataset.kind==k)&&(!s||s==c.dataset.phase)&&c.textContent.toLowerCase().includes(q));
if(cards.filter(c=>!c.hidden).length!=expected.length||ui.total.textContent!='共 '+expected.length+' 项')throw Error('filter');count++}
console.log('filter combinations OK',count)
"""
subprocess.run(['node','-'],input=script,text=True,check=True)

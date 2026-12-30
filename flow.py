"""Single-operator batch. The last attempt is independent of project completeness."""
from av02 import *
from archive import archive
def handback(root,items,base):
 rows=[]
 for item in items:
  key=item.get('id','')
  try:
   d=root/ident(key)
   require((d/'state.json').is_file(),'任务不存在')
   accept(d,base/item['file'],item['token'],item.get('confirm'))
   rows.append([key,finish(d)['phase']])
  except Exception as e:rows.append([key,'异常',str(e)])
 return rows
def run(root,returned,dest):
 require(root.is_dir(),'任务目录不存在')
 doc=dict(attempt=uuid.uuid4().hex,started=stamp(),ok=False,stage='preflight',results=[],errors=[],archive=None)
 latest=root/'last-batch.json'
 save(latest,doc)
 try:
  doc['input_sha256']=hashfile(returned)
  items=read(returned)['returns']
  require(items and len(items)==len(set(ident(x['id']).casefold() for x in items)),'回收单为空或任务重复')
  require(not dest.exists() and root not in dest.resolve().parents,'归档放在任务目录外，使用新文件名')
  doc['stage']='receive';save(latest,doc)
  rows=handback(root,items,returned.resolve().parent);doc['results']=rows
  doc['errors']=[r for r in rows if len(r)>2]
  doc['errors'].extend(dashboard(root)['errors'])
  if not doc['errors']:
   doc['stage']='archive'
   doc['archive']=archive(root,dest)
   doc.update(ok=True,stage='checkpoint')
 except Exception as e:doc['errors'].append([doc['stage'],str(e)])
 finally:
  states,errors=status(root)
  doc['pending']=[s['id'] for s in states if s['phase'] in ('ready','issued')]
  doc['all_received']=bool(states) and not doc['pending'] and not errors
  doc['integrity_errors']=errors;doc['ended']=stamp();doc['scope']='仅内部快照，不代表交付通过'
  if errors:doc['ok']=False
  save(latest,doc)
  history=root/'.batch-history';history.mkdir(exist_ok=True);save(history/(doc['attempt']+'.json'),doc)
 return doc
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for key in ('root','returned','output'):p.add_argument(key,type=Path)
 a=p.parse_args()
 doc=run(a.root.resolve(),a.returned,a.output)
 print(json.dumps(doc,ensure_ascii=False));sys.exit(0 if doc['ok'] else 1)

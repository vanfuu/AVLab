"""Fork an internal checkpoint. Never overwrite an original task or issue a second receipt."""
from project import *
def correct(root,dest,key,reason):
 key=ident(key);require(reason.strip() and not dest.exists() and root.resolve() not in dest.resolve().parents,'需原因和项目外新路径')
 proj=(root/'register.json').is_file()
 require(proj or not (root.parent/'register.json').exists(),'项目纠错请传项目根目录')
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=dest.parent)as tmp:
  tmp=Path(tmp);q=tmp/'new';z=tmp/'checkpoint.zip'
  if proj:package(root,z);recover(q,z)
  else:archive(root,z);restore(q,z)
  d=(q/'work' if proj else q)/key
  s=read(d/'state.json');integrity(d,s)
  require(s['phase']in ['received','review','hold'],'只能纠正已回收、待复核或暂缓任务。已批准任务须另建修订')
  log=dict(at=stamp(),reason=reason.strip(),old_raw=s['raw'],previous=s['phase'],old_review=s.get('reviews',[]),old_outputs=s.get('outputs',{}))
  s.setdefault('corrections',[]).append(log)
  # Discard only files from the private temporary clone. Source remains untouched.
  for field in ['raw','receipt','reviews','outputs']:s.pop(field,None)
  for n in ['raw.png','run.log','time.json']:(d/n).unlink(missing_ok=True)
  if (d/'result').exists():shutil.rmtree(d/'result')
  commit(d,s,'issued');integrity(d,s)
  if proj:board(q)
  else:dashboard(q)
  q.rename(dest)
 return '纠错副本已建，沿用原回执，原目录只作留存。请预览后接收正确原片。'
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('root',type=Path);p.add_argument('dest',type=Path);p.add_argument('key');p.add_argument('reason')
 print(correct(**vars(p.parse_args())))

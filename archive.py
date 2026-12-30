"""Snapshots of local jobs. Never include executables or untracked files."""
from av02 import *
import zipfile,tempfile,stat
def paths(d,s):
 yield 'state.json'
 yield 'input/request.json'
 for name in read(d/'input/request.json')['files']:yield 'input/'+name
 if s.get('raw'):yield 'raw.png'
 for name in s.get('outputs',{}):yield 'result/'+name
 for name in ['time.json','run.log']:
  if (d/name).is_file():yield name
def archive(root,dest):
 require(not dest.exists(),'归档已存在')
 dest.parent.mkdir(parents=True,exist_ok=True)
 hashes={};ids=[]
 with tempfile.TemporaryDirectory(dir=dest.parent)as temp:
  tmp=Path(temp)/'saved.zip'
  with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2)as z:
   for f in sorted(root.glob('*/state.json')):
    d=f.parent
    with lock(d):
     s=read(f);integrity(d,s);require(ident(s['id'])==d.name,'任务编号不一致');ids.append(s['id'])
     for name in paths(d,s):
      p=d/name;require(p.is_file() and not p.is_symlink()and d.resolve()in p.resolve().parents,'无效路径')
      h=hashfile(p);key=d.name+'/'+name
      z.write(p,key,compress_type=zipfile.ZIP_STORED if p.suffix=='.png' else zipfile.ZIP_DEFLATED)
      require(hashfile(p)==h,'备份期间文件变化');hashes[key]=h
   require(ids,'未发现任务')
   z.writestr('backup.json',json.dumps(dict(version=VERSION,saved=stamp(),ids=ids,hashes=hashes),ensure_ascii=False))
  with zipfile.ZipFile(tmp)as z:require(z.testzip()==None,'压缩校验失败')
  os.link(tmp,dest)
 return dict(jobs=len(ids),files=len(hashes),sha256=hashfile(dest))
def restore(root,src):
 require(not root.exists(),'恢复目标须为新目录')
 root.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(src)as z,tempfile.TemporaryDirectory(dir=root.parent)as tmp:
  names=z.namelist();require(len(names)==len(set(names)) and sum(i.file_size for i in z.infolist())<16*1024**3,'异常压缩清单')
  w=Path(tmp)/'work';w.mkdir();meta=json.loads(z.read('backup.json'))
  require(meta['version']==VERSION and set(names)=={'backup.json',*meta['hashes']},'归档版本或完整性错误')
  for n,h in meta['hashes'].items():
   parts=n.split('/');require(len(parts)in [2,3] and all(t not in ('','.','..') for t in parts) and not any(c in n for c in ('\\',':')),'归档路径错误')
   p=w/n;require(w in p.resolve().parents,'路径越界')
   p.parent.mkdir(exist_ok=True,parents=True)
   with z.open(n) as a,p.open('xb')as b:shutil.copyfileobj(a,b)
   require(hashfile(p)==h,'归档数据变更 '+n)
  data,errors=status(w);require(not errors and [s['id'] for s in data]==meta['ids']and data,'恢复后校验失败')
  require(set(meta['hashes'])=={s['id']+'/'+n for s in data for n in paths(w/s['id'],s)},'未登记的文件')
  dashboard(w);w.rename(root)
 return dict(jobs=len(data),ok=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['archive','restore']);p.add_argument('work',type=Path);p.add_argument('zip',type=Path);a=p.parse_args()
 print((archive if a.action=='archive' else restore)(a.work.resolve(),a.zip.resolve()))

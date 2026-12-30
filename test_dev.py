from av02 import *
import unittest,tempfile
from concurrent.futures import ThreadPoolExecutor
class Pipeline(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.p=Path(self.tmp.name);self.d=self.p/'out/test'
  self.src=self.p/'src';self.src.mkdir()
  for n,t in [('on',90),('guide',74),('new',117)]:
   Image.new('RGB',(320,180),(t,t+3,t+7)).save(self.src/(n+'.png'))
  self.f=self.src/'new.png'
  (self.src/'prompt.txt').write_text('测试')
  save(self.src/'occlusion.json',dict(action='verify'))
  save(self.src/'project.json',dict(project='测试',camera='Cam01',mode='定稿还原',editable={},state='夜',view='v',methods=['L3','L5-A'],route='B',occlusion={'action':'verify'}))
  save(self.src/'request.json',dict(images=['on.png','guide.png'],count=1,text='prompt.txt',occlusion='verify',state='夜',project='测试',view='v',files={f.name:hashfile(f) for f in self.src.iterdir()if f!=self.f}))
  freeze(self.d,self.src,'test')
 def give(self):
  from checkin import check
  tok=reserve(self.d)['token'];accept(self.d,self.f,tok,check(self.d,read(self.d/'state.json'),self.f)['code']);return tok
 def test_simultaneous(self):
  def one(i):
   try:reserve(self.d);return True
   except ValueError:return False
  with ThreadPoolExecutor(3)as pool:self.assertEqual(sum(pool.map(one,range(4))),1)
 def test_frozen(self):
  (self.d/'input/guide.png').write_bytes(b'x')
  self.assertRaises(ValueError,reserve,self.d)
 def test_no_reissue(self):
  reserve(self.d);freeze(self.d,self.src,'test');self.assertRaises(ValueError,reserve,self.d)
  subprocess.run([sys.executable,HOME/'av02.py',self.d.parent,'resume'],check=True)
  self.assertEqual(read(self.d/'state.json')['phase'],'issued')
 def test_input_rejected(self):
  tok=reserve(self.d)['token'];self.assertRaises(ValueError,accept,self.d,self.src/'on.png',tok)
 def test_bad_ratio(self):
  tok=reserve(self.d)['token'];Image.new('RGB',(256,256)).save(self.f);self.assertRaises(ValueError,accept,self.d,self.f,tok)
 def test_wrong_id(self):
  reserve(self.d);self.assertRaises(ValueError,accept,self.d,self.f,'x')
 def test_resume(self):
  tok=self.give();accept(self.d,self.f,tok)
  with lock(self.d):commit(self.d,read(self.d/'state.json'),'processing')
  subprocess.run([sys.executable,HOME/'av02.py',self.d.parent,'resume'],check=True)
  s=finish(self.d);self.assertEqual(s['phase'],'review');self.assertEqual(s,finish(self.d))
  self.assertRaises(ValueError,reserve,self.d)
  form=dict(id=s['id'],raw=s['raw'],request=s['request'],location='A1',checks={k:'通过'for k in DIM},reviewer='模拟',evidence='边界检查')
  form['checks'][DIM[0]]='存疑'
  self.assertEqual(review(self.d,form)['phase'],'hold')
  form['checks'][DIM[0]]='通过'
  self.assertEqual(review(self.d,form)['phase'],'approved')
  (self.d/'result/L5-A.png').write_bytes(b'x')
  self.assertTrue(dashboard(self.d.parent)['errors'])
 def test_received_change(self):
  self.give();(self.d/'raw.png').write_bytes(b'x');self.assertRaises(ValueError,finish,self.d)
if __name__=='__main__':unittest.main(verbosity=2)

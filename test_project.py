from project import *
from checkin import check
import unittest,test_dev
class Project(unittest.TestCase):
 def setUp(self):
  test_dev.Pipeline.setUp(self)
  self.r=self.p/'R';self.z=self.p/'external.zip';self.d=self.r/'work'/'A1'
  f=self.p/'source.zip'
  with zipfile.ZipFile(f,'w')as z:z.writestr('test.blend','placeholder for packaging only')
  self.cfg=dict(owner='测试',project='测试',code='JOB',revision='R1',bundle='source.zip',sha256=hashfile(f),jobs=[dict(id='A1',kind='production',source='src',method='L5-A')])
 def init(self):
  spec=self.p/'spec.json';save(spec,self.cfg);create(self.r,spec)
 def approve(self,fail=False):
  s=read(self.d/'state.json')
  if s['phase']=='ready':
   accept(self.d,self.f,reserve(self.d)['token'],check(self.d,read(self.d/'state.json'),self.f)['code']);s=finish(self.d)
  a=dict(reviewer='模拟',location='A1',checks={k:'通过'for k in DIM},id=s['id'],request=s['request'],raw=s['raw'],evidence='测试夹具')
  if fail:a['checks'][DIM[0]]='存疑'
  return review(self.d,a)
 def test_wrong_project(self):
  self.cfg['project']='另一项目';self.assertRaises(ValueError,self.init);self.assertFalse(self.r.exists())
 def test_duplicates(self):
  self.cfg['jobs']+= [dict(self.cfg['jobs'][0],id='A2')];self.assertRaises(ValueError,self.init)
 def test_unregistered(self):
  self.init();shutil.rmtree(self.d);self.assertRaises(ValueError,board,self.r)
  self.assertIn('暂停交付',(self.r/'index.html').read_text())
 def test_hold_and_release(self):
  self.cfg['jobs'].append(dict(self.cfg['jobs'][0],id='T2',kind='research'))
  self.init();self.assertRaises(ValueError,package,self.r,self.z,True)
  self.approve(True);self.assertRaises(ValueError,package,self.r,self.z,True)
  s=self.approve();package(self.r,self.z,True)
  with zipfile.ZipFile(self.z)as z:
   self.assertEqual(set(z.namelist()),{'JOB_R1_A1.png','manifest.json'})
   self.assertEqual(z.read('JOB_R1_A1.png'),(self.d/'result/L5-A.png').read_bytes())
   self.assertNotIn(s['token'],z.read('manifest.json').decode())
  self.assertEqual(check_delivery(self.z),1);self.assertRaises(ValueError,package,self.r,self.z,True)
 def test_research_alone(self):
  self.cfg['jobs'][0]['kind']='research';self.init();self.approve();self.assertRaises(ValueError,package,self.r,self.z,True)
 def test_restore_issued(self):
  self.init();token=reserve(self.d)['token'];package(self.r,self.z)
  new=self.p/'recovered';recover(new,self.z);d=new/'work/A1'
  self.assertRaises(ValueError,reserve,d);accept(d,self.f,token,check(d,read(d/'state.json'),self.f)['code']);self.assertRaises(ValueError,recover,new,self.z)
  with zipfile.ZipFile(self.z,'a')as z:z.writestr('other.txt','ignored?')
  self.assertRaises(ValueError,recover,self.p/'new',self.z)
 def test_changed(self):
  self.init();self.approve();(self.d/'result/L5-A.png').write_bytes(b'changed');self.assertRaises(ValueError,package,self.r,self.z,True)
 def test_review_record(self):
  self.init();self.approve();s=read(self.d/'state.json');s['reviews'][-1]['form']['raw']='other';save(self.d/'state.json',s)
  self.assertRaises(ValueError,package,self.r,self.z,True)
 def test_bundle(self):
  self.init();(self.r/'source.zip').write_bytes(b'changed');self.assertRaises(ValueError,package,self.r,self.z)
 def test_missing_source(self):
  del self.cfg['bundle'];self.init();self.approve();package(self.r,self.z)
  self.assertRaises(ValueError,package,self.r,self.p/'release.zip',True)
if __name__=='__main__':unittest.main()

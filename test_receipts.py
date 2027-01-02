import tempfile,unittest,shutil
from pathlib import Path
from PIL import Image
from trial import digest,save
from receipts import journal,load

class Journal(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.r=r=Path(d.name)/'working'
        (r/'input').mkdir(parents=True)
        (r/'ai').mkdir()
        self.png=r/'source.png'
        Image.new('RGB',(10,10),'green').save(self.png)
        inp=[]
        for i,k in enumerate(['color','light','material']):
            f=r/'input'/(k+'.png')
            Image.new('RGB',(10,10),(50*i,10,30)).save(f)
            inp.append(dict(role=k,camera='a'*64,file=f.name,sha=digest(f)))
        j=dict(inputs=inp,view='V',group='B',round=1,prompt='p',legend='m',version='1')
        self.data=dict(batch='R1',cameras={'V':'a'*64},jobs=dict(
            A=j,B=dict(j,inputs=inp[:2],reuse=dict(source='old',sha=digest(self.png))),C=j))
        save(self.data,r/'plan.json')
        journal(r,'init')

    def test_resume(self):
        r=self.r
        journal(r,'issue','A','q')
        self.assertRaises(ValueError,journal,r,'issue','A','q')
        journal(r,'issue','C','c')
        journal(r,'fail','C','timeout')
        p=r.parent/'new'
        shutil.copytree(r,p)
        self.assertEqual(journal(p)['states'],dict(A='issue',B='not_started',C='fail'))
        shutil.copy(self.png,p/'ai/A.png')
        self.assertEqual(journal(p)['states']['A'],'quarantine')
        self.assertRaises(ValueError,journal,p,'accept','A','a','wrong')
        journal(p,'accept','A','a',digest(self.png))
        shutil.copy(self.png,p/'ai/B.png')
        self.assertRaises(ValueError,journal,p,'reuse','B','old',digest(self.png))
        self.assertEqual(journal(p)['states']['A'],'accept')
        (p/'ai/A.png').unlink()
        self.assertRaises((ValueError,FileNotFoundError),journal,p)

    def test_reuse(self):
        r=self.r
        shutil.copy(self.png,r/'ai/B.png')
        self.assertRaises(ValueError,journal,r,'reuse','B','wrong',digest(self.png))
        journal(r,'reuse','B','old',digest(self.png))
        shutil.copytree(r,r.parent/'restore')
        self.assertEqual(journal(r.parent/'restore')['states']['B'],'reuse')
        self.assertRaises(FileExistsError,journal,r,'init')

    def test_roles(self):
        self.data['jobs']['A']['inputs'].reverse()
        (self.r/'plan.json').unlink()
        save(self.data,self.r/'plan.json')
        self.assertRaisesRegex(ValueError,'order',journal,self.r)

    def test_camera(self):
        self.data['cameras']['V']='b'*64
        (self.r/'plan.json').unlink()
        save(self.data,self.r/'plan.json')
        self.assertRaisesRegex(ValueError,'camera',journal,self.r)

import unittest
import numpy as np
from local_review import regions, feature, render, verdict
import test_project
from project import save, read, hashfile, package, recover, review, DIM

S = dict(id='W1', name='窗台<1>', kind='sill', box=[.25,.2,.5,.6])
L = dict(id='L1', name='外沿', kind='warm', box=[.2,.4,.8,.8])

class Local(unittest.TestCase):
    def test_invalid(self):
        for item in [dict(S,box=[0,.5,1,.3]),dict(S,kind=''),dict(S,id='w1'),
                     dict(S,box=[0,0,True,1]),dict(S,id='"')]:
            self.assertRaises(ValueError,regions,dict(review_regions=[S,item]))
        self.assertTrue(verdict([],{}))
        self.assertRaises(ValueError,verdict,[S],{'regions':{'W1':'通过'}})

    def test_features(self):
        a=np.full((180,320,3),150,dtype=np.uint8)
        a[36:108,80:160]=30
        self.assertGreater(feature(a,S['box'],'sill'),16)
        a[108:140,80:160]=30
        self.assertLess(feature(a,S['box'],'sill'),16)
        self.assertEqual(feature(a,L['box'],'warm'),0)
        a[np.rint(np.linspace(72,143,192)).astype(int),np.arange(64,256)]=[245,195,125]
        self.assertEqual(feature(a,L['box'],'warm'),1)
        self.assertIsNone(feature(a,[.3,.3,.301,.31],'warm'))

    def test_lifecycle(self):
        p=test_project.Project()
        self.addCleanup(p.doCleanups)
        p.setUp()
        path=p.src/'project.json'
        save(path,dict(read(path),review_regions=[S,L]))
        f=p.src/'request.json'
        q=read(f)
        q['files']['project.json']=hashfile(path)
        save(f,q)
        p.init()
        self.assertRaisesRegex(ValueError,'逐处',p.approve)
        s=read(p.d/'state.json')
        page=(p.d/'result/inspect.html').read_text()
        self.assertIn('窗台&lt;1&gt;',page)
        self.assertEqual(page.count('<svg '),4)
        self.assertNotIn('@LOCAL@',page)
        self.assertEqual(len(read(p.d/'result/regions.json')['local']),2)
        for value,phase in [('存疑','hold'),('异常','hold'),('符合','approved')]:
            a=dict(reviewer='模拟',location='W1',checks={k:'通过' for k in DIM},
                   id=s['id'],request=s['request'],raw=s['raw'],evidence='测试夹具',
                   regions={'W1':value,'L1':'符合'})
            self.assertEqual(review(p.d,a)['phase'],phase)
            if phase=='hold':
                self.assertRaises(ValueError,package,p.r,p.z,True)
        package(p.r,p.z)
        recover(p.p/'copy',p.z)
        package(p.p/'copy',p.p/'final.zip',True)
        s=read(p.d/'state.json')
        s['reviews'][-1]['form']['regions'].pop('W1')
        save(p.d/'state.json',s)
        self.assertRaises(ValueError,package,p.r,p.p/'bad.zip',True)

if __name__=='__main__':
    unittest.main()

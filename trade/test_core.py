import unittest
import numpy as np
from core import ratio,stable,classify,network,decompose,flow,balance,cagr,target,density

class Accounting(unittest.TestCase):
    def fixture(self,r):
        def state(v):
            x=np.array([[False],[True],[False]])
            return dict(b=x,c=np.array([[v>1],[False],[False]]),seen=np.ones(3,bool),
                        eligible=np.ones(3,bool),traded=np.ones(1,bool),d=np.array([[.05],[.35],[.4]]),
                        rx=x.T,rm=np.array([[v,0,0]]))
        s=classify([state(.9),state(1.1),state(r)],np.array([0]),.25)
        # Add a stable remainder for the incoming-weight denominator.
        s['L']=np.vstack([s['L'],np.zeros((102,3),bool)])
        s['known']=np.ones((103,3),bool)
        return s
    def test_need(self):
        f=np.zeros((103,3,3));f[0,1,0]=6;f[0,2,0]=4
        a=self.fixture(.9);b=self.fixture(1.2)
        self.assertFalse(a['need'][0,0]);self.assertTrue(b['L'][0,0])
        self.assertFalse(self.fixture(1.)['L'][0,0])
        u={**a,**network(a,f)};v={**b,**network(b,f)}
        self.assertEqual(v['G'][0]-u['G'][0],1)
        self.assertAlmostEqual(decompose(u,v,0)['role'].sum(),1/103)
        self.assertAlmostEqual(decompose(v,u,0)['delta'].sum(),-1/103)
        f[0,1,0]-=1;f[0,2,0]+=1
        w={**b,**network(b,f)}
        z=decompose(v,w,0)
        np.testing.assert_allclose(z['mix'][:,0],[0,-.1/103,.1/103],atol=1e-12)
        np.testing.assert_array_equal(w['G'],v['G'])
        self.assertAlmostEqual(network(b,f*0)['residual'][0],1/103)
    def test_projection(self):
        rng=np.random.default_rng(903141)
        for n in [4,22]:
            x=rng.uniform(1,3,n)*1e6;m=rng.uniform(1,3,n)*1e6
            a,b=balance(x,m,x**2,m**2)
            self.assertAlmostEqual(a.sum(),b.sum(),places=4)
            for fixed in [None,a.sum()]:
                points={}
                for name in 'BXMJ':
                    target_x=a[0]+(500 if name in 'XJ' else 0)
                    target_m=b[0]+(500 if name in 'MJ' else 0)
                    p,q=balance(a,b,x**2,m**2,(0,target_x,target_m),fixed)
                    self.assertAlmostEqual(p[0],target_x);self.assertAlmostEqual(q[0],target_m)
                    if fixed is not None:self.assertAlmostEqual(p.sum(),fixed,places=4)
                    r=flow(p[None],q[None],np.zeros((1,n,n)))[0]
                    np.testing.assert_allclose(r.sum(0),q,atol=.05,rtol=0)
                    np.testing.assert_allclose(r.sum(1),p,atol=.05,rtol=0)
                    self.assertTrue((r>=0).all() and not np.diag(r).any())
                    points[name]=p[0]-q[0]
                self.assertAlmostEqual(points['B'],points['J'])
                self.assertAlmostEqual(points['J']-points['X']-points['M']+points['B'],0)
            with self.assertRaises(ValueError):balance(x,m,x**2,m**2,(0,x.sum(),m.sum()),x.sum())
    def test_dominant_trader(self):
        x = np.array([100.,5.,5.])
        m = np.array([70.,20.,20.])
        v = np.ones(3)
        cases = [
            (None,None,[80,25,25],[50,40,40]),
            (None,110,[70,20,20],[40,35,35]),
            ((1,5,20),110,[70,5,35],[40,20,50]),
            ((0,100,70),None,[100,35,35],[70,50,50]),
            ((0,90,20),110,[90,10,10],[20,45,45])
        ]
        for pin,fixed,expected_x,expected_m in cases:
            with self.subTest(pin=pin,fixed=fixed):
                a,b = balance(x,m,v,v,pin,fixed)
                np.testing.assert_allclose(a,expected_x,atol=1e-9)
                np.testing.assert_allclose(b,expected_m,atol=1e-9)
                f = flow(a[None],b[None],np.zeros((1,3,3)))[0]
                np.testing.assert_allclose(f.sum(1),a,atol=1e-9)
                np.testing.assert_allclose(f.sum(0),b,atol=1e-9)
                self.assertFalse(np.diag(f).any())
        # Four times the variance on the first export shifts it by four times as much.
        a,b = balance(x,m,np.array([4.,1.,1.]),v)
        np.testing.assert_allclose(a,[60,25,25])
        np.testing.assert_allclose(b,[50,30,30])

    def test_concentrated_sparse_margins(self):
        x = np.zeros(228)
        m = np.zeros(228)
        x[:3] = [8e10,1,9000]
        m[:3] = [4e10,2e9,10]
        vx = np.maximum(x,1)**2
        vm = np.maximum(m,1)**2
        for fixed in (None,6e10):
            a,b = balance(x,m,vx,vm,(2,9000,10),fixed)
            self.assertEqual((a[2],b[2]),(9000,10))
            self.assertAlmostEqual(a.sum(),b.sum(),delta=.003)
            self.assertLessEqual((a+b).max(),a.sum()+.003)
            self.assertTrue(np.minimum(a,b).min()>=0)
            if fixed is not None:self.assertAlmostEqual(a.sum(),fixed,delta=.003)
            f = flow(a[None],b[None],np.zeros((1,228,228)))[0]
            np.testing.assert_allclose(f.sum(1),a,atol=.05,rtol=0)
            np.testing.assert_allclose(f.sum(0),b,atol=.05,rtol=0)

    def test_entry_and_zero(self):
        u=np.array([0.,3.,0.,6.])*1e6;v=np.array([5.,2.,2.,0.])*1e6
        for k in [0,150000]:
            p,q=balance(u,v,np.ones(4),np.ones(4),(0,k,v[0]))
            f=flow(p[None],q[None],np.zeros((1,4,4)))
            self.assertAlmostEqual(f[0,0].sum(),k,delta=.05)
        self.assertTrue(np.isnan(ratio(1.,0.,np.nan)))
        self.assertEqual(cagr(np.array([0,2,3,4,5,7])),0)
        self.assertEqual(target(0,1,0,2,2,0,10),11)
        with self.assertRaises(ValueError):target(0,1,0,2,2,2)
        with self.assertRaises(ValueError):target(100,3,2,1,1,0,-8)
        self.assertFalse(stable([1.,1.,1.1]))
    def test_neighborhood(self):
        a=np.array([[1,1,0],[0,1,1],[0,0,1]],bool)
        all_d=density(a)
        np.testing.assert_allclose(all_d[:,[0,2]],density(a,[0,2]))
        self.assertEqual(all_d[0,0],1)
if __name__=='__main__':unittest.main()

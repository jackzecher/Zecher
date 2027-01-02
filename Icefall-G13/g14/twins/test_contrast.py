import unittest
import numpy as np
from contrast import measure,bands


class Contrast(unittest.TestCase):
    def test_five_classes_and_threshold(self):
        a=np.array([[3.,0,1,4,4],[5.,3,1,5,5]])
        b=np.array([[4.,2,3,2,7],[4.,4,-3,0,10]])
        np.testing.assert_array_equal(bands(a,b,1),[0,1,2,3,4])
        np.testing.assert_array_equal(bands(a[::-1],b[::-1],1),[0,1,2,3,4])
        np.testing.assert_array_equal(bands(b,a,1),[0,1,2,4,3])

    def test_weights(self):
        a=np.array([[0.,1,2],[0.,1,2]])
        b=np.array([[0.,2,2],[0.,2,2]])
        w=np.array([2.,5.,11.])
        (all_cells,emerged),m=measure(a,b,1,w,.99)
        np.testing.assert_array_equal(m,[5,4,0])
        self.assertEqual(all_cells[-1],5/18)
        self.assertEqual(emerged[-1],5/16)
        self.assertEqual(measure(a,b,1,w,1)[0][1][-1],0.)
        self.assertIsNone(measure(a,b,2,w,.99)[0][1][-1])

    def test_same_sign_but_overlapping(self):
        a=np.array([[0.],[30.]])
        b=a+4.
        self.assertEqual(bands(a,b,1)[0],1)
        self.assertEqual(bands(a,b[::-1],1)[0],2)

    def test_exact_integer_pairs(self):
        values=np.arange(-2,3)
        v=np.stack(np.meshgrid(values,values,values,values)).reshape(4,-1)
        for cutoff in (0,1,2):
            actual=bands(v[:2],v[2:],cutoff)
            for j,(x,y,u,w) in enumerate(v.T):
                d=[u-x,w-y]
                all_d=[u-x,u-y,w-x,w-y]
                if max(map(abs,d))<=cutoff:target=0
                elif min(d)< -cutoff and max(d)>cutoff:target=2
                elif max(all_d)< -cutoff:target=3
                elif min(all_d)>cutoff:target=4
                else:target=1
                self.assertEqual(actual[j],target)

if __name__=='__main__':unittest.main()

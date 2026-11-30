import unittest
from autonomy_oi_november import compare,ratio,STEP

class TimingTest(unittest.TestCase):
    def test_common_support_and_shift(self):
        bars={i*STEP:(float(i+1),float(i+1)) for i in range(4)}
        m={0:1.,STEP:3.,2*STEP:4.,3*STEP:4.}
        r=compare(m,bars,0)
        self.assertEqual(r["common"],2)
        self.assertEqual(r["plus_within_01pct"],2)
        self.assertEqual(r["zero_within_1pct"],0)
    def test_ratio(self):
        self.assertEqual(ratio("3","2"),2.)
        self.assertIsNone(ratio("1","1"))
        self.assertIsNone(ratio("nan","0.5"))

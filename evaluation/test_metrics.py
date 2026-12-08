import unittest
from .metrics import evaluate

class MetricsTests(unittest.TestCase):
    def test_example(self):
        m = evaluate(['a','b','c','d','e'], {'a':2,'b':1,'c':0,'d':2,'e':0,'f':2}, 5)
        self.assertAlmostEqual(m['precision'], 2/5)
        self.assertAlmostEqual(m['recall'], 2/3)
        self.assertAlmostEqual(m['ap'], 0.5)
        self.assertAlmostEqual(m['f1'], 0.5)
    def test_perfect(self):
        m = evaluate(['a','b'], {'a':2,'b':2}, 2)
        self.assertTrue(all(v == 1 for v in m.values()))
    def test_empty(self):
        self.assertEqual(evaluate([], {'a':0}, 5)['ndcg'], 0)
    def test_graded(self):
        self.assertLess(evaluate(['b','a'], {'a':2,'b':1},2)['ndcg'],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate(['a','a'], {'a':2},2)

import unittest
from interval_review import sums


class Tests(unittest.TestCase):
    def test_cancellation(self):
        first = [1.e12,.00001]
        after = [1.e12]
        export = [.00001]
        self.assertNotEqual(sum(first)-sum(after),export[0])
        self.assertEqual(sums(export,first,after),(0.,.00001))

    def test_imbalance(self):
        error,through = sums([.5],[10.],[9.25])
        self.assertEqual(error,.25)
        self.assertEqual(through,.75)
        self.assertGreater(error,.001*through)


if __name__ == '__main__':
    unittest.main()

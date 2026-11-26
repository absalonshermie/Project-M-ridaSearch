import random
import unittest
from tests.helpers import *  # noqa
from meridasearch.trees import AVLTree, BST


def build(cls, keys):
    t = cls()
    for i, k in enumerate(keys):
        t.insert(k, i)
    return t


class TestTrees(unittest.TestCase):
    def setUp(self):
        rnd = random.Random(5)
        self.keys = [rnd.randrange(0, 3000) for _ in range(2000)]      # con duplicados

    def check_range_vs_brute(self, cls):
        t = build(cls, self.keys)
        rnd = random.Random(9)
        for _ in range(100):
            lo = rnd.randrange(0, 3000)
            hi = lo + rnd.randrange(0, 400)
            got = sorted(t.range_query(lo, hi).to_list())
            want = sorted(i for i, k in enumerate(self.keys) if lo <= k <= hi)
            self.assertEqual(got, want)

    def test_bst_range(self):
        self.check_range_vs_brute(BST)

    def test_avl_range(self):
        self.check_range_vs_brute(AVLTree)

    def test_search_and_duplicates(self):
        t = build(AVLTree, [5, 5, 5, 3])
        self.assertEqual(sorted(t.search(5).to_list()), [0, 1, 2])
        self.assertIsNone(t.search(99))
        self.assertEqual(len(t), 2)

    def test_inorder_is_sorted(self):
        for cls in (BST, AVLTree):
            ks = build(cls, self.keys).inorder_keys().to_list()
            self.assertEqual(ks, sorted(set(self.keys)))

    def test_empty_and_inverted_range(self):
        self.assertEqual(len(BST().range_query(0, 10)), 0)
        self.assertEqual(len(build(AVLTree, [1, 2, 3]).range_query(10, 5)), 0)

    def test_avl_invariant_random_and_sorted(self):
        for keys in (self.keys, list(range(3000)), list(range(3000, 0, -1))):
            t = build(AVLTree, keys)
            self.assertTrue(t.is_balanced())
            self.assertLessEqual(t.height(), 1.45 * len(t).bit_length() + 2)

    def test_bst_degenerates_on_sorted_input_but_avl_does_not(self):
        keys = list(range(1500))
        self.assertEqual(build(BST, keys).height(), 1500)
        avl = build(AVLTree, keys)
        self.assertLessEqual(avl.height(), 12)
        self.assertGreater(avl.rotations, 0)

    def test_degenerate_bst_does_not_overflow_stack(self):
        t = build(BST, list(range(5000)))        # altura 5000: todo es iterativo
        self.assertEqual(len(t.range_query(100, 200)), 101)


if __name__ == "__main__":
    unittest.main()

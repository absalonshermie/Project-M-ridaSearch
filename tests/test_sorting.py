import random
import unittest
from tests.helpers import *  # noqa
from meridasearch.heap import top_k
from meridasearch.sorting import ALGORITHMS, heap_sort, insertion_sort, merge_sort


class TestSorting(unittest.TestCase):
    def test_all_algorithms_match_sorted(self):
        rnd = random.Random(1)
        for n in (0, 1, 2, 3, 10, 257):
            data = [rnd.randrange(-50, 50) for _ in range(n)]
            for name, fn in ALGORITHMS.items():
                self.assertEqual(fn(data).to_list(), sorted(data), (name, n))

    def test_already_sorted_reversed_and_equal(self):
        for data in (list(range(100)), list(range(100, 0, -1)), [7] * 50):
            for fn in ALGORITHMS.values():
                self.assertEqual(fn(data).to_list(), sorted(data))

    def test_multikey_and_stability(self):
        rows = [("YUC", "Mérida", "Centro", 1), ("YUC", "Kanasín", "Centro", 2),
                ("CAM", "Mérida", "Centro", 3), ("YUC", "Mérida", "Centro", 4), ("YUC", "Mérida", "Alamos", 5)]
        key = lambda r: (r[0], r[1], r[2])
        want = sorted(rows, key=key)
        for fn in (insertion_sort, merge_sort, heap_sort):
            self.assertEqual(fn(rows, key=key).to_list(), want)       # incluso heap: mismo orden estable

    def test_records_multikey(self):
        e = engine()
        outs = [e.sorted_records(a).to_list() for a in ("merge", "heap")]
        self.assertEqual(outs[0], outs[1])
        keys = [(r.estado_n, r.municipio_n, r.norm) for r in outs[0]]
        self.assertEqual(keys, sorted(keys))

    def test_unknown_algorithm_and_field(self):
        with self.assertRaises(ValueError):
            engine().sorted_records("burbuja")
        with self.assertRaises(ValueError):
            engine().sorted_records("merge", fields=("nope",))

    def test_top_k(self):
        rnd = random.Random(4)
        data = [rnd.randrange(1000) for _ in range(5000)]
        for k in (1, 5, 50):
            self.assertEqual(top_k(data, k), sorted(data, reverse=True)[:k])
        self.assertEqual(top_k(data, 0), [])
        self.assertEqual(top_k([3, 1], 10), [3, 1])

    def test_top_k_tie_break_first_seen(self):
        items = [("b", 2), ("a", 2), ("c", 2), ("d", 1)]
        self.assertEqual(top_k(items, 2, key=lambda t: t[1]), [("b", 2), ("a", 2)])


if __name__ == "__main__":
    unittest.main()

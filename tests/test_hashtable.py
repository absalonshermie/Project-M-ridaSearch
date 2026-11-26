import random
import unittest
from tests.helpers import *  # noqa
from meridasearch.hashtable import HashTable


class TestHashTable(unittest.TestCase):
    def test_put_get_replace(self):
        h = HashTable()
        h.put("97000", 1)
        h.put("97000", 2)
        self.assertEqual(h.get("97000"), 2)
        self.assertEqual(len(h), 1)
        self.assertIsNone(h.get("00000"))
        self.assertEqual(h.get("00000", "x"), "x")

    def test_against_dict_oracle_with_removals(self):
        rnd = random.Random(3)
        h, oracle = HashTable(), {}
        for _ in range(20000):
            k = str(rnd.randrange(5000)).zfill(5)
            op = rnd.random()
            if op < 0.6:
                h.put(k, op)
                oracle[k] = op
            elif op < 0.8:
                self.assertEqual(h.remove(k), k in oracle)
                oracle.pop(k, None)
            else:
                self.assertEqual(h.get(k), oracle.get(k))
        self.assertEqual(len(h), len(oracle))
        self.assertEqual(dict(h.items()), oracle)

    def test_resize_keeps_everything_and_load_factor(self):
        h = HashTable(16)
        for i in range(10000):
            h.put(i, i * 2)
        self.assertTrue(all(h.get(i) == i * 2 for i in range(10000)))
        self.assertLessEqual(h.stats()["load_factor"], 0.61)

    def test_collisions_are_resolved(self):
        h = HashTable(16)
        for i in range(500):
            h.put("k%d" % i, i)
        self.assertGreater(h.collisions, 0)          # sí hubo colisiones...
        self.assertTrue(all(h.get("k%d" % i) == i for i in range(500)))   # ...y se resolvieron

    def test_tombstone_reuse(self):
        h = HashTable(16)
        for i in range(8):
            h.put(i, i)
        for i in range(8):
            h.remove(i)
        for i in range(8):
            h.put(i, i + 100)
        self.assertEqual([h.get(i) for i in range(8)], [i + 100 for i in range(8)])


if __name__ == "__main__":
    unittest.main()

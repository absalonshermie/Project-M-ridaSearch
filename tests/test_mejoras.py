import random
import unittest
from tests.helpers import *  # noqa
from meridasearch.hashtable import HashTable
from meridasearch.heap import top_k
from meridasearch.sorting import merge_sort
from meridasearch.text import damerau_osa, levenshtein, normalize
from meridasearch.trie import Trie


def make(words):
    t = Trie()
    for i, w in enumerate(words):
        t.insert(normalize(w), i)
    return t


class TestDamerau(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(damerau_osa("merdia", "merida"), 1)
        self.assertEqual(levenshtein("merdia", "merida"), 2)       # sin transposición cuesta 2
        self.assertEqual(damerau_osa("abcd", "acbd"), 1)
        self.assertEqual(damerau_osa("ca", "abc"), 3)               # OSA (no DL irrestricto)
        self.assertEqual(damerau_osa("", "abc"), 3)
        self.assertEqual(damerau_osa("igual", "igual"), 0)

    def test_osa_never_worse_than_levenshtein(self):
        rnd = random.Random(8)
        for _ in range(300):
            a = "".join(rnd.choice("abc") for _ in range(rnd.randint(0, 6)))
            b = "".join(rnd.choice("abc") for _ in range(rnd.randint(0, 6)))
            self.assertLessEqual(damerau_osa(a, b), levenshtein(a, b))

    def test_trie_fuzzy_with_transpositions_matches_bruteforce(self):
        """Valida que la poda (que mira dos filas hacia atrás) no pierda coincidencias."""
        rnd = random.Random(21)
        for alphabet in ("ab", "abcde"):
            words = {"".join(rnd.choice(alphabet) for _ in range(rnd.randint(1, 8))) for _ in range(500)}
            t = make(sorted(words))
            for _ in range(80):
                term = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(1, 8)))
                for d in (0, 1, 2, 3):
                    got = sorted((w, dist) for w, dist, _ in t.fuzzy(term, d))
                    want = sorted((w, damerau_osa(w, term)) for w in words if damerau_osa(w, term) <= d)
                    self.assertEqual(got, want, (alphabet, term, d))

    def test_transposed_typo_found_only_with_damerau(self):
        t = make(["merida", "kanasin", "valladolid"])
        self.assertEqual([w for w, _, _ in t.fuzzy("merdia", 1)], ["merida"])
        self.assertEqual(t.fuzzy("merdia", 1, transpositions=False), [])

    def test_engine_default_is_damerau(self):
        e = engine()
        self.assertTrue(any(w == "chuburna" for w, _, _ in e.fuzzy("chuburan", 1)))
        self.assertFalse(any(w == "chuburna" for w, _, _ in e.fuzzy("chuburan", 1, transpositions=False)))


class TestCollisionStrategies(unittest.TestCase):
    def test_all_strategies_correct_against_dict(self):
        for mode in ("double", "linear", "quadratic"):
            rnd = random.Random(1)
            h, oracle = HashTable(16, probing=mode), {}
            for _ in range(15000):
                k = str(rnd.randrange(4000)).zfill(5)
                op = rnd.random()
                if op < 0.6:
                    h.put(k, op); oracle[k] = op
                elif op < 0.8:
                    self.assertEqual(h.remove(k), k in oracle); oracle.pop(k, None)
                else:
                    self.assertEqual(h.get(k), oracle.get(k))
            self.assertEqual(dict(h.items()), oracle, mode)

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            HashTable(probing="cuco")

    def test_linear_probing_clusters_more_than_double_hashing_at_high_load(self):
        rnd = random.Random(3)
        keys = ["%08d" % k for k in rnd.sample(range(10 ** 8), 3480)]          # carga ~0.85 de 4096
        absent = ["%08d" % k for k in rnd.sample(range(10 ** 8, 2 * 10 ** 8), 500)]
        avg = {}
        for mode in ("double", "linear"):
            t = HashTable(4096, probing=mode, max_load=0.95)
            for k in keys:
                t.put(k, 1)
            self.assertEqual(t.stats()["capacity"], 4096)                       # no hubo resize
            avg[mode] = sum(t.probe_count(k) for k in absent) / len(absent)
        self.assertGreater(avg["linear"], 2 * avg["double"])

    def test_engine_accepts_probing(self):
        from meridasearch import MeridaSearch
        e = MeridaSearch(dataset()[0], probing="linear")
        self.assertEqual(len(e.by_cp("97000")), len(engine().by_cp("97000")))
        self.assertEqual(e.cp_index.stats()["probing"], "linear")


class TestTopKFairComparison(unittest.TestCase):
    def test_heap_equals_full_sort_and_cut(self):
        rnd = random.Random(6)
        items = [("%05d" % i, rnd.randrange(1, 12)) for i in range(3000)]
        for k in (1, 10, 100, 2999, 5000):
            heap = top_k(items, k, key=lambda it: (it[1], -int(it[0])))
            cut = merge_sort(items, key=lambda it: (-it[1], int(it[0]))).to_list()[:k]
            self.assertEqual(heap, cut)


if __name__ == "__main__":
    unittest.main()

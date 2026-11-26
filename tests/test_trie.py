import random
import unittest
from tests.helpers import *  # noqa
from meridasearch.text import levenshtein, normalize
from meridasearch.trie import Trie


def make(words):
    t = Trie()
    for i, w in enumerate(words):
        t.insert(normalize(w), i)
    return t


class TestTrie(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("  Peñón de los BAÑOS! "), "penon de los banos")
        self.assertEqual(normalize("Mérida-Centro"), "merida centro")

    def test_autocomplete_alphabetical_and_limit(self):
        t = make(["Centro", "Centenario", "Cenote", "Cholul", "Cen"])
        got = [w for w, _ in t.autocomplete("cen", 10)]
        self.assertEqual(got, ["cen", "cenote", "centenario", "centro"])
        self.assertEqual(len(t.autocomplete("cen", 2)), 2)
        self.assertEqual(t.autocomplete("zzz"), [])

    def test_duplicates_share_a_word(self):
        t = make(["Centro", "centro", "CENTRO"])
        self.assertEqual(len(t), 1)
        self.assertEqual(len(t.autocomplete("centro")[0][1]), 3)

    def test_empty_prefix_returns_words(self):
        self.assertEqual(len(make(["a", "b", "c"]).autocomplete("", 10)), 3)

    def test_levenshtein_known_values(self):
        self.assertEqual(levenshtein("kitten", "sitting"), 3)
        self.assertEqual(levenshtein("", "abc"), 3)
        self.assertEqual(levenshtein("merida", "merida"), 0)

    def test_fuzzy_matches_bruteforce(self):
        rnd = random.Random(2)
        letters = "abcde"
        words = {"".join(rnd.choice(letters) for _ in range(rnd.randint(1, 7))) for _ in range(400)}
        t = make(sorted(words))
        for _ in range(60):
            term = "".join(rnd.choice(letters) for _ in range(rnd.randint(1, 7)))
            for d in (0, 1, 2):
                got = sorted((w, dist) for w, dist, _ in t.fuzzy(term, d, transpositions=False))
                want = sorted((w, levenshtein(w, term)) for w in words if levenshtein(w, term) <= d)
                self.assertEqual(got, want, (term, d))

    def test_fuzzy_prunes(self):
        t = make(["w%05d" % i for i in range(3000)])
        t.fuzzy("w00001", 1)
        self.assertLess(t.visited, t.nodes)       # la poda evita recorrer todo el trie


if __name__ == "__main__":
    unittest.main()

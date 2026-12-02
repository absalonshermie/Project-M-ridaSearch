import random
import unittest
from tests.helpers import *  # noqa
from meridasearch import MeridaSearch, brute, load_catalog
from meridasearch.cli import Shell
from meridasearch.records import parse_text, sample


class TestEngineVsBruteForce(unittest.TestCase):
    def test_exact_cp(self):
        e = engine()
        for r in list(e.record_list)[::97]:
            self.assertEqual(sorted(map(repr, e.by_cp(r.cp))), sorted(map(repr, brute.by_cp(e.record_list, r.cp))))
        self.assertEqual(e.by_cp("00000"), [])
        self.assertEqual(len(e.by_cp(97000)), len(brute.by_cp(e.record_list, "97000")))

    def test_range_is_the_example_from_the_assignment(self):
        for tree in ("avl", "bst"):
            e = engine(tree)
            got = e.range_cp(97000, 97299)
            self.assertGreater(len(got), 0)
            self.assertEqual(sorted(map(repr, got)), sorted(map(repr, brute.range_cp(e.record_list, 97000, 97299))))

    def test_autocomplete_and_fuzzy(self):
        e = engine()
        for p in ("cen", "san", "chub", "x", "zzzz"):
            self.assertEqual([w for w, _ in e.autocomplete(p, 10)], brute.autocomplete(e.record_list, p, 10))
        got = [(d, w) for w, d, _ in e.fuzzy("chuburma", 1)]
        self.assertEqual(got, brute.fuzzy(e.record_list, "chuburma", 1))
        self.assertTrue(any(w == "chuburna" for _, w in got))     # typo corregido

    def test_top_k(self):
        e = engine()
        self.assertEqual([(cp, n) for cp, n in e.top_k(5, "cp")], brute.top_k_cp(e.record_list, 5))
        # independiente de los datos: se compara contra fuerza bruta (no se asume que gane Mérida)
        top = e.top_k(5, "municipio")
        self.assertEqual(top, brute.top_k_municipio(e.record_list, 5))
        self.assertTrue(all(top[i][1] >= top[i + 1][1] for i in range(len(top) - 1)))
        with self.assertRaises(ValueError):
            e.top_k(3, "xx")

    def test_shortest_path_symmetric_cost(self):
        e = engine()
        ab = e.shortest_path("Mérida, Yucatán", "Juárez, Veracruz de Ignacio de la Llave")
        ba = e.shortest_path("Juárez, Veracruz de Ignacio de la Llave", "Mérida, Yucatán")
        if ab is not None:
            self.assertEqual(ab[0], ba[0])

    def test_ambiguous_name_is_reported(self):
        with self.assertRaises(ValueError):
            engine().resolve_municipality("Benito Juárez")

    def test_bst_and_avl_engines_agree(self):
        a, b = engine("avl"), engine("bst")
        self.assertEqual(sorted(map(repr, a.range_cp(1000, 9000))), sorted(map(repr, b.range_cp(1000, 9000))))


class TestLoader(unittest.TestCase):
    def test_dirty_file_is_survivable(self):
        recs, st = dataset(3000, seed=2, dirty=True)
        self.assertGreater(st.skipped, 0)
        self.assertEqual(st.loaded, len(recs))
        MeridaSearch(recs)                                         # y se puede indexar

    def test_dedupe_removes_exact_duplicates(self):
        raw, st_raw = dataset(3000, seed=2, dirty=True, dedupe=False)
        ded, st = dataset(3000, seed=2, dirty=True, dedupe=True)
        self.assertGreater(st.duplicates, 0)
        self.assertEqual(len(raw) - len(ded), st.duplicates)

    def test_parse_text_minimal_and_errors(self):
        txt = "aviso\nd_codigo|d_asenta|d_tipo_asenta|D_mnpio|d_estado\n97000|Centro|Colonia|Mérida|Yucatán\n1000|X|Y|Z|W\nmal|fila\n"
        recs, st = parse_text(txt)
        self.assertEqual((len(recs), st.skipped), (2, 1))
        self.assertEqual(recs[1].cp, "01000")                        # relleno con ceros
        with self.assertRaises(ValueError):
            parse_text("sin encabezado\n1|2|3")

    def test_sample_is_uniform_and_sized(self):
        recs, _ = dataset()
        s = sample(recs, 500)
        self.assertEqual(len(s), 500)
        self.assertGreater(len({r.estado for r in s.to_list()}), 20)  # abarca el país


class TestShell(unittest.TestCase):
    def test_commands_and_undo_redo_batch(self):
        sh = Shell(engine())
        self.assertIn("CP 97000", sh.execute("cp 97000")[0])
        sh.execute("rango 97000 97010")
        self.assertIn("Deshecho", sh.execute("undo")[0])
        self.assertIn("Rehecho", sh.execute("redo")[0])
        sh.execute("lote add cp 97001")
        sh.execute('lote add auto "cen" 2')
        out = sh.execute("lote run")
        self.assertTrue(out[0].startswith("▶") and any("sugerencia" in l for l in out))
        self.assertIn("Comando desconocido", sh.execute("zzz")[0])
        self.assertTrue(sh.execute("cp")[0].startswith("Error"))     # faltan argumentos: no truena
        self.assertIn("Aceleración", sh.execute("comparar cp 97000")[2])


if __name__ == "__main__":
    unittest.main()

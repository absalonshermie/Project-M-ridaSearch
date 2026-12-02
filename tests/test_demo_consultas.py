"""Pruebas de las correcciones de demo: fuzzy por palabra, autocompletado ordenado, Top-K por
estado y grafo de municipios (solo mismo estado + zona postal). Usan un catálogo mínimo
con respuesta conocida y, además, comparan contra fuerza bruta en datos sintéticos."""
import unittest
from tests.helpers import *  # noqa
from meridasearch import MeridaSearch, brute
from meridasearch.cli import Shell
from meridasearch.records import parse_text

HEAD = "aviso\nd_codigo|d_asenta|d_tipo_asenta|D_mnpio|d_estado\n"
ROWS = [
    ("96990", "Centro", "Colonia", "Uxpanapa", "Veracruz de Ignacio de la Llave"),
    ("97000", "Mérida Centro", "Colonia", "Mérida", "Yucatán"),
    ("97000", "Centro", "Colonia", "Mérida", "Yucatán"),
    ("97203", "Chuburná de Hidalgo", "Colonia", "Mérida", "Yucatán"),
    ("97203", "Brisas de Chuburná", "Fraccionamiento", "Mérida", "Yucatán"),
    ("97205", "Chuburná Inn", "Fraccionamiento", "Mérida", "Yucatán"),
    ("97205", "Villas de Mérida", "Fraccionamiento", "Mérida", "Yucatán"),
    ("97305", "Caucel", "Colonia", "Mérida", "Yucatán"),
    ("97310", "Progreso Centro", "Colonia", "Progreso", "Yucatán"),
    ("97320", "Centro", "Colonia", "Progreso", "Yucatán"),
    ("97345", "Conkal", "Pueblo", "Conkal", "Yucatán"),
    ("97390", "Centro", "Colonia", "Umán", "Yucatán"),
    ("97780", "Centro", "Colonia", "Valladolid", "Yucatán"),
    ("97781", "Centenario", "Colonia", "Valladolid", "Yucatán"),
    ("83000", "Centro", "Colonia", "Hermosillo", "Sonora"),
    ("83010", "Centro", "Colonia", "Hermosillo", "Sonora"),
    ("83020", "Centro", "Colonia", "Hermosillo", "Sonora"),
    ("83030", "Villa de Seris", "Colonia", "Hermosillo", "Sonora"),
]


def mini():
    recs, _ = parse_text(HEAD + "\n".join("|".join(r) for r in ROWS) + "\n")
    return MeridaSearch(recs)


class TestFuzzyPorPalabra(unittest.TestCase):
    def test_palabra_dentro_de_nombre_largo(self):
        e = mini()
        res = e.fuzzy_search("chuburna", 1)
        self.assertEqual([(t, d, len(r)) for t, d, r, _ in res], [("chuburna", 0, 3)])
        self.assertEqual(res[0][3], "palabra")
        # el nombre entero 'Chuburná' nunca existió: antes devolvía 0 resultados
        self.assertEqual(e.fuzzy("chuburna", 1), [])

    def test_transposicion_encuentra_merida_centro(self):
        e = mini()
        res = e.fuzzy_search("merdia", 1)
        self.assertEqual([(t, d) for t, d, _, _ in res], [("merida", 1)])
        names = sorted(r.asenta for r in res[0][2])
        self.assertEqual(names, ["Mérida Centro", "Villas de Mérida"])
        self.assertEqual(e.representative(res[0][2]).asenta, "Mérida Centro")

    def test_acentos_y_mayusculas_no_importan(self):
        e = mini()
        self.assertEqual(len(e.fuzzy_search("CHÚBURNÁ", 0)), 1)

    def test_frase_de_varias_palabras_usa_nombre_entero(self):
        e = mini()
        res = e.fuzzy_search("merida cenro", 1)
        self.assertEqual([(t, k) for t, _, _, k in res], [("merida centro", "nombre")])

    def test_filtro_por_lugar(self):
        e = mini()
        self.assertEqual(len(e.fuzzy_search("centro", 0)), 1)
        res = e.fuzzy_search("centro", 0, place="Sonora")
        self.assertEqual(len(res[0][2]), 3)
        self.assertEqual(e.fuzzy_search("centro", 0, place="Atlantis"), [])

    def test_trie_de_palabras_coincide_con_fuerza_bruta(self):
        e = engine()
        for term in ("chuburma", "merdia", "centro", "sna", "xcalacoco", "zzzz"):
            for trans in (True, False):
                got = [(d, -len(r), t) for t, d, r, _ in e.fuzzy_search(term, 1, None, trans)]
                self.assertEqual(got, brute.fuzzy_search(e.record_list, term, 1, trans), (term, trans))


class TestAutocompletadoOrdenado(unittest.TestCase):
    def test_mas_frecuentes_primero(self):
        e = mini()
        res = e.suggest("cen", 10)
        self.assertEqual([(w, len(r)) for w, r in res], [("centro", 8), ("centenario", 1)])

    def test_empate_alfabetico_y_limite(self):
        e = mini()
        self.assertEqual([w for w, _ in e.suggest("c", 3)], ["centro", "caucel", "centenario"])

    def test_filtro_por_estado(self):
        e = mini()
        res = e.suggest("cen", 10, place="Sonora")
        self.assertEqual([(w, len(r)) for w, r in res], [("centro", 3)])

    def test_coincide_con_fuerza_bruta(self):
        e = engine()
        for p in ("cen", "san", "chub", "x", "zzzz", ""):
            got = [(w, len(r)) for w, r in e.suggest(p, 10)]
            self.assertEqual(got, brute.suggest(e.record_list, p, 10), p)


class TestTopK(unittest.TestCase):
    def test_gana_el_municipio_con_mas_asentamientos_no_merida(self):
        e = mini()
        self.assertEqual(e.top_k(2, "municipio"), [("Mérida, Yucatán", 7), ("Hermosillo, Sonora", 4)])
        self.assertEqual(e.top_k(1, "municipio", place="Sonora"), [("Hermosillo, Sonora", 4)])
        self.assertEqual(e.top_k(5, "municipio", place="Atlantis"), [])

    def test_top_cp_por_estado(self):
        e = mini()
        self.assertEqual(e.top_k(1, "cp", place="Yucatán"), [("97000", 2)])

    def test_coincide_con_fuerza_bruta_en_sinteticos(self):
        e = engine()
        for k in (1, 5, 50):
            self.assertEqual(e.top_k(k, "municipio"), brute.top_k_municipio(e.record_list, k))


class TestGrafo(unittest.TestCase):
    def test_no_cruza_estados(self):
        e = mini()
        g = e.graph
        for u in range(len(g)):
            nb = g.neighbors(u)
            estado = g.labels[u].split(", ")[1]
            for i in range(len(nb)):
                self.assertEqual(g.labels[nb[i][0]].split(", ")[1], estado)
        self.assertIsNone(e.shortest_path("Mérida, Yucatán", "Uxpanapa, Veracruz de Ignacio de la Llave"))

    def test_zona_postal_conecta_vecinos_de_merida(self):
        e = mini()
        e.build_graph(max_gap=500)        # en este catálogo mínimo no hay CP intermedios hasta 977xx
        vecinos = [n for n, d in e.reachable("Mérida, Yucatán", 1) if d == 1]
        self.assertEqual(vecinos, ["Conkal, Yucatán", "Progreso, Yucatán", "Umán, Yucatán"])
        # Valladolid (zona 977) queda más lejos que los vecinos de la zona 973
        costo_umn = e.shortest_path("Mérida, Yucatán", "Umán, Yucatán")[0]
        ruta = e.shortest_path("Mérida, Yucatán", "Valladolid, Yucatán")
        self.assertGreater(ruta[0], costo_umn)
        self.assertEqual(ruta[1][0], "Mérida, Yucatán")

    def test_costo_simetrico_y_directo_gana(self):
        e = mini()
        ab = e.shortest_path("Mérida, Yucatán", "Progreso, Yucatán")
        ba = e.shortest_path("Progreso, Yucatán", "Mérida, Yucatán")
        self.assertEqual(ab[0], ba[0])
        self.assertEqual(ab[1], ["Mérida, Yucatán", "Progreso, Yucatán"])

    def test_en_datos_sinteticos_todas_las_aristas_son_del_mismo_estado(self):
        g = engine().graph
        self.assertGreater(g.edges, 0)
        for u in range(len(g)):
            nb = g.neighbors(u)
            for i in range(len(nb)):
                self.assertEqual(g.labels[u].split(", ")[-1], g.labels[nb[i][0]].split(", ")[-1])
                self.assertGreaterEqual(nb[i][1], 1)


class TestCLIDemo(unittest.TestCase):
    def test_comandos_corregidos(self):
        sh = Shell(mini())
        out = sh.execute("fuzzy chuburna")
        self.assertIn("palabra 'chuburna'", out[1])
        out = sh.execute("fuzzy merdia en Yucatán")
        self.assertIn("Mérida Centro", out[1])
        out = sh.execute("auto cen en Sonora")
        self.assertIn("Centro  (3,", out[1])
        out = sh.execute("top 1 municipio en Yucatán")
        self.assertIn("Mérida, Yucatán — 7", out[1])
        self.assertTrue(sh.execute("auto cen en")[0].startswith("Error"))
        self.assertIn("Aceleración", sh.execute("comparar fuzzy merdia")[2])
        self.assertIn("Aceleración", sh.execute("comparar auto cen")[2])


if __name__ == "__main__":
    unittest.main()

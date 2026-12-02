"""Motor MéridaSearch: une los 4 módulos (A índices, B ranking, C grafo, D historial)."""
from time import perf_counter

from .graph import build_municipality_graph
from .hashtable import HashTable
from .heap import top_k as heap_top_k
from .linear import DynamicArray
from .records import make_key
from .sorting import ALGORITHMS, merge_sort
from .text import normalize
from .trees import AVLTree, BST
from .trie import Trie


class MeridaSearch:
    def __init__(self, records, tree="avl", probing="double"):
        if tree not in ("avl", "bst"):
            raise ValueError("tree debe ser 'avl' o 'bst'")
        self.records = records
        self.tree_kind = tree
        self.probing = probing
        self.build_times = {}
        self._list = None
        self._graph = None
        self._name_index = None
        self._muni_items = None
        self._word_trie = None
        self._build()

    # ------------------------------------------------------------------ Módulo A
    def _build(self):
        recs, n = self.records, len(self.records)

        t = perf_counter()
        self.cp_index = HashTable(capacity=max(16, n // 2), probing=self.probing)
        for i in range(n):
            cp = recs[i].cp
            rows = self.cp_index.get(cp)
            if rows is None:
                rows = DynamicArray(capacity=2)
                self.cp_index.put(cp, rows)
            rows.append(i)
        self.build_times["hash"] = perf_counter() - t

        t = perf_counter()
        self.range_index = AVLTree() if self.tree_kind == "avl" else BST()
        for i in range(n):
            self.range_index.insert(recs[i].cp_int, i)
        self.build_times["arbol_" + self.tree_kind] = perf_counter() - t

        t = perf_counter()
        self.trie = Trie()
        for i in range(n):
            self.trie.insert(recs[i].norm, i)
        self.build_times["trie"] = perf_counter() - t

    @property
    def record_list(self):
        """Copia en lista estándar (solo para la línea base de fuerza bruta)."""
        if self._list is None:
            self._list = self.records.to_list()
        return self._list

    def _fetch(self, rows):
        return [self.records[rows[i]] for i in range(len(rows))]

    def by_cp(self, cp):
        rows = self.cp_index.get(str(cp).zfill(5))
        return [] if rows is None else self._fetch(rows)

    def range_cp(self, lo, hi):
        return self._fetch(self.range_index.range_query(int(lo), int(hi)))

    def autocomplete(self, prefix, limit=10):
        found = self.trie.autocomplete(normalize(prefix), limit)
        return [(w, self._fetch(rows)) for w, rows in found]

    def fuzzy(self, term, max_dist=1, limit=None, transpositions=True):
        found = self.trie.fuzzy(normalize(term), max_dist, limit, transpositions)
        return [(w, d, self._fetch(rows)) for w, d, rows in found]

    # ---- búsqueda por PALABRA y ranking (mejoras para la demo) -------------------------
    @property
    def word_trie(self):
        """Segundo trie: una entrada por PALABRA de cada asentamiento ('Chuburná de Hidalgo'
        -> 'chuburna', 'de', 'hidalgo'). Se construye la primera vez que se usa (o en el
        calentamiento al arrancar) para no alterar los tiempos/memoria del trie principal."""
        if self._word_trie is None:
            t = perf_counter()
            wt = Trie()
            recs = self.records
            for i in range(len(recs)):
                words = recs[i].norm.split(" ")
                for k in range(len(words)):
                    w = words[k]
                    repeated = False
                    for m in range(k):               # una palabra repetida cuenta una vez por fila
                        if words[m] == w:
                            repeated = True
                            break
                    if not repeated:
                        wt.insert(w, i)
            self._word_trie = wt
            self.build_times["trie_palabras"] = perf_counter() - t
        return self._word_trie

    @property
    def trie_words_built(self):
        return self._word_trie is not None

    @staticmethod
    def _in_place(rec, place_n):
        return place_n is None or rec.estado_n == place_n or rec.municipio_n == place_n

    def _fetch_in(self, rows, place):
        """Filas como Records; si `place` (estado o municipio) está dado, solo las de ese lugar."""
        place_n = normalize(place) if place else None
        out = []
        for i in range(len(rows)):
            r = self.records[rows[i]]
            if self._in_place(r, place_n):
                out.append(r)
        return out

    @staticmethod
    def representative(recs):
        """Fila de ejemplo más representativa: del municipio con más coincidencias y, dentro de
        él, la de nombre más corto (p. ej. 'Mérida Centro' antes que 'Villas de Mérida')."""
        pos = HashTable(16)
        counts = DynamicArray()
        for i in range(len(recs)):
            k = recs[i].muni_key
            p = pos.get(k)
            if p is None:
                p = len(counts)
                pos.put(k, p)
                counts.append(0)
            counts[p] += 1
        best_p = 0
        for p in range(1, len(counts)):
            if counts[p] > counts[best_p]:           # empate: gana el que apareció primero
                best_p = p
        best = None
        for i in range(len(recs)):
            r = recs[i]
            if pos.get(r.muni_key) == best_p and (best is None or len(r.norm) < len(best.norm)):
                best = r
        return best

    def suggest(self, prefix, limit=10, place=None):
        """Autocompletado ORDENADO: de todos los nombres que empiezan con `prefix`, devuelve
        los `limit` más frecuentes (más asentamientos con ese nombre); a igual frecuencia,
        orden alfabético. Con `place` solo cuenta ese estado o municipio.
        Usa el trie para llegar al prefijo y nuestro min-heap (Top-K) para ordenar.
        Devuelve [(nombre_normalizado, [Record])]."""
        found = self.trie.autocomplete(normalize(prefix), 1 << 30)
        cands = []
        for w, rows in found:
            recs = self._fetch_in(rows, place)
            if len(recs):
                cands.append((w, recs))
        return heap_top_k(cands, limit, key=lambda c: len(c[1]))

    def fuzzy_search(self, term, max_dist=1, limit=15, transpositions=True, place=None):
        """Búsqueda difusa completa: compara el término contra el NOMBRE ENTERO del asentamiento
        (trie principal) y, si el término es una sola palabra, contra cada PALABRA de los nombres
        (trie de palabras). Así 'chuburna' encuentra 'Chuburná de Hidalgo' y 'merdia' encuentra
        'Mérida Centro'. Orden: distancia, luego más asentamientos, luego alfabético.
        Devuelve [(texto, distancia, [Record], 'nombre'|'palabra')]."""
        t = normalize(term)
        out = []
        if t and " " not in t:
            for w, d, rows in self.word_trie.fuzzy(t, max_dist, None, transpositions):
                recs = self._fetch_in(rows, place)
                if len(recs):
                    out.append((w, d, recs, "palabra"))
        n_words = len(out)
        for w, d, rows in self.trie.fuzzy(t, max_dist, None, transpositions):
            recs = self._fetch_in(rows, place)
            # un nombre de una sola palabra ya está incluido (con más filas) en la entrada de palabra
            if len(recs) and not self._has_text(out, w, n_words):
                out.append((w, d, recs, "nombre"))
        ordered = merge_sort(out, key=lambda x: (x[1], -len(x[2]), x[0])).to_list()
        return ordered if limit is None else ordered[:limit]

    @staticmethod
    def _has_text(results, text, upto):
        for i in range(upto):
            if results[i][0] == text:
                return True
        return False

    def warm_up(self):
        """Prepara lo que se construye 'perezosamente' (trie de palabras, conteos por
        municipio, grafo) para que la primera consulta en vivo no tarde segundos."""
        t = perf_counter()
        self.word_trie
        self._municipality_items()
        self.graph
        return perf_counter() - t

    # ------------------------------------------------------------------ Módulo B
    def sorted_records(self, algorithm="merge", fields=("estado", "municipio", "asenta")):
        if algorithm not in ALGORITHMS:
            raise ValueError("algoritmo desconocido '%s' (usa: %s)" % (algorithm, ", ".join(ALGORITHMS)))
        return ALGORITHMS[algorithm](self.records, key=make_key(fields))

    def _municipality_items(self):
        if self._muni_items is None:
            pos = HashTable(1024)
            labels, counts, states = DynamicArray(), DynamicArray(), DynamicArray()
            for i in range(len(self.records)):
                r = self.records[i]
                p = pos.get(r.muni_key)
                if p is None:
                    p = len(labels)
                    pos.put(r.muni_key, p)
                    labels.append("%s, %s" % (r.municipio, r.estado))
                    counts.append(0)
                    states.append(r.estado_n)
                counts[p] += 1
            self._muni_items = [(labels[i], counts[i]) for i in range(len(labels))]
            self._muni_states = [states[i] for i in range(len(states))]
        return self._muni_items

    def top_k(self, k=10, by="municipio", place=None):
        """Top-K con min-heap: municipios con más asentamientos (en TODO el país, no solo en
        Mérida), o CP con más asentamientos. `place` limita a un estado (p. ej. 'Yucatán')."""
        place_n = normalize(place) if place else None
        if by == "cp":
            items = []
            for cp, rows in self.cp_index.items():
                if place_n is None:
                    items.append((cp, len(rows)))
                else:
                    n = len(self._fetch_in(rows, place))
                    if n:
                        items.append((cp, n))
            return heap_top_k(items, k, key=lambda it: (it[1], -int(it[0])))
        if by == "municipio":
            items = self._municipality_items()
            if place_n is not None:
                items = [items[i] for i in range(len(items)) if self._muni_states[i] == place_n]
            return heap_top_k(items, k, key=lambda it: it[1])
        raise ValueError("'por' debe ser 'municipio' o 'cp'")

    # ------------------------------------------------------------------ Módulo C
    def build_graph(self, max_gap=300):
        t = perf_counter()
        self._graph = build_municipality_graph(self.records, max_gap)
        by_name = HashTable(1024)
        for i in range(len(self._graph)):
            name = self._graph.keys[i].split("|")[0]
            ids = by_name.get(name)
            if ids is None:
                ids = DynamicArray(capacity=1)
                by_name.put(name, ids)
            ids.append(i)
        self._name_index = by_name
        self.build_times["grafo"] = perf_counter() - t
        return self._graph

    @property
    def graph(self):
        if self._graph is None:
            self.build_graph()
        return self._graph

    def resolve_municipality(self, text):
        """Acepta 'Mérida, Yucatán' o solo 'Mérida' (si es único en el país)."""
        g = self.graph
        parts = [p.strip() for p in text.split(",")]
        if len(parts) >= 2:
            i = g.node_id(normalize(parts[0]) + "|" + normalize(parts[1]))
            if i is None:
                raise KeyError("No existe el municipio '%s'" % text)
            return i
        ids = self._name_index.get(normalize(text))
        if ids is None:
            raise KeyError("No existe el municipio '%s'" % text)
        if len(ids) > 1:
            opts = "; ".join(g.labels[ids[i]] for i in range(len(ids)))
            raise ValueError("'%s' es ambiguo, especifica el estado: %s" % (text, opts))
        return ids[0]

    def reachable(self, origin, hops):
        g = self.graph
        found = g.bfs(self.resolve_municipality(origin), int(hops))
        out = [(g.labels[u], d) for u, d in found]
        return merge_pairs(out)

    def shortest_path(self, a, b):
        g = self.graph
        res = g.shortest_path(self.resolve_municipality(a), self.resolve_municipality(b))
        if res is None:
            return None
        cost, path = res
        return cost, [g.labels[u] for u in path]


def merge_pairs(pairs):
    """Ordena [(etiqueta, saltos)] por saltos y luego etiqueta (con nuestro merge sort)."""
    from .sorting import merge_sort
    return merge_sort(pairs, key=lambda p: (p[1], p[0])).to_list()

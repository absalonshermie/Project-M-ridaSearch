"""Trie para autocompletado y búsqueda difusa por nombre de colonia/asentamiento.

Los hijos de cada nodo se guardan en dos DynamicArray paralelos ORDENADOS por carácter
(búsqueda binaria): así el recorrido produce sugerencias en orden alfabético sin ordenar.
"""
from .linear import DynamicArray, Stack
from .sorting import merge_sort


class _TNode:
    __slots__ = ("chars", "kids", "rows", "word")

    def __init__(self):
        self.chars = None     # creación perezosa: las hojas no gastan memoria
        self.kids = None
        self.rows = None      # DynamicArray de filas si aquí termina una palabra
        self.word = None

    def locate(self, ch):
        """Búsqueda binaria: (posición, encontrado)."""
        if self.chars is None:
            return 0, False
        lo, hi = 0, len(self.chars)
        while lo < hi:
            mid = (lo + hi) // 2
            c = self.chars[mid]
            if c < ch:
                lo = mid + 1
            elif c > ch:
                hi = mid
            else:
                return mid, True
        return lo, False


class Trie:
    def __init__(self):
        self.root = _TNode()
        self.words = 0
        self.nodes = 1
        self.visited = 0       # nodos visitados por la última búsqueda difusa

    def __len__(self):
        return self.words

    def insert(self, word, row):
        node = self.root
        for ch in word:
            pos, found = node.locate(ch)
            if found:
                node = node.kids[pos]
            else:
                child = _TNode()
                if node.chars is None:
                    node.chars = DynamicArray(capacity=1)
                    node.kids = DynamicArray(capacity=1)
                node.chars.insert(pos, ch)
                node.kids.insert(pos, child)
                node = child
                self.nodes += 1
        if node.rows is None:
            node.rows = DynamicArray(capacity=1)
            node.word = word
            self.words += 1
        node.rows.append(row)

    def _walk(self, prefix):
        node = self.root
        for ch in prefix:
            pos, found = node.locate(ch)
            if not found:
                return None
            node = node.kids[pos]
        return node

    def contains(self, word):
        node = self._walk(word)
        return node is not None and node.rows is not None

    def autocomplete(self, prefix, limit=10):
        """Hasta `limit` palabras distintas que empiezan con `prefix`, en orden alfabético.
        Devuelve [(palabra, DynamicArray de filas)]. Costo O(|prefix| + nodos recorridos)."""
        start = self._walk(prefix)
        out = []
        if start is None or limit <= 0:
            return out
        stack = Stack()
        stack.push(start)
        while len(stack):
            node = stack.pop()
            if node.rows is not None:
                out.append((node.word, node.rows))
                if len(out) >= limit:
                    break
            if node.kids is not None:
                for i in range(len(node.kids) - 1, -1, -1):   # el menor sale primero
                    stack.push(node.kids[i])
        return out

    # ---- búsqueda difusa: DP de edición bajando por el trie, con poda -----------------
    def fuzzy(self, term, max_dist=1, limit=None, transpositions=True):
        """Palabras a distancia de edición <= max_dist de `term`.

        Mantiene una fila de la matriz de edición por nodo (y la del abuelo si
        `transpositions`, para la distancia Damerau/OSA) y PODA el subárbol cuando ningún
        descendiente puede quedar a distancia <= max_dist. Devuelve [(palabra, dist, filas)].

        Poda (correcta, ver tests): la fila i+1 se calcula con las filas i (inserción,
        borrado, sustitución) e i-1 (transposición, +1). Por eso con transposiciones solo se
        poda si min(fila i) > d  y  min(fila i-1) >= d; sin ellas, basta min(fila i) > d.
        """
        self.visited = 0
        out = []
        first = list(range(len(term) + 1))
        self._fuzzy(self.root, term, first, None, 0, "", max_dist, transpositions, out)
        ordered = merge_sort(out, key=lambda t: (t[1], t[0])).to_list()
        return ordered if limit is None else ordered[:limit]

    def _fuzzy(self, node, term, prev, prev2, prev_best, pch, d, trans, out):
        if node.kids is None:
            return
        n = len(term)
        for i in range(len(node.kids)):
            ch = node.chars[i]
            child = node.kids[i]
            self.visited += 1
            swap_ok = trans and prev2 is not None
            row = [prev[0] + 1]
            best = row[0]
            for j in range(1, n + 1):
                v = prev[j] + 1
                w = row[j - 1] + 1
                if w < v:
                    v = w
                w = prev[j - 1] + (term[j - 1] != ch)
                if w < v:
                    v = w
                if swap_ok and j > 1 and ch == term[j - 2] and pch == term[j - 1]:
                    w = prev2[j - 2] + 1
                    if w < v:
                        v = w
                row.append(v)
                if v < best:
                    best = v
            if best > d and (not trans or prev_best >= d):
                continue                                   # poda
            if child.rows is not None and row[n] <= d:
                out.append((child.word, row[n], child.rows))
            self._fuzzy(child, term, row, prev, best, ch, d, trans, out)

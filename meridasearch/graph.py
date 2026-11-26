"""Módulo C: grafo de municipios.

MODELO (justificación para el reporte)
  Nodo   = municipio (clave "municipio|estado").
  Arista = dos municipios son vecinos si en el catálogo ORDENADO por código postal hay
           registros consecutivos de ambos. Los CP se asignan por zonas geográficas
           contiguas, así que la adyacencia en el orden de CP aproxima la vecindad física
           (el catálogo no trae coordenadas). Se ignoran saltos mayores a `max_gap`.
  Peso   = 1 + (menor diferencia numérica de CP observada entre ambos municipios).
           Menor peso = zonas postales más pegadas = más "cercanos".
  Limitación: es una aproximación; municipios vecinos sin CP consecutivos pueden quedar sin
           arista, y el peso no es distancia real en km.
"""
from .hashtable import HashTable
from .heap import MinHeap
from .linear import DynamicArray, Queue, Stack
from .sorting import merge_sort

INF = float("inf")


class Graph:
    def __init__(self):
        self._ids = HashTable()
        self.keys = DynamicArray()
        self.labels = DynamicArray()
        self._adj = DynamicArray()
        self.edges = 0

    def __len__(self):
        return len(self.keys)

    def add_node(self, key, label=None):
        i = self._ids.get(key)
        if i is None:
            i = len(self.keys)
            self._ids.put(key, i)
            self.keys.append(key)
            self.labels.append(label if label is not None else key)
            self._adj.append(DynamicArray(capacity=2))
        return i

    def node_id(self, key):
        return self._ids.get(key)

    def neighbors(self, u):
        return self._adj[u]

    def add_edge(self, u, v, w):
        """Arista no dirigida; si ya existe conserva el MENOR peso."""
        if u == v:
            return
        a = self._adj[u]
        for i in range(len(a)):
            if a[i][0] == v:
                if w < a[i][1]:
                    a[i] = (v, w)
                    b = self._adj[v]
                    for j in range(len(b)):
                        if b[j][0] == u:
                            b[j] = (u, w)
                return
        a.append((v, w))
        self._adj[v].append((u, w))
        self.edges += 1

    def bfs(self, start, max_hops):
        """Todo lo alcanzable en <= max_hops saltos. Devuelve [(nodo, saltos)]. O(V+E)."""
        n = len(self.keys)
        dist = DynamicArray.filled(n, -1)
        dist[start] = 0
        q = Queue()
        q.enqueue(start)
        out = []
        while len(q):
            u = q.dequeue()
            d = dist[u]
            out.append((u, d))
            if d == max_hops:
                continue
            nb = self._adj[u]
            for i in range(len(nb)):
                v = nb[i][0]
                if dist[v] < 0:
                    dist[v] = d + 1
                    q.enqueue(v)
        return out

    def shortest_path(self, src, dst):
        """Dijkstra con min-heap propio (eliminación perezosa). O((V+E) log V).
        Devuelve (costo_total, [nodos]) o None si no hay camino."""
        n = len(self.keys)
        dist = DynamicArray.filled(n, INF)
        prev = DynamicArray.filled(n, -1)
        dist[src] = 0
        heap = MinHeap()
        heap.push((0, src))
        while len(heap):
            d, u = heap.pop()
            if d > dist[u]:
                continue
            if u == dst:
                break
            nb = self._adj[u]
            for i in range(len(nb)):
                v, w = nb[i]
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    prev[v] = u
                    heap.push((nd, v))
        if dist[dst] == INF:
            return None
        stack = Stack()
        u = dst
        while u != -1:
            stack.push(u)
            u = prev[u]
        path = []
        while len(stack):
            path.append(stack.pop())
        return dist[dst], path


def build_municipality_graph(records, max_gap=300):
    g = Graph()
    ordered = merge_sort(records, key=lambda r: r.cp_int)
    prev_rec = None
    prev_node = -1
    for i in range(len(ordered)):
        r = ordered[i]
        node = g.add_node(r.muni_key, "%s, %s" % (r.municipio, r.estado))
        if prev_rec is not None and node != prev_node:
            gap = r.cp_int - prev_rec.cp_int
            if gap <= max_gap:
                g.add_edge(prev_node, node, 1 + gap)
        prev_rec, prev_node = r, node
    return g

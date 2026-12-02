"""Módulo C: grafo de municipios.

MODELO (justificación para el reporte)
  Nodo   = municipio (clave "municipio|estado").
  Arista = vecindad deducida SOLO de los CP (el catálogo no trae coordenadas), siempre dentro del
           MISMO ESTADO: (1) misma zona postal (3 primeros dígitos del CP) y (2) registros
           consecutivos en el orden por CP con diferencia <= `max_gap`.
  Peso   = 1 + |centro de CP de A - centro de CP de B| (centro = punto medio del rango de CP).
  Uso    = `alcance` (BFS: municipios a <= N saltos) y `ruta` (Dijkstra: camino de menor costo).
  Limitación: es una aproximación; no hay aristas entre estados y el peso no es distancia en km.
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
    """Construye el grafo de municipios SOLO con datos del catálogo (no hay coordenadas).

    Dos reglas de vecindad, ambas restringidas al MISMO ESTADO (CP de estados distintos que
    quedan juntos en el orden numérico no son vecinos reales: antes salía Mérida–Uxpanapa):
      1. ZONA POSTAL: los municipios que comparten los 3 primeros dígitos del CP (p. ej. 973xx)
         pertenecen a la misma zona de reparto, así que se conectan entre sí.
      2. CONTIGÜIDAD: dos municipios con registros consecutivos en el orden por CP y
         diferencia <= max_gap se conectan (esto une zonas vecinas).
    Peso = 1 + |centro de CP de A - centro de CP de B|, donde el "centro" de un municipio es
    el punto medio de su rango de CP. Como es una distancia sobre una recta, ir directo a un
    vecino de zona cuesta menos que dar rodeos; el +1 penaliza cada salto extra.
    Si una pareja cumple varias reglas se conserva la arista de MENOR peso.
    """
    g = Graph()
    ordered = merge_sort(records, key=lambda r: r.cp_int)
    n = len(ordered)

    lo, hi = DynamicArray(), DynamicArray()          # rango de CP por nodo (mismo índice)
    for i in range(n):
        r = ordered[i]
        node = g.add_node(r.muni_key, "%s, %s" % (r.municipio, r.estado))
        if node == len(lo):
            lo.append(r.cp_int)
            hi.append(r.cp_int)
        else:
            hi[node] = r.cp_int                      # orden creciente: el último es el máximo

    def weight(a, b):
        d = (lo[a] + hi[a]) - (lo[b] + hi[b])        # = 2 * diferencia de centros
        return 1 + (d if d >= 0 else -d) // 2

    # Regla 2: contigüidad dentro del mismo estado
    prev_rec, prev_node = None, -1
    for i in range(n):
        r = ordered[i]
        node = g.node_id(r.muni_key)
        if prev_rec is not None and node != prev_node and r.estado_n == prev_rec.estado_n \
                and r.cp_int - prev_rec.cp_int <= max_gap:
            g.add_edge(prev_node, node, weight(prev_node, node))
        prev_rec, prev_node = r, node

    # Regla 1: zona postal (mismo estado + mismos 3 primeros dígitos) -> clique
    i = 0
    while i < n:
        zone, state = ordered[i].cp[:3], ordered[i].estado_n
        members = DynamicArray()                     # nodos distintos de la zona
        j = i
        while j < n and ordered[j].cp[:3] == zone and ordered[j].estado_n == state:
            node = g.node_id(ordered[j].muni_key)
            seen = False
            for m in range(len(members)):
                if members[m] == node:
                    seen = True
                    break
            if not seen:
                members.append(node)
            j += 1
        for a in range(len(members)):
            for b in range(a + 1, len(members)):
                g.add_edge(members[a], members[b], weight(members[a], members[b]))
        i = j
    return g

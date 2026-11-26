"""Montículo binario mínimo de diseño propio + consulta Top-K."""
from .linear import DynamicArray


class MinHeap:
    __slots__ = ("_a",)

    def __init__(self):
        self._a = DynamicArray()

    def __len__(self):
        return len(self._a)

    def push(self, item):
        a = self._a
        a.append(item)
        i = len(a) - 1
        while i > 0:
            p = (i - 1) // 2
            if a[i] < a[p]:
                a[i], a[p] = a[p], a[i]
                i = p
            else:
                break

    def peek(self):
        return self._a[0]

    def pop(self):
        a = self._a
        top = a[0]
        last = a.pop()
        if len(a) > 0:
            a[0] = last
            self._sift_down(0)
        return top

    def replace_root(self, item):
        self._a[0] = item
        self._sift_down(0)

    def _sift_down(self, i):
        a = self._a
        n = len(a)
        while True:
            l = 2 * i + 1
            r = l + 1
            m = i
            if l < n and a[l] < a[m]:
                m = l
            if r < n and a[r] < a[m]:
                m = r
            if m == i:
                break
            a[i], a[m] = a[m], a[i]
            i = m


def top_k(items, k, key=None):
    """K mayores elementos, de mayor a menor, en O(n log k) con un min-heap de tamaño k.

    Empates: gana el elemento que apareció primero (entrada = (clave, -posición, elemento);
    como la posición es única, nunca se comparan los elementos entre sí).
    """
    if k <= 0:
        return []
    heap = MinHeap()
    idx = 0
    for x in items:
        entry = ((key(x) if key else x), -idx, x)
        idx += 1
        if len(heap) < k:
            heap.push(entry)
        elif heap.peek() < entry:
            heap.replace_root(entry)
    out = []
    while len(heap):
        out.append(heap.pop()[2])
    return out[::-1]

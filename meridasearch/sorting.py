"""Módulo B: tres algoritmos de ordenamiento de familias distintas.

  * insertion_sort : cuadrático        O(n²)      estable
  * merge_sort     : divide y vencerás O(n log n) estable
  * heap_sort      : basado en heap    O(n log n) in-place

Multi-clave: ``key`` devuelve una tupla, p. ej. (estado, municipio, colonia).
Cada elemento se "decora" como (clave, posición, elemento); la posición única rompe
empates, así los tres algoritmos producen EXACTAMENTE la misma salida (estable).
Los buffers son bloques de tamaño fijo ([None]*n), nunca listas dinámicas.
"""
from .linear import DynamicArray


def _decorate(items, key):
    n = len(items)
    a = [None] * n
    for i in range(n):
        x = items[i]
        a[i] = ((key(x) if key else x), i, x)
    return a, n


def _finish(a, n):
    out = [None] * n
    for i in range(n):
        out[i] = a[i][2]
    return DynamicArray.from_block(out, n)


def insertion_sort(items, key=None):
    a, n = _decorate(items, key)
    for i in range(1, n):
        cur = a[i]
        j = i - 1
        while j >= 0 and a[j] > cur:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = cur
    return _finish(a, n)


def _msort(a, aux, lo, hi):
    if hi - lo < 2:
        return
    mid = (lo + hi) // 2
    _msort(a, aux, lo, mid)
    _msort(a, aux, mid, hi)
    if a[mid - 1] <= a[mid]:        # ya ordenado: nos ahorramos la mezcla
        return
    i, j, k = lo, mid, lo
    while i < mid and j < hi:
        if a[j] < a[i]:
            aux[k] = a[j]
            j += 1
        else:
            aux[k] = a[i]
            i += 1
        k += 1
    while i < mid:
        aux[k] = a[i]
        i += 1
        k += 1
    while j < hi:
        aux[k] = a[j]
        j += 1
        k += 1
    for t in range(lo, hi):
        a[t] = aux[t]


def merge_sort(items, key=None):
    a, n = _decorate(items, key)
    _msort(a, [None] * n, 0, n)
    return _finish(a, n)


def _sift_down_max(a, i, n):
    item = a[i]
    while True:
        l = 2 * i + 1
        if l >= n:
            break
        r = l + 1
        c = r if (r < n and a[r] > a[l]) else l
        if a[c] > item:
            a[i] = a[c]
            i = c
        else:
            break
    a[i] = item


def heap_sort(items, key=None):
    a, n = _decorate(items, key)
    for i in range(n // 2 - 1, -1, -1):          # construir max-heap en O(n)
        _sift_down_max(a, i, n)
    for end in range(n - 1, 0, -1):               # extraer el máximo n veces
        a[0], a[end] = a[end], a[0]
        _sift_down_max(a, 0, end)
    return _finish(a, n)


ALGORITHMS = {"insercion": insertion_sort, "merge": merge_sort, "heap": heap_sort}

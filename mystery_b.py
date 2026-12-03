"""Mystery Set B: cargar, explorar, ordenar y buscar.

Los algoritmos son una copia de meridasearch/sorting.py (commit 263e41b).
El unico cambio es un contador de comparaciones. El modulo original no se toca.

Uso (desde la raiz del repo):
    python mystery_b.py
    python mystery_b.py data/mystery_set_b.csv
    python mystery_b.py ruta\\al\\archivo.csv
"""
import csv
import sys
import time
from collections import Counter


# ---------------------------------------------------------------------------
# Carga: exactamente la pista de las instrucciones
# ---------------------------------------------------------------------------
def load_values(path):
    with open(path, newline="") as f:
        return [int(row["value"]) for row in csv.DictReader(f)]


# ---------------------------------------------------------------------------
# Exploracion de los datos (antes de ordenar)
# ---------------------------------------------------------------------------
def contar_inversiones(values):
    """Cuantas parejas (i < j) tienen values[i] > values[j]. O(n^2), n=5000."""
    inv = 0
    n = len(values)
    for i in range(n):
        vi = values[i]
        for j in range(i + 1, n):
            if values[j] < vi:
                inv += 1
    return inv


def explorar(values):
    n = len(values)
    freq = Counter(values)
    s = sorted(values)
    ya_ordenado = values == s
    al_reves = values == sorted(values, reverse=True)
    iguales_al_ordenado = sum(1 for a, b in zip(values, s) if a == b)
    inv = contar_inversiones(values)
    max_inv = n * (n - 1) // 2
    corridas = 1
    for i in range(1, n):
        if values[i] < values[i - 1]:
            corridas += 1
    return {
        "n": n,
        "min": min(values),
        "max": max(values),
        "distintos": len(freq),
        "frecuencias": dict(sorted(freq.items())),
        "ya_ordenado": ya_ordenado,
        "al_reves": al_reves,
        "posiciones_iguales_al_ordenado": iguales_al_ordenado,
        "inversiones": inv,
        "max_inversiones": max_inv,
        "ratio_inversiones": inv / max_inv if max_inv else 0,
        "corridas_crecientes": corridas,
    }


# ---------------------------------------------------------------------------
# Ordenamientos con contador (copia de sorting.py, commit 263e41b)
# Cada comparacion entre elementos decorados (clave, posicion, valor) suma 1.
# ---------------------------------------------------------------------------
def _decorar(items):
    n = len(items)
    a = [None] * n
    for i in range(n):
        x = items[i]
        a[i] = (x, i, x)
    return a, n


def _terminar(a, n):
    return [a[i][2] for i in range(n)]


def insertion_sort_contado(items):
    comparaciones = [0]
    a, n = _decorar(items)
    for i in range(1, n):
        cur = a[i]
        j = i - 1
        while j >= 0:
            comparaciones[0] += 1
            if not (a[j] > cur):
                break
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = cur
    return _terminar(a, n), comparaciones[0]


def merge_sort_contado(items):
    comparaciones = [0]
    a, n = _decorar(items)
    aux = [None] * n

    def _msort(lo, hi):
        if hi - lo < 2:
            return
        mid = (lo + hi) // 2
        _msort(lo, mid)
        _msort(mid, hi)
        comparaciones[0] += 1
        if a[mid - 1] <= a[mid]:  # ya ordenado: nos ahorramos la mezcla
            return
        i, j, k = lo, mid, lo
        while i < mid and j < hi:
            comparaciones[0] += 1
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

    _msort(0, n)
    return _terminar(a, n), comparaciones[0]


def heap_sort_contado(items):
    comparaciones = [0]
    a, n = _decorar(items)

    def _sift_down_max(i, limite):
        item = a[i]
        while True:
            l = 2 * i + 1
            if l >= limite:
                break
            r = l + 1
            if r < limite:
                comparaciones[0] += 1
                c = r if a[r] > a[l] else l
            else:
                c = l
            comparaciones[0] += 1
            if a[c] > item:
                a[i] = a[c]
                i = c
            else:
                break
        a[i] = item

    for i in range(n // 2 - 1, -1, -1):
        _sift_down_max(i, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        _sift_down_max(0, end)
    return _terminar(a, n), comparaciones[0]


ALGORITMOS = (
    ("insertion_sort", insertion_sort_contado),
    ("merge_sort", merge_sort_contado),
    ("heap_sort", heap_sort_contado),  # extra, de la misma familia O(n log n)
)


def mediana(nums):
    s = sorted(nums)
    m = len(s) // 2
    if len(s) % 2 == 1:
        return s[m]
    return (s[m - 1] + s[m]) / 2


def medir(fn, values, repeticiones=5):
    """Devuelve (lista ordenada, comparaciones, mediana de tiempo en ms)."""
    ordenado, comps = fn(list(values))
    tiempos = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        fn(list(values))
        tiempos.append((time.perf_counter() - t0) * 1000.0)
    return ordenado, comps, mediana(tiempos)


# ---------------------------------------------------------------------------
# Busqueda binaria en la lista YA ORDENADA (indice desde 0)
# ---------------------------------------------------------------------------
def lower_bound(a, x):
    """Primera posicion donde a[i] >= x."""
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def upper_bound(a, x):
    """Primera posicion donde a[i] > x."""
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def buscar(a, x):
    """Regresa (primera posicion, cuantas veces aparece) o ("not found", 0)."""
    lo = lower_bound(a, x)
    if lo == len(a) or a[lo] != x:
        return "not found", 0
    return lo, upper_bound(a, x) - lo


def buscar_fuerza_bruta(a, x):
    primera = None
    cuenta = 0
    for i, v in enumerate(a):
        if v == x:
            if primera is None:
                primera = i
            cuenta += 1
    if primera is None:
        return "not found", 0
    return primera, cuenta


def imprimir_busqueda(nombre, pos, cuenta):
    if pos == "not found":
        print(f"  {nombre}: not found")
    else:
        print(f"  {nombre}: primera posicion = {pos}, aparece {cuenta} veces")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "data/mystery_set_b.csv"
    print(f"Archivo: {path}")
    values = load_values(path)

    info = explorar(values)
    print()
    print("=== Exploracion (antes de ordenar) ===")
    print(f"  n = {info['n']}")
    print(f"  min = {info['min']}, max = {info['max']}")
    print(f"  valores distintos = {info['distintos']}")
    print("  frecuencias:")
    for k, v in info["frecuencias"].items():
        print(f"    {k}: {v}")
    print(f"  ya ordenado? {info['ya_ordenado']}")
    print(f"  orden inverso? {info['al_reves']}")
    print(f"  posiciones ya iguales al arreglo ordenado = {info['posiciones_iguales_al_ordenado']}")
    print(f"  inversiones = {info['inversiones']} de {info['max_inversiones']}"
          f" ({info['ratio_inversiones'] * 100:.2f} %)")
    print(f"  corridas crecientes = {info['corridas_crecientes']}")
    print()
    print("  Expectativa: el arreglo no esta casi ordenado (casi 44 % de")
    print("  inversiones, como si fuera aleatorio). Insertion sort es O(n^2) y")
    print("  deberia ser el mas lento y con mas comparaciones. Merge sort y")
    print("  heap sort son O(n log n); esperamos que merge sort gane, porque")
    print("  hace menos comparaciones y es estable. Hay muchos duplicados,")
    print("  pero el atajo de merge sort (saltar la mezcla si las mitades ya")
    print("  quedan en orden) casi no ayuda en un arreglo tan desordenado.")
    print()

    referencia = sorted(values)
    resultados = []
    print("=== Ordenamiento (mediana de 5 corridas) ===")
    print(f"  {'algoritmo':<18} {'tiempo (ms)':>12} {'comparaciones':>16}  correcto")
    for nombre, fn in ALGORITMOS:
        ordenado, comps, ms = medir(fn, values, repeticiones=5)
        ok = ordenado == referencia
        if not ok:
            raise SystemExit(f"ERROR: {nombre} no coincide con sorted(values)")
        print(f"  {nombre:<18} {ms:12.3f} {comps:16d}  si")
        resultados.append((nombre, ms, comps))
    print()

    # Comprobacion opcional con el modulo original de MéridaSearch
    try:
        from meridasearch.sorting import insertion_sort, merge_sort, heap_sort
        for nombre, fn in (
            ("insertion_sort", insertion_sort),
            ("merge_sort", merge_sort),
            ("heap_sort", heap_sort),
        ):
            got = fn(list(values)).to_list()
            if got != referencia:
                raise SystemExit(f"ERROR: meridasearch.sorting.{nombre} no coincide")
        print("  Comprobado tambien con meridasearch.sorting (to_list()): OK")
    except ImportError:
        print("  (No se pudo importar meridasearch.sorting; se omite esa comprobacion)")
    print()

    # Usamos la salida de merge_sort para buscar (los tres dan lo mismo)
    ordenado, _, _ = medir(merge_sort_contado, values, repeticiones=1)
    print("=== Busqueda en la lista ordenada (indice desde 0) ===")
    for objetivo in (60, 35):
        pos, cuenta = buscar(ordenado, objetivo)
        pos_b, cuenta_b = buscar_fuerza_bruta(ordenado, objetivo)
        if (pos, cuenta) != (pos_b, cuenta_b):
            raise SystemExit(f"ERROR: busqueda binaria y fuerza bruta no coinciden para {objetivo}")
        imprimir_busqueda(str(objetivo), pos, cuenta)
    print()

    mejor = min(resultados, key=lambda r: r[1])
    print("=== Como afectaron los datos a la solucion ===")
    print(f"  El mas rapido fue {mejor[0]} ({mejor[1]:.3f} ms).")
    print("  Con n=5000 y el arreglo casi aleatorio, insertion sort hace")
    print("  millones de comparaciones (cerca de una por inversion, mas las")
    print("  que cortan el ciclo). Merge sort se queda en el orden de")
    print("  n log2(n) ~ 61,600 comparaciones. El valor 35 no aparece: todos")
    print("  los numeros son 10, 20, ..., 80. El 60 si esta, y como hay")
    print("  muchos duplicados, una busqueda binaria de limite inferior y")
    print("  superior da la primera posicion y el conteo en O(log n),")
    print("  sin recorrer las 5000 filas.")
    print()
    print("  Cambio en el codigo: solo la carga (csv.DictReader, como en la")
    print("  pista) y un contador de comparaciones en una copia de los")
    print("  algoritmos. No se modifico meridasearch/sorting.py.")


if __name__ == "__main__":
    main()

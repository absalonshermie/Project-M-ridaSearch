#!/usr/bin/env python3
"""Benchmark: fuerza bruta vs. índices, ordenamientos, BST vs AVL y grafo.

  python benchmarks/run_benchmarks.py --datos data/CPdescarga.txt
  python benchmarks/run_benchmarks.py --sintetico 150000 --memoria

Experimentos: construcción, cp_exacto, rango_300, autocompletar, fuzzy_d1, top10_cp,
ordenamiento, grafo, memoria, amortizacion (cuántas consultas pagan el índice),
topk_k (heap vs ordenar todo, variando k), colisiones_* (doble hashing vs lineal vs cuadrático),
fuzzy_recall_* (Damerau vs Levenshtein) y arbol_* (BST vs AVL).

Escribe results/benchmark.csv (+ PNG por experimento si hay matplotlib).
"""
import argparse
import csv
import os
import random
import sys
import tracemalloc
from time import perf_counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from meridasearch import MeridaSearch, brute, load_catalog, sample  # noqa: E402
from meridasearch.hashtable import HashTable  # noqa: E402
from meridasearch.heap import top_k as heap_top_k  # noqa: E402
from meridasearch.records import make_key  # noqa: E402
from meridasearch.sorting import heap_sort, insertion_sort, merge_sort  # noqa: E402
from meridasearch.synthetic import write_catalog  # noqa: E402
from meridasearch.trees import AVLTree, BST  # noqa: E402

ROWS = []


def add(exp, n, method, value, unit, note=""):
    ROWS.append((exp, n, method, round(value, 6), unit, note))
    print("  %-14s n=%-7d %-34s %12.4f %s %s" % (exp, n, method, value, unit, note), flush=True)


def ms_per_query(fn, queries):
    t = perf_counter()
    for q in queries:
        fn(q)
    return (perf_counter() - t) / len(queries) * 1000


def secs(fn):
    t = perf_counter()
    r = fn()
    return perf_counter() - t, r


def bench_queries(sub, n, rnd, a):
    rows = sub.to_list()
    eng = MeridaSearch(sub, "avl")
    for k, v in eng.build_times.items():
        add("construccion", n, k, v, "s")
    res = {}

    cps = [rows[rnd.randrange(n)].cp for _ in range(40)]
    b = ms_per_query(lambda c: brute.by_cp(rows, c), cps[:10])
    i = ms_per_query(eng.by_cp, cps * 25)
    add("cp_exacto", n, "fuerza bruta (scan)", b, "ms/consulta")
    add("cp_exacto", n, "tabla hash propia", i, "ms/consulta")
    res["cp"] = (b, i)

    los = [rows[rnd.randrange(n)].cp_int for _ in range(40)]
    b = ms_per_query(lambda lo: brute.range_cp(rows, lo, lo + 299), los[:10])
    i = ms_per_query(lambda lo: eng.range_cp(lo, lo + 299), los * 5)
    add("rango_300", n, "fuerza bruta (scan)", b, "ms/consulta")
    add("rango_300", n, "AVL propio", i, "ms/consulta")
    res["rango"] = (b, i)

    prefs = [rows[rnd.randrange(n)].norm[:3] for _ in range(40)]
    b = ms_per_query(lambda p: brute.autocomplete(rows, p, 10), prefs[:10])
    i = ms_per_query(lambda p: eng.autocomplete(p, 10), prefs * 25)
    add("autocompletar", n, "fuerza bruta (scan)", b, "ms/consulta")
    add("autocompletar", n, "trie propio", i, "ms/consulta")
    res["auto"] = (b, i)

    terms = []
    for _ in range(a.fuzzy_queries):
        w = rows[rnd.randrange(n)].norm
        j = rnd.randrange(len(w))
        terms.append(w[:j] + "x" + w[j + 1:])
    b = ms_per_query(lambda t: brute.fuzzy(rows, t, 1), terms)
    i = ms_per_query(lambda t: eng.fuzzy(t, 1), terms * 5)
    add("fuzzy_d1", n, "fuerza bruta (Damerau x fila)", b, "ms/consulta")
    add("fuzzy_d1", n, "trie podado (Damerau)", i, "ms/consulta")
    add("fuzzy_d1", n, "trie podado (Levenshtein)", ms_per_query(lambda t: eng.fuzzy(t, 1, transpositions=False), terms * 5), "ms/consulta")
    res["fuzzy"] = (b, i)

    add("top10_cp", n, "fuerza bruta (dict + sorted)", ms_per_query(lambda _: brute.top_k_cp(rows, 10), range(3)), "ms/consulta")
    add("top10_cp", n, "heap propio (sobre índice)", ms_per_query(lambda _: eng.top_k(10, "cp"), range(3)), "ms/consulta")
    return eng, rows, res


AMORT = [("CP exacto (hash)", "cp", "hash"), ("Rango (AVL)", "rango", "arbol_avl"),
         ("Autocompletar (trie)", "auto", "trie"), ("Búsqueda difusa (trie)", "fuzzy", "trie")]


def bench_amortization(eng, n, res):
    """Consultas necesarias para que el índice recupere su costo de construcción:
       construcción / (tiempo fuerza bruta - tiempo índice) por consulta."""
    for name, q, build in AMORT:
        brute_ms, idx_ms = res[q]
        gain = (brute_ms - idx_ms) / 1000
        cost = eng.build_times[build]
        if gain <= 0:
            print("  amortizacion   n=%-7d %-34s el índice no ahorra tiempo (no se recupera)" % (n, name))
            continue
        add("amortizacion", n, name, cost / gain, "consultas", "construir=%.3fs, ahorro/consulta=%.4fms" % (cost, gain * 1000))


def bench_topk(eng, n, a):
    """Top-K justo: heap O(u log k) vs ordenar TODO con nuestro merge sort y cortar O(u log u),
       variando k. (u = CP distintos.) Se verifica que ambos den el mismo resultado."""
    items = [(cp, len(rows)) for cp, rows in eng.cp_index.items()]
    u = len(items)
    key = lambda it: (-it[1], int(it[0]))
    hkey = lambda it: (it[1], -int(it[0]))
    for k in (10, 100, 1000, 10000):
        if k > u:
            break
        t_heap, r_heap = secs(lambda: heap_top_k(items, k, key=hkey))
        t_ms, r_ms = secs(lambda: merge_sort(items, key=key).to_list()[:k])
        t_py, r_py = secs(lambda: sorted(items, key=key)[:k])
        assert r_heap == r_ms == r_py, "Top-K: los métodos no coinciden"
        add("topk_k", k, "heap propio O(u log k)", t_heap * 1000, "ms", "u=%d CP distintos" % u)
        add("topk_k", k, "merge sort propio + cortar O(u log u)", t_ms * 1000, "ms")
        add("topk_k", k, "sorted() de Python + cortar (C)", t_py * 1000, "ms")
    return items


def bench_topk_memory(items):
    k = 10
    key = lambda it: (-it[1], int(it[0]))
    hkey = lambda it: (it[1], -int(it[0]))
    for name, fn in (("heap propio (k=10)", lambda: heap_top_k(items, k, key=hkey)),
                     ("merge sort propio + cortar", lambda: merge_sort(items, key=key).to_list()[:k])):
        tracemalloc.start()
        fn()
        peak = tracemalloc.get_traced_memory()[1] / 1e6
        tracemalloc.stop()
        add("topk_memoria", len(items), name, peak, "MB", "memoria pico extra del paso de selección")


def bench_collisions(rnd):
    """Doble hashing (elegido) vs sondeo lineal vs cuadrático, mismas llaves y misma tabla,
       variando el factor de carga. Métrica: sondeos extra por búsqueda."""
    cap = 65536
    modes = (("double", "doble hashing (elegida)"), ("linear", "sondeo lineal"), ("quadratic", "sondeo cuadrático"))
    for alpha in (30, 50, 60, 70, 80, 90):
        m = cap * alpha // 100
        keys = ["%08d" % k for k in rnd.sample(range(10 ** 8), m)]
        hits = rnd.sample(keys, 3000)
        misses = ["%08d" % k for k in rnd.sample(range(10 ** 8, 2 * 10 ** 8), 3000)]
        for mode, label in modes:
            t = HashTable(cap, probing=mode, max_load=0.95)
            for k in keys:
                t.put(k, 1)
            add("colisiones_exito", alpha, label, sum(t.probe_count(k) for k in hits) / len(hits), "sondeos extra")
            add("colisiones_fallo", alpha, label, sum(t.probe_count(k) for k in misses) / len(misses), "sondeos extra")
            add("colisiones_max_insercion", alpha, label, t.max_probe, "sondeos extra")


def bench_fuzzy_recall(eng, rows, n, rnd):
    """Qué tan seguido se recupera la palabra correcta con 1 error de dedo (distancia 1)."""
    words = sorted({r.norm for r in rows if len(r.norm) >= 5})
    sample_w = rnd.sample(words, min(300, len(words)))
    trans, subs = [], []
    for w in sample_w:
        idx = [i for i in range(len(w) - 1) if w[i] != w[i + 1] and w[i] != " " and w[i + 1] != " "]
        if idx:
            i = rnd.choice(idx)
            trans.append((w, w[:i] + w[i + 1] + w[i] + w[i + 2:]))
        j = rnd.randrange(len(w))
        if w[j] != "x":
            subs.append((w, w[:j] + "x" + w[j + 1:]))
    for exp, cases in (("fuzzy_recall_transposicion", trans), ("fuzzy_recall_sustitucion", subs)):
        for label, flag in (("Levenshtein", False), ("Damerau (elegida)", True)):
            ok = sum(1 for w, typo in cases if any(x == w for x, _, _ in eng.fuzzy(typo, 1, transpositions=flag)))
            add(exp, n, label, 100.0 * ok / len(cases), "% recuperado", "%d casos" % len(cases))


def bench_sorting(sub, rows, n, a):
    key = make_key(("estado", "municipio", "asenta"))
    add("ordenamiento", n, "sorted() de Python (referencia)", secs(lambda: sorted(rows, key=key))[0], "s")
    add("ordenamiento", n, "merge sort propio", secs(lambda: merge_sort(sub, key=key))[0], "s")
    add("ordenamiento", n, "heap sort propio", secs(lambda: heap_sort(sub, key=key))[0], "s")
    if n <= a.max_cuadratico:
        add("ordenamiento", n, "insertion sort propio (O(n^2))", secs(lambda: insertion_sort(sub, key=key))[0], "s")
    else:
        print("  ordenamiento   n=%-7d insertion sort OMITIDO (n > --max-cuadratico=%d)" % (n, a.max_cuadratico))


def bench_graph(eng, n, rnd):
    t, g = secs(eng.build_graph)
    add("grafo", n, "construccion", t, "s", "%d nodos, %d aristas" % (len(g), g.edges))
    nodes = [rnd.randrange(len(g)) for _ in range(40)]
    for h in (2, 4):
        add("grafo", n, "BFS %d saltos" % h, ms_per_query(lambda u: g.bfs(u, h), nodes), "ms/consulta")
    pairs = list(zip(nodes[:20], nodes[20:]))
    add("grafo", n, "Dijkstra", ms_per_query(lambda p: g.shortest_path(*p), pairs), "ms/consulta")


def bench_trees(rows, rnd, a):
    uniq = sorted({r.cp_int for r in rows})
    for m in (1000, 2500, 5000, 10000):
        if m > len(uniq):
            break
        keys = [uniq[i * len(uniq) // m] for i in range(m)]
        shuffled = keys[:]
        rnd.shuffle(shuffled)
        cases = [("BST, entrada ORDENADA", BST, keys), ("AVL, entrada ORDENADA", AVLTree, keys),
                 ("BST, entrada aleatoria", BST, shuffled), ("AVL, entrada aleatoria", AVLTree, shuffled)]
        for name, cls, ks in cases:
            if cls is BST and ks is keys and m > a.max_degenerado:
                print("  arbol          n=%-7d %s OMITIDO (m > --max-degenerado)" % (m, name))
                continue
            tree = cls()
            t, _ = secs(lambda: [tree.insert(k, i) for i, k in enumerate(ks)])
            add("arbol_construccion", m, name, t, "s")
            add("arbol_altura", m, name, tree.height(), "niveles", "rotaciones=%d" % tree.rotations if cls is AVLTree else "")
            los = [keys[rnd.randrange(m)] for _ in range(100)]
            add("arbol_rango", m, name, ms_per_query(lambda lo: tree.range_query(lo, lo + 300), los), "ms/consulta")


XLABEL = {"topk_k": "k (elementos pedidos)", "colisiones_exito": "factor de carga (%)",
          "colisiones_fallo": "factor de carga (%)", "colisiones_max_insercion": "factor de carga (%)",
          "arbol_altura": "claves distintas", "arbol_rango": "claves distintas",
          "arbol_construccion": "claves distintas"}
LINEAR_X = {"colisiones_exito", "colisiones_fallo", "colisiones_max_insercion"}


def plot(outdir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib no está instalado: se omiten las gráficas (pip install matplotlib).")
        return
    exps = {}
    for exp, n, method, value, unit, _ in ROWS:
        exps.setdefault(exp, {}).setdefault(method, []).append((n, value, unit))
    for exp, methods in exps.items():
        if max(len(v) for v in methods.values()) < 2:
            continue
        fig, ax = plt.subplots(figsize=(7, 4.2))
        for method, pts in methods.items():
            ax.plot([p[0] for p in pts], [max(p[1], 1e-6) for p in pts], marker="o", label=method)
        ax.set_xscale("linear" if exp in LINEAR_X else "log"); ax.set_yscale("log")
        ax.set_xlabel(XLABEL.get(exp, "n (filas)")); ax.set_ylabel(list(methods.values())[0][0][2])
        ax.set_title(exp); ax.grid(True, which="both", alpha=.3); ax.legend(fontsize=7)
        fig.tight_layout(); fig.savefig(os.path.join(outdir, exp + ".png"), dpi=140); plt.close(fig)
    print("Gráficas guardadas en", outdir)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos")
    ap.add_argument("--sintetico", type=int, metavar="N")
    ap.add_argument("--salida", default="results")
    ap.add_argument("--tamanos", default="1000,10000,50000", help="además del conjunto completo")
    ap.add_argument("--max-cuadratico", type=int, default=10000, help="n máximo para insertion sort")
    ap.add_argument("--max-degenerado", type=int, default=10000, help="m máximo para BST con entrada ordenada")
    ap.add_argument("--fuzzy-queries", type=int, default=3)
    ap.add_argument("--memoria", action="store_true", help="mide memoria pico con tracemalloc (más lento)")
    ap.add_argument("--semilla", type=int, default=7)
    a = ap.parse_args()

    path = a.datos
    if a.sintetico:
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "ms_bench_%d.txt" % a.sintetico)
        write_catalog(path, a.sintetico)
        print("OJO: datos SINTÉTICOS; las cifras finales del reporte deben salir del archivo oficial.")
    if not path:
        ap.error("indica --datos RUTA o --sintetico N")
    full, st = load_catalog(path)
    print("Dataset:", len(full), "filas", st.as_dict())
    os.makedirs(a.salida, exist_ok=True)
    rnd = random.Random(a.semilla)
    sizes = sorted({min(int(s), len(full)) for s in a.tamanos.split(",")} | {len(full)})

    for n in sizes:
        print("\n=== n = %d ===" % n)
        sub = sample(full, n)
        eng, rows, res = bench_queries(sub, n, rnd, a)
        bench_amortization(eng, n, res)
        bench_sorting(sub, rows, n, a)
        bench_graph(eng, n, rnd)
        if n == sizes[-1]:
            items = bench_topk(eng, n, a)
            bench_fuzzy_recall(eng, rows, n, rnd)
            if a.memoria:
                bench_topk_memory(items)
        if a.memoria:
            tracemalloc.start()
            MeridaSearch(sub, "avl")
            peak = tracemalloc.get_traced_memory()[1] / 1e6
            tracemalloc.stop()
            add("memoria", n, "pico construyendo hash+AVL+trie", peak, "MB")
    print("\n=== Estrategias de colisión (tabla hash) ===")
    bench_collisions(rnd)
    print("\n=== BST simple vs AVL ===")
    bench_trees(full.to_list(), rnd, a)

    with open(os.path.join(a.salida, "benchmark.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["experimento", "n", "metodo", "valor", "unidad", "nota"])
        w.writerows(ROWS)
    print("\nCSV:", os.path.join(a.salida, "benchmark.csv"))
    plot(a.salida)


if __name__ == "__main__":
    main()

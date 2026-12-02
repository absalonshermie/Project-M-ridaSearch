"""Genera las figuras del reporte EN INGLÉS a partir de benchmark_oficial.csv (mismos datos que
benchmarks/run_benchmarks.py, con títulos y leyendas traducidos). Requiere matplotlib.
    python docs/reporte/generar_figuras.py
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

aqui = os.path.dirname(os.path.abspath(__file__))
EXPS = {"cp_exacto": "Exact CP lookup", "rango_300": "300-CP range query", "autocompletar": "Autocomplete (alphabetical)",
        "fuzzy_d1": "Fuzzy search, d = 1", "colisiones_fallo": "Collisions: probes for a missing key",
        "topk_k": "Top-K by CP vs. k", "arbol_altura": "Tree height", "amortizacion": "Queries needed to pay off each index"}
LABELS = {"fuerza bruta (scan)": "brute force (scan)", "tabla hash propia": "own hash table", "AVL propio": "own AVL",
          "trie propio": "own trie", "fuerza bruta (Damerau x fila)": "brute force (Damerau per row)",
          "trie podado (Damerau)": "pruned trie (Damerau)", "trie podado (Levenshtein)": "pruned trie (Levenshtein)",
          "doble hashing (elegida)": "double hashing (chosen)", "sondeo lineal": "linear probing",
          "sondeo cuadrático": "quadratic probing", "heap propio O(u log k)": "own heap O(u log k)",
          "merge sort propio + cortar O(u log u)": "own merge sort + cut O(u log u)",
          "sorted() de Python + cortar (C)": "Python sorted() + cut (C)",
          "BST, entrada ORDENADA": "BST, sorted input", "AVL, entrada ORDENADA": "AVL, sorted input",
          "BST, entrada aleatoria": "BST, random input", "AVL, entrada aleatoria": "AVL, random input",
          "CP exacto (hash)": "Exact CP (hash)", "Rango (AVL)": "Range (AVL)", "Autocompletar (trie)": "Autocomplete (trie)",
          "Búsqueda difusa (trie)": "Fuzzy search (trie)"}
XLABEL = {"topk_k": "k (items requested)", "colisiones_fallo": "load factor (%)", "arbol_altura": "distinct keys"}
YLABEL = {"ms/consulta": "ms per query", "sondeos extra": "extra probes", "ms": "ms", "niveles": "levels", "consultas": "queries"}
LINEAR_X = {"colisiones_fallo"}
data = {}
for exp, n, method, value, unit, _ in list(csv.reader(open(os.path.join(aqui, "benchmark_oficial.csv"), encoding="utf-8")))[1:]:
    data.setdefault(exp, {}).setdefault(method, []).append((float(n), float(value), unit))
os.makedirs(os.path.join(aqui, "figuras"), exist_ok=True)
for exp, title in EXPS.items():
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for method, pts in data[exp].items():
        ax.plot([p[0] for p in pts], [max(p[1], 1e-6) for p in pts], marker="o", label=LABELS.get(method, method))
    ax.set_xscale("linear" if exp in LINEAR_X else "log"); ax.set_yscale("log")
    ax.set_xlabel(XLABEL.get(exp, "n (rows)")); ax.set_ylabel(YLABEL.get(list(data[exp].values())[0][0][2], ""))
    ax.set_title(title); ax.grid(True, which="both", alpha=.3); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(aqui, "figuras", exp + ".png"), dpi=140); plt.close(fig)
print("figuras escritas")

"""Generates cifras.tex (macros and table rows) from benchmark_oficial.csv so that EVERY number
in the report comes from the run on the official catalog. Usage:
    python docs/reporte/generar_cifras.py [benchmark.csv]  &&  cd docs/reporte && pdflatex main.tex
"""
import csv
import os
import sys

aqui = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(aqui, "benchmark_oficial.csv")
V = {}
NOTAS = {}
for r in list(csv.reader(open(src, encoding="utf-8")))[1:]:
    V[(r[0], r[1], r[2])] = r[3]
    V.setdefault((r[0], r[1], "nota"), r[5])
    NOTAS[(r[0], r[1], r[2])] = r[5]


def f(exp, n, met):
    return float(V[(exp, str(n), met)])


def num(x, d=2):
    s = ("{:,.%df}" % d).format(x)
    return s.replace(",", "\\,") if False else s


def sig(x):
    """Formato con 3 cifras significativas aprox."""
    if x >= 1000:
        return "{:,.0f}".format(x)
    if x >= 100:
        return "{:.0f}".format(x)
    if x >= 10:
        return "{:.1f}".format(x)
    if x >= 1:
        return "{:.2f}".format(x)
    if x >= 0.1:
        return "{:.2f}".format(x)
    if x >= 0.01:
        return "{:.3f}".format(x)
    return "{:.4f}".format(x)


out = []
M = lambda name, val: out.append("\\newcommand{\\%s}{%s}" % (name, val))
sizes = [1000, 10000, 50000, 159591]
Q = [("cp_exacto", "Exact CP (hash)", "fuerza bruta (scan)", "tabla hash propia", "cifraCP"),
     ("rango_300", "300-CP range (AVL)", "fuerza bruta (scan)", "AVL propio", "cifraRango"),
     ("autocompletar", "Autocomplete, alphabetical (trie)", "fuerza bruta (scan)", "trie propio", "cifraAuto"),
     ("fuzzy_d1", "Fuzzy $d=1$ (trie)", "fuerza bruta (Damerau x fila)", "trie podado (Damerau)", "cifraFuzzy"),
     ("top10_cp", "Top-10 by CP (heap)", "fuerza bruta (dict + sorted)", "heap propio (sobre índice)", "cifraTop")]
rows = []
for exp, label, brute, own, mac in Q:
    cells = [label]
    for n in sizes:
        cells.append("%s $\\to$ %s" % (sig(f(exp, n, brute)), sig(f(exp, n, own))))
    sp = f(exp, sizes[-1], brute) / f(exp, sizes[-1], own)
    cells.append("%s$\\times$" % sig(sp))
    M(mac, sig(sp))
    M(mac + "Brute", sig(f(exp, sizes[-1], brute)))
    M(mac + "Own", sig(f(exp, sizes[-1], own)))
    rows.append(" & ".join(cells) + " \\\\")
M("filasTabQuery", "\n".join(rows))

N = sizes[-1]
th, ta, tt = f("construccion", N, "hash"), f("construccion", N, "arbol_avl"), f("construccion", N, "trie")
M("buildHash", sig(th)); M("buildAVL", sig(ta)); M("buildTrie", sig(tt))
M("buildRatio", "%.0f" % (tt / th))
for k, key in (("Hash", "CP exacto (hash)"), ("AVL", "Rango (AVL)"), ("TrieAuto", "Autocompletar (trie)"), ("TrieFuzzy", "Búsqueda difusa (trie)")):
    M("pay" + k, sig(f("amortizacion", N, key)).replace(",", "\\,") if False else ("{:,.0f}".format(f("amortizacion", N, key)) if f("amortizacion", N, key) >= 10 else "%.1f" % f("amortizacion", N, key)))
M("bruteFuzzySeg", "%.0f" % (f("fuzzy_d1", N, "fuerza bruta (Damerau x fila)") / 1000))
for n, nm in zip(sizes, ("A", "B", "C", "D")):
    M("mem" + nm, "%.1f" % f("memoria", n, "pico construyendo hash+AVL+trie"))

rows = []
for n in sizes:
    ins = V.get(("ordenamiento", str(n), "insertion sort propio (O(n^2))"))
    rows.append("%s & %s & %s & %s & %s \\\\" % ("{:,}".format(n), sig(f("ordenamiento", n, "sorted() de Python (referencia)")),
                sig(f("ordenamiento", n, "merge sort propio")), sig(f("ordenamiento", n, "heap sort propio")),
                sig(float(ins)) if ins else "---"))
M("filasTabSort", "\n".join(rows))
M("insA", sig(f("ordenamiento", 1000, "insertion sort propio (O(n^2))")))
M("insB", sig(f("ordenamiento", 10000, "insertion sort propio (O(n^2))")))
M("insRatio", "%.0f" % (f("ordenamiento", 10000, "insertion sort propio (O(n^2))") / f("ordenamiento", 1000, "insertion sort propio (O(n^2))")))
S = f("ordenamiento", N, "sorted() de Python (referencia)")
M("mergeVsSorted", "%.1f" % (f("ordenamiento", N, "merge sort propio") / S))
M("heapVsSorted", "%.1f" % (f("ordenamiento", N, "heap sort propio") / S))

NM = {60: "Sesenta", 90: "Noventa"}
for p in (60, 90):
    M("colLin%s" % NM[p], "%.1f" % f("colisiones_fallo", p, "sondeo lineal"))
    M("colDbl%s" % NM[p], "%.2f" % f("colisiones_fallo", p, "doble hashing (elegida)") if p == 60 else "%.1f" % f("colisiones_fallo", p, "doble hashing (elegida)"))
    M("colQua%s" % NM[p], "%.2f" % f("colisiones_fallo", p, "sondeo cuadrático"))
M("colInsLin", "%.0f" % f("colisiones_max_insercion", 90, "sondeo lineal"))
M("colInsDbl", "%.0f" % f("colisiones_max_insercion", 90, "doble hashing (elegida)"))

tk = lambda k, m: f("topk_k", k, m)
M("tkHeapTen", "%.1f" % tk(10, "heap propio O(u log k)"))
M("tkMergeTen", "%.1f" % tk(10, "merge sort propio + cortar O(u log u)"))
M("tkSortedTen", "%.1f" % tk(10, "sorted() de Python + cortar (C)"))
M("tkHeapBig", "%.0f" % tk(10000, "heap propio O(u log k)"))
M("tkMergeBig", "%.0f" % tk(10000, "merge sort propio + cortar O(u log u)"))
M("tkMemMerge", "%.2f" % f("topk_memoria", 31856, "merge sort propio + cortar"))
M("tkU", "{:,}".format(31856))

a = lambda e, m: f(e, 10000, m)
M("bstSortedBuild", "%.2f" % a("arbol_construccion", "BST, entrada ORDENADA"))
M("avlSortedBuild", "%.3f" % a("arbol_construccion", "AVL, entrada ORDENADA"))
M("avlSortedFast", "%.0f" % (a("arbol_construccion", "BST, entrada ORDENADA") / a("arbol_construccion", "AVL, entrada ORDENADA")))
M("avlRot", "{:,}".format(int(NOTAS[("arbol_altura", "10000", "AVL, entrada ORDENADA")].split("=")[1])))
M("bstSortedRange", "%.3f" % a("arbol_rango", "BST, entrada ORDENADA"))
M("avlSortedRange", "%.3f" % a("arbol_rango", "AVL, entrada ORDENADA"))
M("rangeRatio", "%.1f" % (a("arbol_rango", "BST, entrada ORDENADA") / a("arbol_rango", "AVL, entrada ORDENADA")))
M("bstRandBuild", "%.3f" % a("arbol_construccion", "BST, entrada aleatoria"))
M("avlRandBuild", "%.3f" % a("arbol_construccion", "AVL, entrada aleatoria"))
M("bstFaster", "%.1f" % (a("arbol_construccion", "AVL, entrada aleatoria") / a("arbol_construccion", "BST, entrada aleatoria")))
M("bstRandH", "%.0f" % a("arbol_altura", "BST, entrada aleatoria"))
M("avlRandH", "%.0f" % a("arbol_altura", "AVL, entrada aleatoria"))
M("avlSortedH", "%.0f" % a("arbol_altura", "AVL, entrada ORDENADA"))

M("grafoBuild", "%.2f" % f("grafo", N, "construccion"))
nota = NOTAS[("grafo", str(N), "construccion")]
_nodos, _aristas = nota.replace(",", "").split()[0], nota.split()[2]
M("grafoNodos", "{:,}".format(int(_nodos)))
M("grafoAristas", "{:,}".format(int(_aristas)))
M("grafoBFSa", "%.3f" % f("grafo", N, "BFS 2 saltos"))
M("grafoBFSb", "%.3f" % f("grafo", N, "BFS 4 saltos"))
M("grafoDij", "%.2f" % f("grafo", N, "Dijkstra"))

M("recallTransLev", "%.0f" % f("fuzzy_recall_transposicion", N, "Levenshtein"))
M("recallTransDam", "%.0f" % f("fuzzy_recall_transposicion", N, "Damerau (elegida)"))
M("casosTrans", NOTAS[("fuzzy_recall_transposicion", str(N), "Levenshtein")].split()[0])
M("casosSust", NOTAS[("fuzzy_recall_sustitucion", str(N), "Levenshtein")].split()[0])

with open(os.path.join(aqui, "cifras.tex"), "w", encoding="utf-8") as fh:
    fh.write("% GENERADO por generar_cifras.py a partir de benchmark_oficial.csv; no editar a mano.\n")
    fh.write("\n".join(out) + "\n")
print("cifras.tex escrito (%d macros)" % len(out))

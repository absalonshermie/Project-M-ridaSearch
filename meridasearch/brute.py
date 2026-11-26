"""Líneas base de FUERZA BRUTA (usan list/set/dict/sorted de la biblioteca estándar).
Solo sirven para comparar en el benchmark y para validar resultados en las pruebas."""
from .text import damerau_osa, levenshtein, normalize


def by_cp(rows, cp):
    cp = str(cp).zfill(5)
    return [r for r in rows if r.cp == cp]


def range_cp(rows, lo, hi):
    return [r for r in rows if lo <= r.cp_int <= hi]


def autocomplete(rows, prefix, limit=10):
    p = normalize(prefix)
    return sorted({r.norm for r in rows if r.norm.startswith(p)})[:limit]


def fuzzy(rows, term, max_dist=1, transpositions=True):
    t = normalize(term)
    dist = damerau_osa if transpositions else levenshtein
    best = {}
    for r in rows:
        d = dist(r.norm, t)
        if d <= max_dist and (r.norm not in best or d < best[r.norm]):
            best[r.norm] = d
    return sorted((d, w) for w, d in best.items())


def top_k_cp(rows, k):
    counts = {}
    for r in rows:
        counts[r.cp] = counts.get(r.cp, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], int(kv[0])))[:k]


def sort_records(rows, key):
    return sorted(rows, key=key)

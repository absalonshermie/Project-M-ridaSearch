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


def suggest(rows, prefix, limit=10):
    """Autocompletado ordenado: nombres con ese prefijo, más filas primero, luego alfabético."""
    p = normalize(prefix)
    counts = {}
    for r in rows:
        if r.norm.startswith(p):
            counts[r.norm] = counts.get(r.norm, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def fuzzy_words(rows, term, max_dist=1, transpositions=True):
    """Palabras sueltas de los nombres a distancia <= max_dist: [(dist, palabra, nº de filas)]."""
    t = normalize(term)
    dist = damerau_osa if transpositions else levenshtein
    counts = {}
    for r in rows:
        for w in set(r.norm.split(" ")):
            counts[w] = counts.get(w, 0) + 1
    out = []
    for w, c in counts.items():
        d = dist(w, t)
        if d <= max_dist:
            out.append((d, w, c))
    return sorted(out, key=lambda x: (x[0], -x[2], x[1]))


def fuzzy_search(rows, term, max_dist=1, transpositions=True):
    """Equivalente de MeridaSearch.fuzzy_search: nombre entero + palabra suelta."""
    t = normalize(term)
    names = {}
    for r in rows:
        names[r.norm] = names.get(r.norm, 0) + 1
    out = []
    if t and " " not in t:
        out = [(d, -c, w) for d, w, c in fuzzy_words(rows, term, max_dist, transpositions)]
    have = {w for _, _, w in out}
    out += [(d, -names[w], w) for d, w in fuzzy(rows, term, max_dist, transpositions) if w not in have]
    return sorted(out)


def top_k_municipio(rows, k):
    counts = {}
    first = {}
    for i, r in enumerate(rows):
        counts[r.muni_key] = counts.get(r.muni_key, 0) + 1
        first.setdefault(r.muni_key, (i, "%s, %s" % (r.municipio, r.estado)))
    ranked = sorted(counts, key=lambda m: (-counts[m], first[m][0]))[:k]
    return [(first[m][1], counts[m]) for m in ranked]


def top_k_cp(rows, k):
    counts = {}
    for r in rows:
        counts[r.cp] = counts.get(r.cp, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], int(kv[0])))[:k]


def sort_records(rows, key):
    return sorted(rows, key=key)

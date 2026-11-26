"""Utilidades de texto: normalización (sin acentos/mayúsculas) y distancia de edición."""
import unicodedata


def normalize(text):
    """'Peñón de los Baños' -> 'penon de los banos' (búsquedas insensibles a acentos)."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    chars = []
    for ch in decomposed:
        if unicodedata.combining(ch):
            continue
        chars.append(ch if ch.isalnum() else " ")
    return " ".join("".join(chars).split())


def levenshtein(a, b):
    """Distancia de edición clásica (inserción, borrado, sustitución). O(|a|·|b|)."""
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def damerau_osa(a, b):
    """Distancia de edición con TRANSPOSICIÓN de letras adyacentes (variante OSA):
    inserción, borrado, sustitución y transposición cuestan 1. 'merdia' -> 'merida' = 1."""
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev2 = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                v = min(v, prev2[j - 2] + 1)
            cur[j] = v
        prev2, prev = prev, cur
    return prev[-1]

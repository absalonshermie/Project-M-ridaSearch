"""Registros del catálogo de Correos de México y carga robusta del archivo."""
from .hashtable import HashTable
from .linear import DynamicArray
from .text import normalize


class Record:
    __slots__ = ("cp", "cp_int", "asenta", "norm", "tipo", "municipio", "municipio_n",
                 "estado", "estado_n", "ciudad", "zona", "muni_key")

    def __init__(self, cp, asenta, tipo, municipio, estado, ciudad="", zona=""):
        self.cp = cp.zfill(5)
        self.cp_int = int(self.cp)
        self.asenta = asenta
        self.norm = normalize(asenta)
        self.tipo = tipo
        self.municipio = municipio
        self.municipio_n = normalize(municipio)
        self.estado = estado
        self.estado_n = normalize(estado)
        self.ciudad = ciudad
        self.zona = zona
        self.muni_key = self.municipio_n + "|" + self.estado_n

    def __repr__(self):
        return "%s  %s (%s) — %s, %s" % (self.cp, self.asenta, self.tipo, self.municipio, self.estado)


# Claves de ordenamiento multi-campo (texto normalizado => sin sesgo por acentos/mayúsculas)
FIELD_KEYS = {
    "cp": lambda r: r.cp_int,
    "estado": lambda r: r.estado_n,
    "municipio": lambda r: r.municipio_n,
    "asenta": lambda r: r.norm,
    "tipo": lambda r: r.tipo,
}


def make_key(fields):
    getters = []
    for f in fields:
        if f not in FIELD_KEYS:
            raise ValueError("campo desconocido '%s' (usa: %s)" % (f, ", ".join(FIELD_KEYS)))
        getters.append(FIELD_KEYS[f])
    return lambda r: tuple(g(r) for g in getters)


class LoadStats:
    def __init__(self):
        self.rows_read = 0
        self.loaded = 0
        self.skipped = 0
        self.duplicates = 0

    def as_dict(self):
        return {"leidas": self.rows_read, "cargadas": self.loaded,
                "descartadas_sucias": self.skipped, "duplicados_eliminados": self.duplicates}

    def __repr__(self):
        return "LoadStats(%s)" % self.as_dict()


def parse_text(text, limit=None, dedupe=False):
    """Parsea el contenido de CPdescarga.txt (separado por '|', con una línea de aviso
    antes del encabezado). Tolera filas sucias: las cuenta y las descarta."""
    stats = LoadStats()
    out = DynamicArray(capacity=1024)
    seen = HashTable(1024) if dedupe else None
    header = None
    ix = {}
    need = 0
    for line in text.lstrip("\ufeff").splitlines():
        if header is None:
            if line.strip().lower().startswith("d_codigo"):
                header = [c.strip().lower() for c in line.split("|")]
                try:
                    ix = {c: header.index(c) for c in ("d_codigo", "d_asenta", "d_mnpio", "d_estado")}
                except ValueError:
                    raise ValueError("El encabezado no tiene las columnas esperadas: %s" % header)
                for c in ("d_tipo_asenta", "d_ciudad", "d_zona"):
                    ix[c] = header.index(c) if c in header else -1
                need = max(ix["d_codigo"], ix["d_asenta"], ix["d_mnpio"], ix["d_estado"])
            continue
        if not line.strip():
            continue
        stats.rows_read += 1
        parts = line.split("|")
        if len(parts) <= need:
            stats.skipped += 1
            continue
        cp = parts[ix["d_codigo"]].strip()
        asenta = parts[ix["d_asenta"]].strip()
        mun = parts[ix["d_mnpio"]].strip()
        est = parts[ix["d_estado"]].strip()
        if not cp.isdigit() or len(cp) > 5 or not asenta or not mun or not est:
            stats.skipped += 1
            continue

        def opt(name):
            i = ix[name]
            return parts[i].strip() if 0 <= i < len(parts) else ""

        rec = Record(cp, asenta, opt("d_tipo_asenta"), mun, est, opt("d_ciudad"), opt("d_zona"))
        if seen is not None:
            k = rec.cp + "|" + rec.norm + "|" + rec.muni_key
            if k in seen:
                stats.duplicates += 1
                continue
            seen.put(k, True)
        out.append(rec)
        stats.loaded += 1
        if limit is not None and stats.loaded >= limit:
            break
    if header is None:
        raise ValueError("No se encontró la línea de encabezado (d_codigo|d_asenta|...).")
    return out, stats


def load_catalog(path, limit=None, dedupe=False):
    """Carga el catálogo. Devuelve (DynamicArray[Record], LoadStats).
    Detecta UTF-8 y, si falla, usa latin-1 (la codificación habitual del archivo oficial)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return parse_text(text, limit=limit, dedupe=dedupe)


def sample(records, n):
    """Submuestra de n filas con paso uniforme (cubre todo el país, no solo el principio)."""
    total = len(records)
    if n >= total:
        return records
    out = DynamicArray(capacity=max(1, n))
    for i in range(n):
        out.append(records[i * total // n])
    return out

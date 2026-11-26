"""Tabla hash de diseño propio: direccionamiento abierto con DOBLE HASHING.

Estrategia de colisiones (propia, justificable en el reporte):
  * capacidad = potencia de 2  -> índice con máscara de bits (sin módulo);
  * paso del segundo hash siempre IMPAR -> recorre las 2^k casillas (sin ciclos);
  * lápidas (tombstones) para borrado; factor de carga máx. 0.6 (incluye lápidas);
  * hash propio: FNV-1a (cadenas) + finalizador de mezcla de 64 bits (murmur3 fmix64).

Para JUSTIFICAR la elección con datos, la tabla admite otras dos estrategias
(`probing="linear"` y `probing="quadratic"`); el benchmark las compara.
"""

_MASK = (1 << 64) - 1


def hash_key(key):
    if isinstance(key, str):
        h = 0xCBF29CE484222325
        for ch in key:
            h = ((h ^ ord(ch)) * 0x100000001B3) & _MASK
    else:
        h = int(key) & _MASK
    h ^= h >> 33
    h = (h * 0xFF51AFD7ED558CCD) & _MASK
    h ^= h >> 33
    h = (h * 0xC4CEB9FE1A85EC53) & _MASK
    h ^= h >> 33
    return h


class _Marker:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


_EMPTY = _Marker("EMPTY")
_TOMB = _Marker("TOMB")


_MODES = {"double": 0, "linear": 1, "quadratic": 2}


class HashTable:
    def __init__(self, capacity=16, probing="double", max_load=0.6):
        if probing not in _MODES:
            raise ValueError("probing debe ser: %s" % ", ".join(_MODES))
        self.probing = probing
        self._mode = _MODES[probing]
        self.max_load = max_load
        cap = 16
        while cap < capacity:
            cap <<= 1
        self._cap = cap
        self._keys = [_EMPTY] * cap     # bloque fijo de memoria
        self._vals = [None] * cap
        self._size = 0
        self._used = 0                   # ocupadas + lápidas
        self.collisions = 0              # sondeos extra acumulados en inserciones
        self.max_probe = 0

    def __len__(self):
        return self._size

    def _find(self, key):
        """Devuelve (índice, encontrado, sondeos extra)."""
        h = hash_key(key)
        mask = self._cap - 1
        i = h & mask
        step = ((h >> 32) | 1) & mask    # impar => coprimo con 2^k
        first_tomb = -1
        probes = 0
        keys = self._keys
        mode = self._mode
        while True:
            k = keys[i]
            if k is _EMPTY:
                return (first_tomb if first_tomb >= 0 else i), False, probes
            if k is _TOMB:
                if first_tomb < 0:
                    first_tomb = i
            elif k == key:
                return i, True, probes
            if mode == 0:
                i = (i + step) & mask            # doble hashing: paso impar propio de la clave
            elif mode == 1:
                i = (i + 1) & mask               # lineal: casilla siguiente
            else:
                i = (i + probes + 1) & mask      # cuadrático (números triangulares: cubre 2^k)
            probes += 1

    def put(self, key, value):
        i, found, probes = self._find(key)
        if found:
            self._vals[i] = value
            return
        if self._keys[i] is _EMPTY:
            self._used += 1
        self._keys[i] = key
        self._vals[i] = value
        self._size += 1
        self.collisions += probes
        if probes > self.max_probe:
            self.max_probe = probes
        if self._used > self._cap * self.max_load:
            self._resize()

    def get(self, key, default=None):
        i, found, _ = self._find(key)
        return self._vals[i] if found else default

    def probe_count(self, key):
        """Sondeos EXTRA que costaría buscar `key` (éxito o fracaso). Para el benchmark."""
        return self._find(key)[2]

    def __contains__(self, key):
        return self._find(key)[1]

    def remove(self, key):
        i, found, _ = self._find(key)
        if not found:
            return False
        self._keys[i] = _TOMB
        self._vals[i] = None
        self._size -= 1
        return True

    def _resize(self):
        old_k, old_v = self._keys, self._vals
        new_cap = self._cap * 2 if self._size * 10 > self._cap * 3 else self._cap
        self._cap = new_cap
        self._keys = [_EMPTY] * new_cap
        self._vals = [None] * new_cap
        self._size = 0
        self._used = 0
        for j in range(len(old_k)):
            k = old_k[j]
            if k is not _EMPTY and k is not _TOMB:
                i, _, _ = self._find(k)
                self._keys[i] = k
                self._vals[i] = old_v[j]
                self._size += 1
                self._used += 1

    def items(self):
        for i in range(self._cap):
            k = self._keys[i]
            if k is not _EMPTY and k is not _TOMB:
                yield k, self._vals[i]

    def keys(self):
        for k, _ in self.items():
            yield k

    def stats(self):
        return {
            "size": self._size,
            "capacity": self._cap,
            "probing": self.probing,
            "load_factor": round(self._used / self._cap, 3),
            "collisions": self.collisions,
            "max_probe": self.max_probe,
        }

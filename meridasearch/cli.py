"""Consola interactiva (la usamos para la demo en vivo)."""
import shlex
from time import perf_counter

from . import brute
from .history import BatchQueue, History

AYUDA = """Consultas (se guardan en el historial):
  cp 97000                    búsqueda exacta por código postal      [tabla hash]
  rango 97000 97299           todos los CP en un rango               [AVL/BST]
  auto "cent" [n]             autocompletado de colonias, las más frecuentes primero  [trie + heap]
  fuzzy "merdia" [dist] [lev] búsqueda difusa por nombre entero Y por palabra; por defecto Damerau
                              (cuenta transposiciones), 'lev' = Levenshtein clásico  [trie + edición]
  top [k] [municipio|cp]      Top-K con más asentamientos (de todo el país)          [heap]
  (auto, fuzzy y top aceptan al final:  en Yucatán   para limitar a un estado o municipio)
  orden merge|heap|insercion [n]   ordena por estado>municipio>colonia y muestra n filas
  alcance "Mérida, Yucatán" 2 municipios alcanzables en N saltos     [BFS]
  ruta "Mérida, Yucatán" "Valladolid, Yucatán"   camino más corto     [Dijkstra]
Control:
  undo | redo | historial
  lote add <consulta> | lote list | lote run | lote clear
  comparar cp 97000 | comparar rango 97000 97299 | comparar auto cent | comparar fuzzy chuburna
  stats | ayuda | salir"""


def _fmt(r):
    return "  %s  %s (%s) — %s, %s" % (r.cp, r.asenta, r.tipo, r.municipio, r.estado)


def _split_place(args):
    """Separa el filtro opcional 'en <lugar>' del final de los argumentos."""
    low = [x.lower() for x in args]
    if "en" in low:
        i = low.index("en")
        if i + 1 >= len(args):
            raise ValueError("uso: ... en <estado o municipio>")
        return args[:i], " ".join(args[i + 1:])
    return args, None


def _show(recs, limit=10):
    lines = [_fmt(r) for r in recs[:limit]]
    if len(recs) > limit:
        lines.append("  … y %d más" % (len(recs) - limit))
    return lines


class Shell:
    QUERIES = {"cp", "rango", "auto", "fuzzy", "top", "orden", "alcance", "ruta"}

    def __init__(self, engine):
        self.engine = engine
        self.history = History()
        self.batch = BatchQueue()

    # ---------------------------------------------------------------- despacho
    def execute(self, line):
        line = line.strip()
        if not line:
            return []
        try:
            parts = shlex.split(line)
        except ValueError as e:
            return ["Error de sintaxis: %s" % e]
        cmd, args = parts[0].lower(), parts[1:]
        try:
            if cmd in self.QUERIES:
                t = perf_counter()
                lines = self._query(cmd, args)
                lines.append("(%.3f ms)" % ((perf_counter() - t) * 1000))
                self.history.record(line, lines)
                return lines
            control = {"undo": self._undo, "redo": self._redo, "historial": self._hist,
                       "lote": self._lote, "comparar": self._compare, "stats": self._stats,
                       "ayuda": lambda a: AYUDA.split("\n")}
            if cmd in control:
                return control[cmd](args)
            return ["Comando desconocido '%s'. Escribe 'ayuda'." % cmd]
        except (ValueError, KeyError, IndexError) as e:
            msg = e.args[0] if e.args else str(e)
            return ["Error: %s   (escribe 'ayuda' para ver el uso)" % msg]

    # ---------------------------------------------------------------- consultas
    def _query(self, cmd, a):
        e = self.engine
        if cmd == "cp":
            recs = e.by_cp(a[0])
            return ["CP %s: %d asentamiento(s)" % (a[0].zfill(5), len(recs))] + _show(recs)
        if cmd == "rango":
            recs = e.range_cp(a[0], a[1])
            return ["%d asentamientos con CP en [%s, %s]" % (len(recs), a[0], a[1])] + _show(recs)
        if cmd == "auto":
            a, place = _split_place(a)
            n = int(a[1]) if len(a) > 1 else 10
            found = e.suggest(a[0], n, place)
            out = ["%d sugerencia(s) para '%s'%s (más frecuentes primero):"
                   % (len(found), a[0], " en " + place if place else "")]
            for _, recs in found:
                r = e.representative(recs)
                out.append("  %s  (%d, p.ej. CP %s %s, %s)" % (r.asenta, len(recs), r.cp, r.municipio, r.estado))
            return out
        if cmd == "fuzzy":
            a, place = _split_place(a)
            extra = [x.lower() for x in a[1:]]
            lev = "lev" in extra
            nums = [x for x in extra if x.isdigit()]
            dist = int(nums[0]) if nums else 1
            found = e.fuzzy_search(a[0], dist, 15, transpositions=not lev, place=place)
            nodes = e.trie.visited + (e.word_trie.visited if e.trie_words_built else 0)
            out = ["%d coincidencia(s) a distancia <= %d (%s) de '%s'%s (nodos visitados: %d):"
                   % (len(found), dist, "Levenshtein" if lev else "Damerau", a[0],
                      " en " + place if place else "", nodes)]
            for text, d, recs, kind in found:
                r = e.representative(recs)
                what = "palabra '%s'" % text if kind == "palabra" else "nombre '%s'" % r.asenta
                out.append("  d=%d  %s  en %d asentamiento(s), p.ej. %s (CP %s, %s, %s)"
                           % (d, what, len(recs), r.asenta, r.cp, r.municipio, r.estado))
            return out
        if cmd == "top":
            a, place = _split_place(a)
            k = int(a[0]) if a else 10
            by = a[1] if len(a) > 1 else "municipio"
            return ["Top %d por número de asentamientos (%s)%s:" % (k, by, " en " + place if place else "")] + \
                   ["  %2d. %s — %d" % (i, name, c) for i, (name, c) in enumerate(e.top_k(k, by, place), 1)]
        if cmd == "orden":
            alg = a[0] if a else "merge"
            n = int(a[1]) if len(a) > 1 else 10
            if alg == "insercion" and len(e.records) > 20000:
                raise ValueError("insertion sort sobre %d filas es O(n²) y tardaría horas; usa merge o heap"
                                 % len(e.records))
            res = e.sorted_records(alg)
            return ["Ordenado con %s (estado > municipio > colonia). Primeras %d de %d:" % (alg, n, len(res))] + \
                   [_fmt(res[i]) for i in range(min(n, len(res)))]
        if cmd == "alcance":
            found = e.reachable(a[0], a[1])
            out = ["%d municipio(s) alcanzables desde %s en <= %s saltos:" % (len(found), a[0], a[1])]
            out += ["  %d salto(s): %s" % (d, name) for name, d in found[:15]]
            if len(found) > 15:
                out.append("  … y %d más" % (len(found) - 15))
            return out
        if cmd == "ruta":
            res = e.shortest_path(a[0], a[1])
            if res is None:
                return ["No hay camino entre %s y %s en el grafo." % (a[0], a[1])]
            cost, path = res
            return ["Costo total %d, %d municipios:" % (cost, len(path)), "  " + " → ".join(path)]
        raise ValueError("consulta no implementada")

    # ---------------------------------------------------------------- control
    def _undo(self, a):
        if not self.history.can_undo():
            return ["No hay nada que deshacer."]
        cur = self.history.undo()
        if cur is None:
            return ["↩ Deshecho. Volviste al estado inicial (sin consultas)."]
        return ["↩ Deshecho. Consulta vigente: %s" % cur[0]] + cur[1]

    def _redo(self, a):
        if not self.history.can_redo():
            return ["No hay nada que rehacer."]
        cmd, res = self.history.redo()
        return ["↪ Rehecho: %s" % cmd] + res

    def _hist(self, a):
        ents = self.history.entries()
        return ["Historial (%d consultas; redo disponible: %s):" % (len(ents), "sí" if self.history.can_redo() else "no")] + \
               ["  %d. %s" % (i, c) for i, (c, _) in enumerate(ents, 1)]

    def _lote(self, a):
        sub = a[0].lower() if a else "list"
        if sub == "add":
            if len(a) < 2:
                raise ValueError("uso: lote add <consulta>")
            cmd = " ".join(shlex.quote(x) for x in a[1:])
            self.batch.add(cmd)
            return ["En cola (%d pendiente(s)): %s" % (len(self.batch), cmd)]
        if sub == "list":
            return ["Lote pendiente (%d):" % len(self.batch)] + ["  %d. %s" % (i, c) for i, c in enumerate(self.batch.pending(), 1)]
        if sub == "clear":
            while len(self.batch):
                self.batch.next()
            return ["Lote vacío."]
        if sub == "run":
            out = []
            while len(self.batch):
                cmd = self.batch.next()
                out.append("▶ %s" % cmd)
                out += ["  " + l for l in self.execute(cmd)]
            return out or ["El lote está vacío."]
        raise ValueError("subcomando de lote desconocido: %s" % sub)

    def _compare(self, a):
        e, rows = self.engine, self.engine.record_list
        kind, rest = a[0].lower(), a[1:]
        pairs = {
            "cp": (lambda: e.by_cp(rest[0]), lambda: brute.by_cp(rows, rest[0])),
            "rango": (lambda: e.range_cp(rest[0], rest[1]), lambda: brute.range_cp(rows, int(rest[0]), int(rest[1]))),
            "auto": (lambda: e.suggest(rest[0], 10), lambda: brute.suggest(rows, rest[0], 10)),
            "fuzzy": (lambda: e.fuzzy_search(rest[0], 1, None), lambda: brute.fuzzy_search(rows, rest[0], 1)),
        }
        if kind not in pairs:
            raise ValueError("comparar admite: cp, rango, auto, fuzzy")
        fast, slow = pairs[kind]
        t = perf_counter(); fast(); tf = perf_counter() - t
        t = perf_counter(); slow(); ts = perf_counter() - t
        return ["Índice:        %.3f ms" % (tf * 1000), "Fuerza bruta:  %.3f ms" % (ts * 1000),
                "Aceleración:   x%.0f  (sobre %d filas)" % (ts / tf if tf > 0 else float("inf"), len(rows))]

    def _stats(self, a):
        e = self.engine
        out = ["Filas: %d" % len(e.records),
               "Hash: %s" % e.cp_index.stats(),
               "Árbol %s: %d claves distintas, altura %d" % (e.range_index.name, len(e.range_index), e.range_index.height()),
               "Trie: %d palabras, %d nodos" % (len(e.trie), e.trie.nodes),
               "Tiempos de construcción (s): %s" % {k: round(v, 3) for k, v in e.build_times.items()}]
        if e._graph is not None:
            out.append("Grafo: %d municipios, %d aristas" % (len(e._graph), e._graph.edges))
        return out

import argparse
import os
import sys
import tempfile
from time import perf_counter

from . import MeridaSearch, load_catalog
from .cli import AYUDA, Shell
from .synthetic import write_catalog


def main(argv=None):
    ap = argparse.ArgumentParser(prog="meridasearch", description="Motor de búsqueda de códigos postales (MéridaSearch)")
    ap.add_argument("--datos", help="ruta a CPdescarga.txt (catálogo oficial de Correos de México)")
    ap.add_argument("--sintetico", type=int, metavar="N", help="usar N filas sintéticas en lugar del archivo oficial")
    ap.add_argument("--arbol", choices=["avl", "bst"], default="avl")
    ap.add_argument("--limite", type=int, help="cargar solo las primeras N filas")
    ap.add_argument("--sondeo", choices=["double", "linear", "quadratic"], default="double",
                    help="estrategia de colisiones de la tabla hash (por defecto: doble hashing)")
    ap.add_argument("--dedup", action="store_true", help="eliminar duplicados exactos al cargar")
    ap.add_argument("--ejecutar", "-e", action="append", default=[], help="ejecuta una consulta y sale (repetible)")
    a = ap.parse_args(argv)

    path = a.datos
    if a.sintetico:
        path = os.path.join(tempfile.gettempdir(), "meridasearch_sintetico_%d.txt" % a.sintetico)
        write_catalog(path, a.sintetico)
    if not path:
        ap.error("indica --datos RUTA o --sintetico N")

    t = perf_counter()
    records, stats = load_catalog(path, limit=a.limite, dedupe=a.dedup)
    print("Cargadas %d filas en %.2f s  %s" % (len(records), perf_counter() - t, stats.as_dict()))
    t = perf_counter()
    engine = MeridaSearch(records, tree=a.arbol, probing=a.sondeo)
    print("Índices construidos en %.2f s: %s" % (perf_counter() - t, {k: round(v, 2) for k, v in engine.build_times.items()}))
    print("Calentando consultas (trie de palabras, conteos por municipio, grafo)…")
    print("Listo en %.2f s." % engine.warm_up())
    shell = Shell(engine)

    if a.ejecutar:
        for line in a.ejecutar:
            print("> " + line)
            print("\n".join(shell.execute(line)))
        return 0
    print(AYUDA)
    while True:
        try:
            line = input("\nmeridasearch> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line.strip().lower() in ("salir", "exit", "quit"):
            return 0
        print("\n".join(shell.execute(line)))


if __name__ == "__main__":
    sys.exit(main())

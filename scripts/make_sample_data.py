#!/usr/bin/env python3
"""Genera un CPdescarga sintético:  python scripts/make_sample_data.py data/sintetico.txt --filas 150000 [--sucio]"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from meridasearch.synthetic import write_catalog  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("salida")
ap.add_argument("--filas", type=int, default=150000)
ap.add_argument("--semilla", type=int, default=42)
ap.add_argument("--sucio", action="store_true", help="inyecta duplicados, filas rotas y ruido (ronda sorpresa)")
a = ap.parse_args()
print("Filas escritas:", write_catalog(a.salida, a.filas, a.semilla, a.sucio))

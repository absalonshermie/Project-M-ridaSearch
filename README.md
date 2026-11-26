# MéridaSearch

Motor de búsqueda y análisis sobre el **Catálogo Nacional de Códigos Postales de Correos de México**
(~150,000 filas), hecho con **estructuras de datos propias** (solo biblioteca estándar de Python) y medido
contra fuerza bruta. Proyecto para *Yucatán Data Labs*. Entrega 1 (repositorio): 3 de diciembre de 2026.

| Módulo | Qué hace | Dónde está |
|---|---|---|
| **A** Almacenamiento e índices | `DynamicArray` propio · tabla hash (doble hashing) para CP exacto · BST **y AVL** para rangos · trie para autocompletado y búsqueda difusa | `linear.py`, `hashtable.py`, `trees.py`, `trie.py` |
| **B** Ordenamiento y ranking | insertion (cuadrático), merge (divide y vencerás), heap sort; multi-clave estado › municipio › colonia; Top-K con min-heap | `sorting.py`, `heap.py` |
| **C** Grafo | municipios como nodos; BFS "alcanzable en N saltos"; Dijkstra con pesos propios | `graph.py` |
| **D** Historial | pila para undo/redo, cola circular para lote de consultas | `history.py`, `linear.py` |
| **Benchmark** | tiempo (y memoria) con n = 1,000 / 10,000 / 50,000 / completo | `benchmarks/run_benchmarks.py` |
| **Impulsores** (los dos) | AVL con rotaciones + comparación contra BST con entrada ordenada · búsqueda difusa con **Damerau-Levenshtein (transposiciones)** podada por el trie | `trees.py`, `trie.py`, `text.py` |

## Requisitos
Python 3.9+ (probado en 3.12). Sin dependencias para ejecutar el motor ni las pruebas.
`matplotlib` es **opcional**, solo para las gráficas del benchmark (`pip install -r requirements.txt`).

## Inicio rápido
```bash
# 1. Coloca el catálogo oficial (CPdescarga.txt, de Correos de México) en data/
#    y úsalo con --datos. Para ensayar sin él, usa datos sintéticos con --sintetico.
python -m meridasearch --datos data/CPdescarga.txt          # consola interactiva
python -m meridasearch --sintetico 150000                   # lo mismo, con datos de prueba
python -m meridasearch --sintetico 20000 -e "cp 97000" -e "rango 97000 97299" -e 'auto "cen"'

# 2. Pruebas unitarias (62 casos; también corren con pytest)
python -m unittest discover -s tests -t . -v

# 3. Benchmark (escribe results/benchmark.csv y una gráfica PNG por experimento)
python benchmarks/run_benchmarks.py --datos data/CPdescarga.txt --memoria
```
Dentro de la consola escribe `ayuda`. Para la demo en vivo, `comparar cp 97000`, `comparar rango 97000 97299`,
`comparar auto cent` y `comparar fuzzy chuburna` ejecutan índice vs fuerza bruta lado a lado.

Opciones útiles: `--arbol bst` (usa el BST simple), `--sondeo linear|quadratic` (cambia la estrategia de
colisiones del índice hash; por defecto `double`), `--dedup` (elimina duplicados al cargar),
`--limite N` (solo N filas). Generador de datos sucios para ensayar la ronda sorpresa:
`python scripts/make_sample_data.py data/sucio.txt --filas 300000 --sucio`.

## Decisiones de diseño (resumen; el reporte las desarrolla)
* **"Solo stdlib como línea base"**. Ninguna estructura propia usa `dict`, `set`, `heapq`, `bisect` ni `sorted`/`list.sort`;
  esas aparecen solo en `brute.py` (línea base) y en scripts de apoyo. Python no tiene arreglos crudos, así que
  usamos `[None]*n` **únicamente como bloque de memoria de tamaño fijo** (como un arreglo de C) y programamos nosotros el
  crecimiento, los corrimientos y el buffer circular. *Confirmar con el profesor que esta interpretación es válida.*
* **Hash**: direccionamiento abierto con **doble hashing** (capacidad potencia de 2 + paso impar ⇒ visita todas las
  casillas), lápidas para borrado, carga máx. 0.6, hash FNV-1a + mezcla murmur3. Varias colonias comparten CP, así que cada
  clave guarda un arreglo con las filas. La tabla también implementa sondeo **lineal** y **cuadrático**, y el benchmark
  (`colisiones_*`) las compara con las mismas llaves para justificar la elección con datos.
* **Rangos**: AVL por defecto (altura ≤ 1.44·log₂n). El BST simple se conserva para la comparación: con entrada ordenada
  su altura es n (probado en `test_trees.py` y medido en el benchmark). Todos los recorridos son iterativos.
* **Trie** con hijos ordenados (búsqueda binaria) ⇒ el autocompletado sale en orden alfabético sin ordenar. Texto
  normalizado (sin acentos/mayúsculas/puntuación): "peñon" encuentra "Peñón".
* **Fuzzy**: se baja por el trie con una fila de la matriz de edición por nodo y se **poda** el subárbol. Por defecto usa
  **Damerau-Levenshtein (variante OSA)**: la transposición de letras adyacentes cuesta 1 ("merdia" → "merida"). Como la
  transposición mira dos filas atrás, la poda exige `min(fila i) > d` **y** `min(fila i-1) ≥ d` (demostrado en el
  docstring de `trie.py` y validado contra fuerza bruta en `tests/test_mejoras.py`). `lev` en la consola usa Levenshtein clásico.
* **Ordenamientos**: tupla de clave + posición original ⇒ los tres producen exactamente la misma salida (estables).
* **Grafo** (justificación en `graph.py`): nodo = municipio; arista = municipios con registros **consecutivos en el
  catálogo ordenado por CP** (los CP se asignan por zonas contiguas, y el archivo no trae coordenadas); peso = 1 + menor
  diferencia numérica de CP. Se ignoran saltos > 300 CP.
* **Historial**: las consultas son de solo lectura, por lo que undo/redo funciona como "Atrás/Adelante" del navegador;
  una consulta nueva invalida la pila de rehacer.
* **Carga robusta**: detecta UTF-8/latin-1, salta la línea de aviso, rellena CP con ceros (`1000`→`01000`), descarta y
  cuenta filas rotas, y opcionalmente elimina duplicados.

## Experimentos del benchmark (v2)
| Experimento | Qué responde |
|---|---|
| `cp_exacto`, `rango_300`, `autocompletar`, `fuzzy_d1` | índice vs fuerza bruta en 4 tipos de consulta, n = 1k / 10k / 50k / completo |
| `amortizacion` | ¿cuántas consultas hacen falta para que el índice recupere su costo de construcción? (`construir / (t_bruta − t_índice)`) |
| `topk_k`, `topk_memoria` | Top-K justo: heap O(u log k) vs ordenar todo con **nuestro** merge sort y cortar, variando k; memoria pico |
| `colisiones_exito/fallo/max_insercion` | doble hashing vs lineal vs cuadrático según el factor de carga (30–90 %) |
| `fuzzy_recall_*` | con 1 error de dedo, ¿qué % de palabras se recupera a distancia 1? Damerau vs Levenshtein |
| `arbol_*` | BST vs AVL con entrada ordenada y aleatoria |
| `ordenamiento`, `grafo`, `memoria`, `construccion` | los tres sorts vs `sorted()`, BFS/Dijkstra, memoria pico, costo de construir cada índice |

En una corrida de validación con datos **sintéticos** se observó (confírmalo con el archivo oficial): el heap gana a ordenar
todo con k pequeño y usa muchísima menos memoria, pero pierde cuando k se acerca al número de CP distintos; el doble hashing
tiene menos sondeos que lineal y cuadrático en todos los factores de carga (lineal se dispara por encima de 70–80 %); y con
Levenshtein un error de transposición exige distancia 2, mientras que Damerau lo recupera a distancia 1.

## Limitaciones conocidas (honestas)
* **El código se probó con datos sintéticos** que imitan el formato de `CPdescarga.txt`; hay que correrlo y las pruebas
  con el archivo oficial antes de entregar. Las cifras del reporte deben salir de ese archivo, no de datos sintéticos.
* Los ordenamientos propios son 3–7× más lentos que `sorted()` (que está en C). Es esperable: se compara el **crecimiento**
  al subir n, no la constante. En Top-K, el heap casi no gana a la línea base por la misma razón.
* El trie consume bastante memoria (un objeto por nodo); mejora posible: trie comprimido (radix).
* El grafo aproxima la vecindad; municipios vecinos sin CP consecutivos pueden quedar sin arista.
* Fuzzy usa Damerau en su variante **OSA** (no la Damerau-Levenshtein irrestricta: no permite editar una subcadena ya
  transpuesta); solo distancia por palabra completa de colonia, sin ponderar teclado ni fonética.
* Top-K: `sorted()` de Python (en C) sigue siendo más rápido que nuestro heap; la ventaja del heap es asintótica (k pequeño)
  y de memoria, y desaparece cuando k es comparable al número de CP distintos.
* El sondeo cuadrático queda cerca del doble hashing con carga moderada; la ventaja de este último crece con la carga.
* El insertion sort y el BST con entrada ordenada se limitan por defecto a n ≤ 10,000 en el benchmark (O(n²)).

## Para la ronda sorpresa (20 min)
Datos sucios → ya hay `parse_text` robusto y `--dedup`. Duplicados → `--dedup` o consulta por CP devuelve todas las filas.
Tamaño mayor → `--sintetico 1000000`. Nuevo tipo de consulta → agregar un método en `engine.py` y un comando en `cli.py`.
Cada quien debe poder explicar **por qué** el diseño reacciona así (complejidades en `docs/complejidad.md`).

## Qué sigue (otros entregables)
* [ ] Correr todo con el CPdescarga.txt oficial y guardar `results/` (CSV + PNG) → alimenta el **reporte técnico** (≤ 6 págs).
* [ ] **Pitch** (≤ 8 diapositivas, todos hablan; 5 min + 3 min demo + 4 min preguntas).
* [ ] **Defensa individual** (3 min por persona): elige un módulo y practica explicarlo sin mirar el código.
* [ ] **Bitácora de IA**: plantilla en `docs/bitacora_ia.md` (ya incluye la generación inicial y la v2 de este repositorio).

## Estructura
```
meridasearch/   paquete: linear, hashtable, trees, trie, heap, sorting, graph, history, records, engine, cli, brute, synthetic
tests/          62 pruebas unitarias (stdlib unittest)
benchmarks/     run_benchmarks.py
scripts/        make_sample_data.py
docs/           complejidad.md, bitacora_ia.md
data/           coloca aquí CPdescarga.txt (no se versiona)
```

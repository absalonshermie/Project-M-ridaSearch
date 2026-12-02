# Tabla de complejidad

n = filas, u = CP distintos, k = tamaño del resultado, L = longitud del nombre, σ = alfabeto, h = altura, V/E = nodos/aristas.

| Estructura / operación | Promedio | Peor caso | Espacio | Nota |
|---|---|---|---|---|
| DynamicArray `append` | O(1) amortizado | O(n) (al crecer) | O(n) | duplica capacidad |
| DynamicArray `insert(i)` | O(n) | O(n) | | corrimiento |
| Tabla hash `put/get/remove` | O(1) | O(n) | O(capacidad) | doble hashing, carga ≤ 0.6 |
| Construir índice hash | O(n) | | | |
| BST `insert/search` | O(log n) | **O(n)** (entrada ordenada) | O(u) | |
| BST/AVL `range_query` | O(h + k) | O(n) en BST degenerado | | in-order iterativo con poda |
| AVL `insert/search` | O(log n) | O(log n) | O(u) | h ≤ 1.44·log₂ u |
| AVL `range_query` | O(log u + k) | O(log u + k) | | |
| Trie `insert` | O(L·(log σ + σ)) | | O(nodos) | búsqueda binaria + corrimiento en hijos |
| Trie `autocomplete(p)` | O(\|p\| + nodos visitados) | | | salida alfabética sin ordenar |
| Trie `fuzzy(t, d)` (Levenshtein o Damerau/OSA) | O(nodos no podados · \|t\|) | O(nodos · \|t\|) | O(\|t\|) por nivel | poda: `min(fila i) > d` (y `min(fila i-1) ≥ d` con transposiciones) |
| Insertion sort | O(n²) | O(n²) | O(1) extra | O(n) si ya está ordenado; estable |
| Merge sort | O(n log n) | O(n log n) | O(n) extra | estable |
| Heap sort | O(n log n) | O(n log n) | O(1) extra | build-heap O(n) |
| Top-K (min-heap de tamaño k) | O(n log k) | O(n log k) | O(k) | vs. ordenar todo O(n log n) |
| Pila `push/pop`, Cola `enqueue/dequeue` | O(1) | O(n) al redimensionar | O(n) | cola = buffer circular |
| Undo / redo | O(1) | | | |
| Construir grafo | O(n log n) | | O(V+E) | ordena por CP; une municipios de la misma zona postal (3 dígitos) y consecutivos, mismo estado |
| BFS (N saltos) | O(V+E) | | O(V) | cola propia |
| Dijkstra | O((V+E) log V) | | O(V) | min-heap propio, eliminación perezosa |
| **Fuerza bruta** (CP / rango / prefijo) | **O(n)** por consulta | | | |
| **Fuerza bruta fuzzy** | **O(n·L·\|t\|)** por consulta | | | Levenshtein en cada fila |

## Estrategias de colisión (tabla hash, factor de carga α)

Sondeos esperados (teoría, hash uniforme) y comparación empírica en `colisiones_*`:

| Estrategia | Búsqueda con éxito | Búsqueda sin éxito | Comentario |
|---|---|---|---|
| Doble hashing (elegida) | ≈ (1/α) ln(1/(1−α)) | ≈ 1/(1−α) | sin agrupamiento; el paso sale de los bits altos del mismo hash |
| Sondeo cuadrático | similar a doble a α bajo | se separa al subir α | agrupamiento secundario |
| Sondeo lineal | ≈ ½(1 + 1/(1−α)) | ≈ ½(1 + 1/(1−α)²) | agrupamiento primario: se dispara con α alto |

## Top-K y amortización

* Top-K con min-heap de tamaño k: O(u log k) tiempo, **O(k)** memoria. Ordenar todo y cortar: O(u log u) tiempo, O(u) memoria.
  El heap solo conviene mientras k ≪ u.
* Amortización del índice: consultas de equilibrio = costo de construcción / (tiempo de fuerza bruta − tiempo con índice).

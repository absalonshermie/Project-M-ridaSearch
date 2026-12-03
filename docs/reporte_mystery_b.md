# Mystery Set B — reporte

Antes de correr los algoritmos, abrimos el CSV (encabezado `value`, carga con `csv.DictReader` como indica la pista) y anotamos lo que se ve.

## Observaciones (antes de ordenar)

- Hay **5000** enteros, rango **10 a 80**.
- Solo **8 valores distintos**, todos múltiplos de 10:

  | valor | frecuencia |
  |------:|----------:|
  | 10 | 617 |
  | 20 | 648 |
  | 30 | 622 |
  | 40 | 582 |
  | 50 | 649 |
  | 60 | 655 |
  | 70 | 593 |
  | 80 | 634 |

- **Todos** los valores se repiten. No hay ningún número único.
- El 60 aparece 655 veces. El **35 no está** en el archivo (no es múltiplo de 10).
- No está ordenado ni al revés. Solo 613 posiciones coinciden ya con la lista ordenada.
- Hay **5,494,802 inversiones** de 12,497,500 posibles (**43.97 %**), y 2,228 corridas crecientes. Eso se parece a un arreglo **aleatorio**, no a uno casi ordenado.

## Qué algoritmo esperábamos que ganara, y por qué

Elegimos **insertion sort** (O(n²), estable) y **merge sort** (O(n log n), estable), que ya están en `meridasearch/sorting.py`. Como extra medimos también **heap sort** (O(n log n)).

Con n = 5000 y casi 44 % de inversiones, insertion sort tiene que hacer cerca de una comparación por inversión, o sea millones. Merge sort y heap sort se quedan en el orden de n log n. Esperábamos que **merge sort** fuera el más rápido y con menos comparaciones: hace menos work que el heap y, además, es estable. El atajo de merge sort (saltar la mezcla si las dos mitades ya quedan en orden) casi no debería ayudar, porque el arreglo no está casi ordenado.

## Resultados al ordenar (ascendente)

Mediana de 5 corridas en esta computadora. El número de comparaciones es **determinista** (sale igual en cualquier máquina). Los tiempos sí pueden cambiar en su laptop. Los tres algoritmos coinciden con `sorted(values)` y también con `meridasearch.sorting` (`.to_list()`).

| algoritmo | tiempo (ms, mediana de 5) | comparaciones | correcto |
|-----------|--------------------------:|--------------:|----------|
| insertion_sort | 426.405 | 5,499,799 | sí |
| **merge_sort** | **9.115** | **56,007** | sí |
| heap_sort (extra) | 10.417 | 107,930 | sí |

- Merge sort fue **~47 veces más rápido** que insertion sort y hizo **~98 veces menos comparaciones**.
- Las 5,499,799 comparaciones de insertion sort son casi las 5,494,802 inversiones más unas 4,997 comparaciones que cortan el ciclo `while` (cerca de n − 1).
- Heap sort quedó cerca en tiempo, pero hizo casi el doble de comparaciones que merge sort (107,930 vs 56,007).
- n log₂(n) ≈ 61,400; merge sort hizo 56,007, en esa misma magnitud.

## Búsqueda en la lista **ya ordenada** (índice desde 0)

Búsqueda binaria: límite inferior para la primera posición y límite superior para contar (upper − lower). Comprobado con un recorrido lineal (fuerza bruta).

| valor | primera posición | veces que aparece |
|------:|------------------|-------------------|
| 60 | **3118** | **655** |
| 35 | **not found** | 0 |

El 60 ocupa las posiciones 3118 a 3772 (3118 + 655 − 1). El 35 no está.

## Cómo afectaron los datos a la solución

- **Orden casi aleatorio:** insertion sort se pone lento (O(n²)). Por eso merge sort (o heap sort) es la elección correcta.
- **Muchos duplicados y solo 8 valores:** no cambia el ganador, porque el desorden sigue siendo alto. El atajo de merge sort casi no se dispara. En la búsqueda sí ayuda: al estar ordenados, todos los 60 quedan juntos, y con dos búsquedas binarias obtenemos la primera posición y el conteo en O(log n), sin recorrer las 5000 filas.
- **Rango chico (10, 20, …, 80):** se ve de inmediato que 35 no puede estar; la búsqueda lo confirma con "not found".
- No hizo falta un algoritmo especial para duplicados (tipo counting sort). Pedían usar dos de *nuestros* algoritmos, y ya funcionan con enteros: la decoración `(clave, posición, valor)` desempatá por posición y deja el resultado estable.

## Qué se cambió en el código

- **Carga de datos:** en lugar del parser de `CPdescarga.txt`, usamos exactamente la pista:

  ```python
  import csv
  def load_values(path):
      with open(path, newline="") as f:
          return [int(row["value"]) for row in csv.DictReader(f)]
  ```

- **Contador de comparaciones:** `meridasearch/sorting.py` no se modificó. Hay una copia de `insertion_sort`, `merge_sort` y `heap_sort` en `mystery_b.py` que suma 1 en cada comparación entre elementos (los mismos `>`, `<` y `<=` del original).
- Lo demás (búsqueda binaria e impresión) es nuevo y no toca el motor de MéridaSearch.

## Cómo correrlo

Desde la raíz del repo (en PowerShell), con el CSV en `data\mystery_set_b.csv` o pasando la ruta que les dieron:

```powershell
python mystery_b.py
python mystery_b.py data\mystery_set_b.csv
python mystery_b.py ruta\al\mystery_set_b.csv
```

Archivos:

- `/workspace/ms_sorpresa/mystery_b.py` (el que ella puede copiar a su carpeta del proyecto)
- `/workspace/mystery_b/mystery_b.py` (copia)
- `/workspace/mystery_b/mystery_set_b.csv`
- `/workspace/ms_sorpresa/data/mystery_set_b.csv` (ruta por defecto)
- Este reporte: `/workspace/mystery_b/reporte_mystery_b.md`

No se hizo ningún commit ni push. El repo de GitHub y `/workspace/meridasearch` no se tocaron.

---

## English version (short)

We loaded the CSV with the hinted `csv.DictReader`. The file has 5,000 integers in a small set {10, 20, …, 80}: 8 distinct values, all heavily duplicated (60 appears 655 times; 35 is absent). It is neither sorted nor reversed: 5,494,802 inversions (43.97 %), i.e. essentially random.

We therefore expected **merge sort** (O(n log n)) to beat **insertion sort** (O(n²)). Measured median of 5 runs: insertion sort 426.405 ms and 5,499,799 comparisons; merge sort **9.115 ms** and **56,007** comparisons (~47× faster, ~98× fewer comparisons). Heap sort (bonus) was 10.417 ms and 107,930 comparisons. All three match `sorted(values)` and the original `meridasearch.sorting` functions.

In the sorted list, **60** is first at index **3118** and appears **655** times; **35** is **not found**. Binary search (lower/upper bound) matches a linear scan. Random order made insertion sort slow; the many duplicates only matter for the search, where equal keys sit in one contiguous block. The only code changes were the CSV loader and a comparison counter in a *copy* of the algorithms — `meridasearch/sorting.py` was left untouched.

Run from the repo root: `python mystery_b.py data\mystery_set_b.csv`.

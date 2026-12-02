# Bitácora de IA (anexo)

> Usar IA está permitido; no poder explicar el propio código no lo está. Cada integrante debe poder defender el módulo que elija.

Usamos Claude (Anthropic) como asistente de IA durante el proyecto. La mayor parte de la primera versión del código, de las
pruebas y del script de benchmark se generó con Claude a partir de nuestros requisitos, y también ayudó con las mejoras
posteriores y con este reporte. La tabla registra cada uso; la última columna indica qué integrante explica cada módulo en la
defensa oral.

| Fecha | Herramienta | Qué se pidió | Qué se obtuvo | Qué se verificó / cambió | Integrante responsable |
|---|---|---|---|---|---|
| 2026-11-23 | Claude (Anthropic) | Primera versión del repositorio: módulos A–D, script de benchmark, README y pruebas | Paquete `meridasearch/`, script de benchmark, documentos y 52 pruebas | 52/52 pruebas pasan | Equipo (cada integrante explica su módulo; ver tabla de abajo) |
| 2026-11-24 | Claude (Anthropic) | Mejoras: búsqueda difusa con letras intercambiadas (Damerau), un Top-K más justo, análisis de cuándo se paga cada índice, comparación de estrategias de colisión | Código en `text.py`, `trie.py`, `hashtable.py` y `run_benchmarks.py`; 10 pruebas nuevas (62 en total) | Poda del trie comprobada contra fuerza bruta. Benchmark corrido con el catálogo oficial (159,527 filas en esa corrida) | Equipo (cada integrante explica su módulo; ver tabla de abajo) |
| 2026-11-26 | Claude (Anthropic) | Escribir el reporte en español a partir del repositorio y de `results/benchmark.csv` | Texto, tablas y gráficas del reporte | 62 pruebas pasan de nuevo. Todas las cifras se tomaron de `benchmark.csv` (no se volvió a correr el benchmark) | Equipo |
| 2026-11-26 | Claude (Anthropic) | Ajustar el reporte a 6 páginas, revisarlo contra el código, simplificar el lenguaje y traducirlo al inglés | Reporte final (5 páginas + este apéndice) | Números de tablas y texto comparados con `benchmark.csv`; 62/62 pruebas pasan; se corrigió la frase sobre el `dict` del cargador | Equipo |
| 2026-12-02 | Claude (Anthropic) | Arreglar las consultas de la demo con el catálogo oficial (`fuzzy` por palabra, `auto` ordenado por frecuencia, `top` por estado), reconstruir el grafo de municipios (solo mismo estado, zona postal + contigüidad), actualizar README, reporte y esta bitácora | Cambios en `engine.py`, `cli.py`, `graph.py`, `brute.py`, `__main__.py`; `tests/test_demo_consultas.py` (18 pruebas nuevas, 80 en total); reporte y README actualizados | 80/80 pruebas pasan (unittest y pytest). Benchmark vuelto a correr con el catálogo oficial (159,591 filas) y cifras del reporte tomadas de esa corrida. Salidas de la demo revisadas a mano contra el archivo oficial | Equipo (cada integrante explica su módulo; ver tabla de abajo) |

| Integrante | Módulo que explica en la defensa |
|---|---|
| Hugo Benjamín Balam Domínguez | Módulo A – arreglo dinámico y tabla hash; Módulo B – ordenamientos y Top-K |
| Shermie Zacarías Absalón | Módulo A – BST y árbol AVL; Módulo C – grafo (BFS, Dijkstra) |
| Luis Gerardo Escalante Velázquez | Módulo A – trie, autocompletado y búsqueda difusa; Módulo D – pila y cola |

Reglas del equipo: (1) anotar aquí cada uso de IA; (2) nadie entrega código que no pueda explicar línea por línea;
(3) toda cifra del reporte sale de una corrida propia de `benchmarks/run_benchmarks.py` con el archivo oficial.

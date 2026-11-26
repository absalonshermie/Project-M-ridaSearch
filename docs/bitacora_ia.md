# Bitácora de IA (anexo)

> Usar IA está permitido; no poder explicar el propio código no lo está. Cada integrante debe poder defender el módulo que elija.

| Fecha | Herramienta | Qué se pidió | Qué se obtuvo | Qué se verificó / cambió | Integrante responsable |
|---|---|---|---|---|---|
| 2026-11-23 | Claude (Anthropic) | Construir el primer entregable: repositorio con módulos A–D, benchmark, README y pruebas | Código del paquete `meridasearch/`, 52 pruebas, script de benchmark, documentos | Pruebas ejecutadas con datos sintéticos (52/52 OK). **Pendiente:** correr con el catálogo oficial, leer y entender cada módulo, ajustar lo necesario | _(completar)_ |
| 2026-11-24 | Claude (Anthropic) | Mejoras antes del reporte: fuzzy con transposiciones (Damerau), Top-K justo, análisis de amortización, comparación de estrategias de colisión | Código en `text.py`, `trie.py`, `hashtable.py`, `benchmarks/run_benchmarks.py`; 10 pruebas nuevas (62 en total) | Pruebas OK; la poda del trie con transposiciones se validó contra fuerza bruta. **Pendiente:** repetir el benchmark con el catálogo oficial y entender la demostración de la poda | _(completar)_ |
| | | | | | |

Reglas del equipo sugeridas: (1) anotar aquí cada uso de IA; (2) nadie entrega código que no pueda explicar línea por línea;
(3) toda cifra del reporte sale de una corrida propia de `benchmarks/run_benchmarks.py` con el archivo oficial.

"""Módulo D: historial con pila (undo/redo) y cola (lote de consultas pendientes).

Semántica: las consultas son de solo lectura, así que "deshacer" funciona como el botón
Atrás de un navegador: regresa a la consulta anterior y su resultado; "rehacer" avanza.
Ejecutar una consulta NUEVA invalida la pila de rehacer (igual que en un editor).
"""
from .linear import Queue, Stack


class History:
    def __init__(self):
        self._undo = Stack()
        self._redo = Stack()

    def record(self, command, result):
        self._undo.push((command, result))
        self._redo.clear()

    def current(self):
        return self._undo.peek() if len(self._undo) else None

    def can_undo(self):
        return len(self._undo) > 0

    def can_redo(self):
        return len(self._redo) > 0

    def undo(self):
        """Quita la consulta actual; devuelve la que queda vigente (None = estado inicial)."""
        if not self.can_undo():
            raise IndexError("nada que deshacer")
        self._redo.push(self._undo.pop())
        return self.current()

    def redo(self):
        if not self.can_redo():
            raise IndexError("nada que rehacer")
        entry = self._redo.pop()
        self._undo.push(entry)
        return entry

    def entries(self):
        return list(self._undo)


class BatchQueue:
    """Cola FIFO de consultas pendientes."""

    def __init__(self):
        self._q = Queue()

    def add(self, command):
        self._q.enqueue(command)

    def next(self):
        return self._q.dequeue()

    def pending(self):
        return list(self._q)

    def __len__(self):
        return len(self._q)

"""Estructuras lineales de diseño propio (Módulos A y D).

Nota de diseño: Python no tiene arreglos "crudos". Usamos ``[None] * n`` ÚNICAMENTE
como bloque de memoria de tamaño fijo (equivalente a un arreglo de C). Nunca usamos
``list.append``, ``list.insert``, ``list.sort`` ni similares: el crecimiento, los
corrimientos y la rotación circular los implementamos nosotros.
"""


class DynamicArray:
    """Arreglo dinámico con duplicación de capacidad (append amortizado O(1))."""

    __slots__ = ("_a", "_n")

    def __init__(self, iterable=None, capacity=4):
        self._a = [None] * max(1, capacity)
        self._n = 0
        if iterable is not None:
            for x in iterable:
                self.append(x)

    @classmethod
    def filled(cls, n, value):
        arr = cls(capacity=max(1, n))
        for i in range(n):
            arr._a[i] = value
        arr._n = n
        return arr

    @classmethod
    def from_block(cls, block, n):
        """Adopta un bloque ya construido (usado por los algoritmos de ordenamiento)."""
        arr = cls.__new__(cls)
        arr._a = block if len(block) > 0 else [None]
        arr._n = n
        return arr

    def __len__(self):
        return self._n

    def _check(self, i):
        if i < 0:
            i += self._n
        if not 0 <= i < self._n:
            raise IndexError("índice fuera de rango")
        return i

    def __getitem__(self, i):
        return self._a[self._check(i)]

    def __setitem__(self, i, value):
        self._a[self._check(i)] = value

    def __iter__(self):
        for i in range(self._n):
            yield self._a[i]

    def _grow(self, new_cap):
        new = [None] * new_cap
        for i in range(self._n):
            new[i] = self._a[i]
        self._a = new

    def append(self, x):
        if self._n == len(self._a):
            self._grow(2 * len(self._a))
        self._a[self._n] = x
        self._n += 1

    def extend(self, iterable):
        for x in iterable:
            self.append(x)

    def insert(self, i, x):
        """Inserta en la posición i desplazando a la derecha. O(n)."""
        if not 0 <= i <= self._n:
            raise IndexError("índice fuera de rango")
        if self._n == len(self._a):
            self._grow(2 * len(self._a))
        j = self._n
        while j > i:
            self._a[j] = self._a[j - 1]
            j -= 1
        self._a[i] = x
        self._n += 1

    def pop(self):
        if self._n == 0:
            raise IndexError("pop de arreglo vacío")
        self._n -= 1
        x = self._a[self._n]
        self._a[self._n] = None
        return x

    def to_list(self):
        """Conveniencia para pruebas/UI (copia a lista estándar)."""
        return [self._a[i] for i in range(self._n)]

    def __repr__(self):
        return "DynamicArray(%r)" % (self.to_list(),)


class Stack:
    """Pila LIFO sobre DynamicArray (Módulo D: undo/redo)."""

    __slots__ = ("_d",)

    def __init__(self):
        self._d = DynamicArray()

    def push(self, x):
        self._d.append(x)

    def pop(self):
        if len(self._d) == 0:
            raise IndexError("pila vacía")
        return self._d.pop()

    def peek(self):
        if len(self._d) == 0:
            raise IndexError("pila vacía")
        return self._d[-1]

    def clear(self):
        self._d = DynamicArray()

    def __len__(self):
        return len(self._d)

    def __iter__(self):
        """Del fondo al tope."""
        return iter(self._d)


class Queue:
    """Cola FIFO con buffer circular redimensionable (Módulo D: lote; BFS)."""

    __slots__ = ("_a", "_head", "_n")

    def __init__(self, capacity=8):
        self._a = [None] * max(1, capacity)
        self._head = 0
        self._n = 0

    def enqueue(self, x):
        cap = len(self._a)
        if self._n == cap:
            new = [None] * (2 * cap)
            for i in range(self._n):
                new[i] = self._a[(self._head + i) % cap]
            self._a, self._head = new, 0
            cap *= 2
        self._a[(self._head + self._n) % cap] = x
        self._n += 1

    def dequeue(self):
        if self._n == 0:
            raise IndexError("cola vacía")
        x = self._a[self._head]
        self._a[self._head] = None
        self._head = (self._head + 1) % len(self._a)
        self._n -= 1
        return x

    def peek(self):
        if self._n == 0:
            raise IndexError("cola vacía")
        return self._a[self._head]

    def __len__(self):
        return self._n

    def __iter__(self):
        cap = len(self._a)
        for i in range(self._n):
            yield self._a[(self._head + i) % cap]

"""Índice de rangos (Módulo A): BST simple y AVL (impulsor estratégico).

Clave = código postal (int); valor = DynamicArray de posiciones de fila (varias colonias
comparten CP). Todos los recorridos son ITERATIVOS (sin recursión) salvo la inserción AVL,
cuya profundidad es O(log n); así el BST degenerado (entrada ordenada) no revienta la pila.
"""
from .linear import DynamicArray, Stack


class _Node:
    __slots__ = ("key", "rows", "left", "right", "h")

    def __init__(self, key, row):
        self.key = key
        self.rows = DynamicArray(capacity=1)
        self.rows.append(row)
        self.left = None
        self.right = None
        self.h = 1


class BST:
    """Árbol binario de búsqueda SIN balanceo. Peor caso (entrada ordenada): altura n."""

    name = "BST"

    def __init__(self):
        self.root = None
        self._keys = 0
        self._rows = 0

    def __len__(self):
        return self._keys

    @property
    def row_count(self):
        return self._rows

    def insert(self, key, row):
        self._rows += 1
        if self.root is None:
            self.root = _Node(key, row)
            self._keys = 1
            return
        node = self.root
        while True:
            if key < node.key:
                if node.left is None:
                    node.left = _Node(key, row)
                    self._keys += 1
                    return
                node = node.left
            elif key > node.key:
                if node.right is None:
                    node.right = _Node(key, row)
                    self._keys += 1
                    return
                node = node.right
            else:
                node.rows.append(row)
                return

    def search(self, key):
        node = self.root
        while node is not None:
            if key < node.key:
                node = node.left
            elif key > node.key:
                node = node.right
            else:
                return node.rows
        return None

    def range_query(self, lo, hi):
        """Posiciones de fila con lo <= clave <= hi, en orden de clave. O(h + k)."""
        out = DynamicArray()
        stack = Stack()
        node = self.root
        while True:
            while node is not None:
                if node.key < lo:
                    node = node.right          # todo el subárbol izq. es < lo
                else:
                    stack.push(node)
                    node = node.left
            if len(stack) == 0:
                break
            node = stack.pop()
            if node.key > hi:
                break                          # in-order creciente: ya terminamos
            for i in range(len(node.rows)):
                out.append(node.rows[i])
            node = node.right
        return out

    def height(self):
        if self.root is None:
            return 0
        best = 0
        stack = Stack()
        stack.push((self.root, 1))
        while len(stack):
            node, d = stack.pop()
            if d > best:
                best = d
            if node.left is not None:
                stack.push((node.left, d + 1))
            if node.right is not None:
                stack.push((node.right, d + 1))
        return best

    def inorder_keys(self):
        out = DynamicArray()
        stack = Stack()
        node = self.root
        while node is not None or len(stack):
            while node is not None:
                stack.push(node)
                node = node.left
            node = stack.pop()
            out.append(node.key)
            node = node.right
        return out


def _h(n):
    return n.h if n is not None else 0


class AVLTree(BST):
    """Árbol AVL: |h(izq) - h(der)| <= 1 mediante rotaciones. Altura <= 1.44 log2 n."""

    name = "AVL"

    def __init__(self):
        super().__init__()
        self.rotations = 0

    def insert(self, key, row):
        self._rows += 1
        self.root = self._insert(self.root, key, row)

    def _insert(self, node, key, row):
        if node is None:
            self._keys += 1
            return _Node(key, row)
        if key < node.key:
            node.left = self._insert(node.left, key, row)
        elif key > node.key:
            node.right = self._insert(node.right, key, row)
        else:
            node.rows.append(row)
            return node
        return self._rebalance(node)

    @staticmethod
    def _update(n):
        hl, hr = _h(n.left), _h(n.right)
        n.h = 1 + (hl if hl > hr else hr)

    def _rot_right(self, y):
        x = y.left
        y.left = x.right
        x.right = y
        self._update(y)
        self._update(x)
        self.rotations += 1
        return x

    def _rot_left(self, x):
        y = x.right
        x.right = y.left
        y.left = x
        self._update(x)
        self._update(y)
        self.rotations += 1
        return y

    def _rebalance(self, n):
        self._update(n)
        balance = _h(n.left) - _h(n.right)
        if balance > 1:                                   # pesado a la izquierda
            if _h(n.left.left) < _h(n.left.right):        # caso izquierda-derecha
                n.left = self._rot_left(n.left)
            return self._rot_right(n)
        if balance < -1:                                  # pesado a la derecha
            if _h(n.right.right) < _h(n.right.left):      # caso derecha-izquierda
                n.right = self._rot_right(n.right)
            return self._rot_left(n)
        return n

    def is_balanced(self):
        """Verifica el invariante AVL en todos los nodos (para pruebas)."""
        stack = Stack()
        if self.root is not None:
            stack.push(self.root)
        while len(stack):
            n = stack.pop()
            if abs(_h(n.left) - _h(n.right)) > 1:
                return False
            if n.left is not None:
                stack.push(n.left)
            if n.right is not None:
                stack.push(n.right)
        return True

import unittest
from tests.helpers import *  # noqa
from meridasearch.linear import DynamicArray, Queue, Stack


class TestLinear(unittest.TestCase):
    def test_dynamic_array_growth_and_index(self):
        a = DynamicArray()
        for i in range(100):
            a.append(i)
        self.assertEqual(len(a), 100)
        self.assertEqual(a[0], 0)
        self.assertEqual(a[-1], 99)
        self.assertEqual(a.to_list(), list(range(100)))

    def test_insert_pop_and_errors(self):
        a = DynamicArray([1, 2, 4])
        a.insert(2, 3)
        a.insert(0, 0)
        self.assertEqual(a.to_list(), [0, 1, 2, 3, 4])
        self.assertEqual(a.pop(), 4)
        with self.assertRaises(IndexError):
            a[10]
        with self.assertRaises(IndexError):
            DynamicArray().pop()
        with self.assertRaises(IndexError):
            a.insert(99, 1)

    def test_filled(self):
        self.assertEqual(DynamicArray.filled(3, -1).to_list(), [-1, -1, -1])

    def test_stack_lifo(self):
        s = Stack()
        for i in range(5):
            s.push(i)
        self.assertEqual(s.peek(), 4)
        self.assertEqual([s.pop() for _ in range(5)], [4, 3, 2, 1, 0])
        with self.assertRaises(IndexError):
            s.pop()

    def test_queue_fifo_wraparound_and_growth(self):
        q = Queue(capacity=2)
        out = []
        for i in range(50):                 # fuerza redimensionar con cabeza desplazada
            q.enqueue(i)
            if i % 3 == 0:
                out.append(q.dequeue())
        while len(q):
            out.append(q.dequeue())
        self.assertEqual(out, list(range(50)))
        with self.assertRaises(IndexError):
            q.dequeue()


if __name__ == "__main__":
    unittest.main()

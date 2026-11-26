import unittest
from tests.helpers import *  # noqa
from meridasearch.graph import Graph
from meridasearch.history import BatchQueue, History


def small():
    g = Graph()
    ids = {c: g.add_node(c) for c in "ABCDEF"}
    for u, v, w in [("A", "B", 1), ("B", "C", 1), ("A", "C", 5), ("C", "D", 1), ("E", "F", 1)]:
        g.add_edge(ids[u], ids[v], w)
    return g, ids


class TestGraph(unittest.TestCase):
    def test_bfs_hops(self):
        g, i = small()
        names = lambda hops: {(g.labels[u], d) for u, d in g.bfs(i["A"], hops)}
        self.assertEqual(names(0), {("A", 0)})
        self.assertEqual(names(1), {("A", 0), ("B", 1), ("C", 1)})
        self.assertEqual(names(2), {("A", 0), ("B", 1), ("C", 1), ("D", 2)})
        self.assertNotIn(("E", 1), names(9))                 # otra componente conexa

    def test_dijkstra_prefers_cheaper_longer_path(self):
        g, i = small()
        cost, path = g.shortest_path(i["A"], i["D"])
        self.assertEqual(cost, 3)                            # A-B-C-D (1+1+1) y no A-C-D (5+1)
        self.assertEqual([g.labels[u] for u in path], ["A", "B", "C", "D"])

    def test_unreachable_and_same_node(self):
        g, i = small()
        self.assertIsNone(g.shortest_path(i["A"], i["E"]))
        self.assertEqual(g.shortest_path(i["A"], i["A"]), (0, [i["A"]]))

    def test_edge_keeps_min_weight_no_duplicates(self):
        g = Graph()
        a, b = g.add_node("a"), g.add_node("b")
        g.add_edge(a, b, 9)
        g.add_edge(b, a, 4)
        self.assertEqual(g.edges, 1)
        self.assertEqual(g.shortest_path(a, b)[0], 4)

    def test_municipality_graph_on_dataset(self):
        e = engine()
        res = e.reachable("Mérida, Yucatán", 2)
        self.assertEqual(res[0], ("Mérida, Yucatán", 0))
        self.assertTrue(all(d <= 2 for _, d in res))
        with self.assertRaises(KeyError):
            e.reachable("Atlantis, Nowhere", 1)


class TestHistory(unittest.TestCase):
    def test_undo_redo_semantics(self):
        h = History()
        h.record("q1", ["r1"])
        h.record("q2", ["r2"])
        self.assertEqual(h.undo(), ("q1", ["r1"]))
        self.assertEqual(h.redo(), ("q2", ["r2"]))
        h.undo()
        h.undo()
        self.assertIsNone(h.current())
        self.assertFalse(h.can_undo())
        with self.assertRaises(IndexError):
            h.undo()

    def test_new_query_clears_redo(self):
        h = History()
        h.record("q1", [])
        h.record("q2", [])
        h.undo()
        self.assertTrue(h.can_redo())
        h.record("q3", [])
        self.assertFalse(h.can_redo())

    def test_batch_queue_fifo(self):
        b = BatchQueue()
        for c in ("a", "b", "c"):
            b.add(c)
        self.assertEqual([b.next(), b.next(), b.next()], ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()

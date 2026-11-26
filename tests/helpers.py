import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from meridasearch import MeridaSearch, load_catalog  # noqa: E402
from meridasearch.synthetic import write_catalog  # noqa: E402

_cache = {}


def dataset(n=4000, seed=1, dirty=False, dedupe=False):
    key = (n, seed, dirty, dedupe)
    if key not in _cache:
        path = os.path.join(tempfile.gettempdir(), "ms_test_%d_%d_%s.txt" % (n, seed, dirty))
        write_catalog(path, n, seed, dirty)
        _cache[key] = load_catalog(path, dedupe=dedupe)
    return _cache[key]


def engine(tree="avl"):
    k = ("engine", tree)
    if k not in _cache:
        _cache[k] = MeridaSearch(dataset()[0], tree=tree)
    return _cache[k]

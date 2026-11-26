"""MéridaSearch — motor de búsqueda sobre el catálogo de códigos postales de México."""
from .engine import MeridaSearch
from .records import load_catalog, sample

__version__ = "1.0.0"
__all__ = ["MeridaSearch", "load_catalog", "sample"]

"""Offline memory API. Identity must come from a trusted local caller."""

from .memory import Memory
from .storage import InMemoryStorage, JsonStorage

__version__ = "0.1.0"
__all__ = ["Memory", "InMemoryStorage", "JsonStorage"]

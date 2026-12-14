"""Hermes plugin entry point. Keep package discovery and relative imports intact."""
if not __package__:
    from pathlib import Path
    __path__ = [str(Path(__file__).resolve().parent)]
    __spec__.submodule_search_locations = __path__
    __package__ = __name__
from . import _provider_runtime as _implementation

register = _implementation.register


def __getattr__(name):
    return getattr(_implementation, name)


def __dir__():
    return sorted(set(globals()) | set(dir(_implementation)))

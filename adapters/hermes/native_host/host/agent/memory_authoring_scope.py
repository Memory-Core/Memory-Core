"""Construction-only local authoring flag; ordinary agents keep their behavior."""
from contextlib import contextmanager
from contextvars import ContextVar

_LOCAL = ContextVar('memory_local_authoring_only', default=False)

def local_authoring_only():
    return _LOCAL.get() is True

@contextmanager
def local_authoring_scope():
    token = _LOCAL.set(True)
    try:
        yield
    finally:
        _LOCAL.reset(token)

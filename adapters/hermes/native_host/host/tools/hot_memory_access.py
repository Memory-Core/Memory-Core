"""Load the native implementation under its historical import name."""
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pathlib import Path
from importlib import util, machinery
_binary = next(Path(__file__).with_name("_hot_memory_access" + ext) for ext in machinery.EXTENSION_SUFFIXES
               if Path(__file__).with_name("_hot_memory_access" + ext).is_file())
_spec = util.spec_from_file_location("tools._hot_memory_access", _binary)
_implementation = util.module_from_spec(_spec)
sys.modules[_spec.name] = _implementation
_spec.loader.exec_module(_implementation)

if __name__ == "__main__":
    _implementation.main()
else:
    sys.modules[__name__] = _implementation

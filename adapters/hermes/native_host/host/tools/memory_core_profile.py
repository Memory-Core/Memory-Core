"""Load the native implementation under its historical import name."""
import sys
from pathlib import Path
from importlib import util, machinery
_binary = next(Path(__file__).with_name("_memory_core_profile" + ext) for ext in machinery.EXTENSION_SUFFIXES
               if Path(__file__).with_name("_memory_core_profile" + ext).is_file())
_spec = util.spec_from_file_location("tools._memory_core_profile", _binary)
_implementation = util.module_from_spec(_spec)
sys.modules[_spec.name] = _implementation
_spec.loader.exec_module(_implementation)

sys.modules[__name__] = _implementation

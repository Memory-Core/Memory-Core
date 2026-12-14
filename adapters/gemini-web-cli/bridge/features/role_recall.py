"""Use the installed Hindsight provider and hot memory reader from a warm process."""

from contextlib import redirect_stdout
import json
import sys
from pathlib import Path


def _use_memory_core(root):
    src = str(Path(root) / "src")
    if src not in sys.path:
        sys.path.insert(0, src)


def _core_recall(req):
    _use_memory_core(req["core_root"])
    from memory_core.host_web import _core_recall as dispatch
    return dispatch(req)


def _core_hot_read(req):
    _use_memory_core(req["core_root"])
    from memory_core.host_web import _core_hot_read as dispatch
    return dispatch(req)


def _core_bootstrap(req):
    _use_memory_core(req["core_root"])
    from memory_core.host_web import _core_bootstrap as dispatch
    return dispatch(req)


def serve():
    for line in sys.stdin:
        try:
            request = json.loads(line)
            with redirect_stdout(sys.stderr):
                if request["operation"] == "hot":
                    result = _core_hot_read(request)
                elif request["operation"] == "bootstrap":
                    result = _core_bootstrap(request)
                elif request["operation"] == "recall":
                    result = _core_recall(request)
                else:
                    raise ValueError("Unknown memory operation.")
        except Exception as exc:
            result = {"error": type(exc).__name__}
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        serve()
    else:
        print(json.dumps(_core_recall(json.load(sys.stdin))))

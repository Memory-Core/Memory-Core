"""Hold an OS lease for the duration of a Cordis compression callback."""
from hashlib import sha256
import fcntl
import sys

from memory_core.host_dsh import directory


def hold_rotation(role, scope):
    # The OS releases this lease even if the parent CLI dies during compaction.
    filename = sha256(scope.encode()).hexdigest() + ".lock"
    with (directory(role) / filename).open("a+b") as stream:
        stream.seek(0)
        try:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("busy", flush=True)
            return
        print("locked", flush=True)
        sys.stdin.buffer.read(1)

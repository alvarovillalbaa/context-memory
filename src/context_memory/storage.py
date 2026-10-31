"""Storage adapters: a single managed state, with no retained plaintext journal."""

from contextlib import contextmanager
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile
from threading import RLock


def initial():
    return {"version": "0.1.0", "epoch": 0, "records": {}, "index": {},
            "cache": {}, "jobs": {}, "tombstones": []}


class InMemoryStorage:
    def __init__(self):
        self.state = initial()
        self.lock = RLock()

    @contextmanager
    def transaction(self):
        with self.lock:
            state = deepcopy(self.state)
            yield state
            self.state = state


class JsonStorage:
    """POSIX, cooperating processes only; lock is held through atomic replacement.

    State is rewritten after each successful transaction. No backups or WAL.
    OS snapshots, SSD remanence and caller exports are outside this adapter.
    """

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.prefix = ".memory-" + hashlib.sha256(str(self.path.resolve()).encode()).hexdigest()[:16] + "-"

    @contextmanager
    def transaction(self):
        with open(str(self.path) + ".lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            # Only this adapter's interrupted replacement files, under its lock.
            for orphan in self.path.parent.glob(self.prefix + "*"):
                orphan.unlink()
            state = json.loads(self.path.read_text()) if self.path.exists() else initial()
            if state.get("version") != "0.1.0":
                raise ValueError("unsupported storage version")
            yield state
            fd, temporary = tempfile.mkstemp(prefix=self.prefix, dir=self.path.parent)
            try:
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w") as output:
                    json.dump(state, output, ensure_ascii=False, allow_nan=False, sort_keys=True)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, self.path)
                directory = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)

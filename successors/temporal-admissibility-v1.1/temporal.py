"""Opt-in exact-microsecond admission around the immutable AI-05 memory engine."""
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import context_memory
import context_memory.events as events
import context_memory.memory as owner_memory
import context_memory.storage as owner_storage
from context_memory import Memory, InMemoryStorage, JsonStorage
from context_memory.memory import authorized, visible, read as original_read
from context_memory.storage import initial

PROFILE = "ai05-temporal-admissibility/1.1.0"
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
# Filled from the explicit owner binding before the first diagnostic freeze.
BINDING_SHA256 = "a642367abe583e055c026cc970c1b0ea901b8379f62e6692fb098b9425d583ca"
STAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt]"
    r"(?P<hour>[0-9]{2}):(?P<minute>[0-9]{2}):(?P<second>[0-9]{2})"
    r"(?:\.(?P<fraction>[0-9]+))?(?:Z|[+-](?P<offset_hour>[0-9]{2}):(?P<offset_minute>[0-9]{2}))\Z"
)
FIELDS = ("event_at", "published_at", "valid_from", "observed_at", "valid_to")


def admitted_time(value):
    """RFC3339-shaped, legacy-supported instants representable without loss.

    RFC3339 section5.6 bounds offset fields separately. Python datetime has
    microsecond resolution; only zero extension beyond six fractional digits
    is lossless. Preserve original strings and aware equivalent-offset values.
    """
    match = STAMP.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Timestamp requires a supported explicit RFC3339-shaped offset")
    if int(match["hour"]) > 23 or int(match["minute"]) > 59 or int(match["second"]) > 59:
        raise ValueError("Timestamp clock fields are out of range")
    if match["offset_hour"] is not None and (int(match["offset_hour"]) > 23 or int(match["offset_minute"]) > 59):
        raise ValueError("Timestamp offset fields are out of range")
    fraction = match["fraction"]
    if fraction and any(char != "0" for char in fraction[6:]):
        raise ValueError("Timestamp loses nonzero sub-microsecond precision in the bound engine")
    return events.time(value)


def checked_event(record):
    for field in FIELDS:
        value = record.get(field) if isinstance(record, dict) else None
        if field != "valid_to" or value is not None:
            admitted_time(value)
    events.event(record)


def checked_request(req):
    if not isinstance(req, dict):
        raise ValueError("Request must be an object")
    admitted_time(req.get("as_of")); admitted_time(req.get("known_at"))
    events.request(req)


def source_binding():
    for module, name in ((context_memory, "__init__"), (events, "events"), (owner_memory, "memory"), (owner_storage, "storage")):
        if Path(module.__file__).resolve() != OWNER / "src/context_memory" / (name + ".py"):
            raise ValueError("Imported memory module is outside the bound owner source")
    raw = (HERE / "baseline.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != BINDING_SHA256:
        raise ValueError("Temporal profile owner binding changed")
    binding = json.loads(raw)
    for name, expected in binding["files"].items():
        if hashlib.sha256((OWNER / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Unsupported owner source/input: " + name)
    return {"profile": PROFILE, "baseline_sha256": BINDING_SHA256,
            "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "owner_files": binding["files"]}


def checked_state(state):
    if not isinstance(state, dict) or state.get("version") != "0.1.0" or not isinstance(state.get("records"), dict):
        raise ValueError("Unsupported stored state")
    for rid, record in state["records"].items():
        checked_event(record)
        if rid != record["id"]:
            raise ValueError("Stored record key differs from its identity")


class GuardedStorage:
    """Owned adapters only; reject invalid records before commit or orphan purge.

    The JSON write/lock protocol follows the pinned owner adapter. Unlike its
    original transaction, interrupted-file cleanup follows successful checks.
    Logical state and interrupted bytes survive refusal; no secure-erasure claim.
    """
    def __init__(self, storage):
        if type(storage) not in (InMemoryStorage, JsonStorage):
            raise ValueError("This profile supports only the two pinned owner adapters")
        self.storage = storage

    @contextmanager
    def transaction(self):
        source_binding()
        owner = self.storage
        if type(owner) is InMemoryStorage:
            with owner.lock:
                checked_state(owner.state)
                state = deepcopy(owner.state)
                yield state
                checked_state(state)
                owner.state = state
            return
        # An initial invalid file is refused before creating even a lock file.
        if owner.path.exists():
            checked_state(json.loads(owner.path.read_text()))
        with open(str(owner.path) + ".lock", "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            state = json.loads(owner.path.read_text()) if owner.path.exists() else initial()
            checked_state(state)
            yield state
            checked_state(state)
            for orphan in owner.path.parent.glob(owner.prefix + "*"):
                orphan.unlink()
            fd, temporary = tempfile.mkstemp(prefix=owner.prefix, dir=owner.path.parent)
            try:
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w") as output:
                    json.dump(state, output, ensure_ascii=False, allow_nan=False, sort_keys=True)
                    output.flush(); os.fsync(output.fileno())
                os.replace(temporary, owner.path)
                directory = os.open(owner.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)


class AdmissibleMemory(Memory):
    """Named opt-in profile; unchanged record/bundle wire shapes and selector."""
    def __init__(self, storage=None, source_priority=None):
        source_binding()
        super().__init__(storage=storage, source_priority=source_priority)
        self.storage = GuardedStorage(self.storage)

    def ingest(self, records):
        if not isinstance(records, list):
            raise ValueError("Ingest requires an explicit record list")
        for record in records:
            checked_event(record)
        return super().ingest(records)

    def query(self, req):
        checked_request(req)
        return super().query(req)

    def prepare(self, req):
        checked_request(req)
        return super().prepare(req)

    def finish(self, ticket, req):
        checked_request(req)
        return super().finish(ticket, req)

    def export(self, req):
        checked_request(req)
        return super().export(req)

    def import_state(self, payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
            raise ValueError("Portable state requires records")
        for record in payload["records"]:
            checked_event(record)
        return super().import_state(payload)


def read(bundle, req):
    """Admit timestamps and the bound request before invoking the fixed reader.

    This is a local consistency check, not identity authentication or current
    policy revalidation. Completed bundles remain caller-owned snapshots.
    """
    source_binding(); checked_request(req)
    if not isinstance(bundle, dict) or not isinstance(bundle.get("items"), list) or bundle.get("request_sha256") != events.digest(req):
        raise ValueError("Bundle does not bind this exact request")
    for record in bundle["items"]:
        checked_event(record)
        if not authorized(record, req) or not visible(record, req):
            raise ValueError("Bundle contains ineligible evidence for the bound request")
    return original_read(bundle, req)

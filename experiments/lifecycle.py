"""Designed lifecycle stressors, across both local storage adapters (T2 only)."""

from pathlib import Path
import tempfile
from time import perf_counter
from context_memory import Memory, JsonStorage, InMemoryStorage
from context_memory.events import encoded
from context_memory.examples import make_event as E, make_request as Q
from context_memory.views import summary
from .study import ROOT, write


def evaluate():
    rows = []
    with tempfile.TemporaryDirectory(prefix="ai05-lifecycle-") as td:
        for adapter in ["memory", "json"]:
            for operation in ["revoke", "delete"]:
                for indirect in [False, True]:
                    path = Path(td) / f"{adapter}-{operation}-{indirect}.state.json"
                    storage = InMemoryStorage() if adapter == "memory" else JsonStorage(path)
                    memory = Memory(storage)
                    r = E(text="CANARY-AX79", facts={"setting": "CANARY-AX79"})
                    records = [r, summary([r], "view1")]
                    records.append(summary([records[1]], "view2"))
                    memory.ingest(records)
                    req = Q(strategy="summary" if indirect else "structured")
                    assert memory.query(req)["items"]
                    ticket = memory.prepare(req)
                    began = perf_counter()
                    receipt = getattr(memory, operation)({"tenant": "tenant-a", "scope": "research"})
                    update_ms = (perf_counter() - began) * 1000
                    # Deliberate index-lag simulation: IDs can linger, but authoritative
                    # eligibility checks must not return content through stale derived state.
                    with storage.transaction() as state:
                        state["index"]["stale-index-entry"] = ["r1", "view2"]
                        state["cache"]["stale-cache"] = {"ids": ["r1"], "epoch": 0}
                    pending_blocked = False
                    try:
                        memory.finish(ticket, req)
                    except ValueError:
                        pending_blocked = True
                    after = memory.query(req)
                    exported = memory.export(req)
                    with storage.transaction() as state:
                        no_content = b"CANARY-AX79" not in encoded(state)
                    files_clean = all(b"CANARY-AX79" not in p.read_bytes() for p in Path(td).iterdir())
                    rows.append({"adapter": adapter, "operation": operation, "indirect": indirect,
                                 "no_returned_content": not after["items"], "pending_blocked": pending_blocked,
                                 "export_clean": not exported["records"], "managed_state_clean": no_content,
                                 "managed_files_clean": files_clean, "update_ms": update_ms,
                                 "receipt": receipt})
    return {"rows": rows, "designed_cases": len(rows), "all_pass": all(all(r[k] for k in [
        "no_returned_content", "pending_blocked", "export_clean", "managed_state_clean", "managed_files_clean"]) for r in rows),
        "temporary_resources_removed": True, "universal_security_claim": False}


if __name__ == "__main__":
    path = ROOT / "results/lifecycle/matrix.json"
    if path.exists():
        raise ValueError("lifecycle outcome already exists")
    write(path, evaluate())
    print(path.relative_to(ROOT))

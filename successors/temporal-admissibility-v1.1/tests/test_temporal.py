"""Exposed synthetic admission, rollback and compatibility probes."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from context_memory import Memory, InMemoryStorage, JsonStorage
from context_memory.events import digest, encoded, time
from context_memory.examples import make_event as E, make_request as Q
from context_memory.memory import read as old_read
from context_memory.storage import initial
from temporal import AdmissibleMemory, admitted_time, read

EARLY = "2026-01-01T00:00:00.0000001Z"
LATE = "2026-01-01T00:00:00.0000009Z"


class TemporalTests(unittest.TestCase):
    def test_all_microsecond_lengths_and_lossless_extensions(self):
        for fraction in ("", ".1", ".12", ".123", ".1234", ".12345", ".123456", ".12345600000", ".000000000"):
            for zone in ("Z", "+00:00", "-00:00", "+00:59", "-00:59", "+23:59", "-23:59"):
                value = "2026-01-01T01:02:03" + fraction + zone
                self.assertEqual(admitted_time(value), time(value))
        self.assertEqual(admitted_time("2026-01-01T01:02:03.123456000+01:00"), admitted_time("2026-01-01T00:02:03.123456Z"))

    def test_bad_offsets_and_actual_lost_precision(self):
        for suffix in ("+00:60", "-00:60", "+00:99", "-01:99", "+24:00", "-24:00", "+01:00:01", "", "+0000"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                admitted_time("2026-01-01T00:00:00" + suffix)
        for value in (EARLY, LATE, "2026-01-01T00:00:00.1234560000001Z", "2026-02-30T00:00:00Z", "2026-01-01T24:00:00Z"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                admitted_time(value)

    def test_clock_fields_are_rejected_before_parser_normalization(self):
        for clock in ("24:00:00", "23:60:00", "23:59:60", "99:59:59"):
            for offset in ("Z", "+00:00", "-01:30"):
                with self.subTest(clock=clock, offset=offset), self.assertRaisesRegex(ValueError, "clock fields"):
                    admitted_time(f"2026-01-01T{clock}{offset}")
        self.assertEqual(admitted_time("2026-01-01T23:59:59Z"), time("2026-01-01T23:59:59Z"))

    def test_both_future_leaks_retained_and_profile_refused(self):
        for axis in ("known_at", "as_of"):
            record = E("future", observed=LATE if axis == "known_at" else "2025-01-01T00:00:00Z", valid="2025-01-01T00:00:00Z" if axis == "known_at" else LATE)
            req = Q(**{axis: EARLY})
            old = Memory(); old.ingest([record])
            self.assertEqual(old_read(old.query(req), req)["status"], "answered")
            state = InMemoryStorage(); new = AdmissibleMemory(state)
            before = deepcopy(state.state)
            with self.assertRaises(ValueError):
                new.ingest([record])
            self.assertEqual(state.state, before)

    def test_reject_all_event_time_fields_and_both_request_fields_before_mutation(self):
        for field in ("event_at", "published_at", "observed_at", "valid_from", "valid_to"):
            state = InMemoryStorage(); memory = AdmissibleMemory(state)
            record = E(); record[field] = LATE
            with self.subTest(field=field), self.assertRaises(ValueError):
                memory.ingest([E("good"), record])
            self.assertEqual(state.state, initial())
        memory = AdmissibleMemory(); memory.ingest([E()])
        ticket = memory.prepare(Q())
        for field in ("known_at", "as_of"):
            bad = Q(**{field: EARLY})
            for operation in (memory.query, memory.prepare, memory.export, lambda q: memory.finish(ticket, q)):
                state = deepcopy(memory.storage.storage.state)
                with self.assertRaises(ValueError):
                    operation(bad)
                self.assertEqual(memory.storage.storage.state, state)
        self.assertEqual(read(memory.finish(ticket, Q()), Q())["status"], "answered")

    def test_correction_import_and_reader_refuse_without_mutation(self):
        memory = AdmissibleMemory(); memory.ingest([E()])
        before = deepcopy(memory.storage.storage.state)
        replacement = E("r2", observed=LATE, supersedes=["r1"])
        with self.assertRaises(ValueError):
            memory.correct("r1", replacement)
        self.assertEqual(memory.storage.storage.state, before)
        payload = memory.export(Q()); payload["records"].append(E("bad", observed=LATE))
        destination = AdmissibleMemory()
        with self.assertRaises(ValueError):
            destination.import_state(payload)
        self.assertEqual(destination.storage.storage.state, initial())
        old = Memory(); old.ingest([E(observed=LATE, valid="2025-01-01T00:00:00Z")]);bundle = old.query(Q())
        with self.assertRaises(ValueError):
            read(bundle, Q())
        safe = memory.query(Q())
        with self.assertRaises(ValueError):
            read(safe, Q(as_of=EARLY))
        with self.assertRaises(ValueError):
            read(safe, Q(principal="other"))

    def test_existing_invalid_state_blocks_every_operation_without_purging(self):
        old = InMemoryStorage(); Memory(old).ingest([E(observed=LATE)])
        memory = AdmissibleMemory(old); before = deepcopy(old.state)
        for operation in (lambda: memory.ingest([E("new")]), lambda: memory.query(Q()), lambda: memory.prepare(Q()),
                          lambda: memory.finish("ticket", Q()), lambda: memory.export(Q()), lambda: memory.footprint(),
                          lambda: memory.correct("r1", E("r2", supersedes=["r1"])),
                          lambda: memory.import_state({"version":"0.1.0","policy":{},"records":[],"tombstones":[],"scope":{"tenant":"tenant-a","principal":"researcher","scope":"research","purpose":"benchmark"}}),
                          lambda: memory.delete({"tenant":"tenant-a","scope":"research"}), lambda: memory.revoke({"tenant":"tenant-a","scope":"research"})):
            with self.assertRaises(ValueError):
                operation()
            self.assertEqual(old.state, before)

    def test_invalid_json_state_does_not_delete_interrupted_files_or_create_lock(self):
        with tempfile.TemporaryDirectory(prefix="ai05-admission-") as directory:
            path = Path(directory) / "state.json"; owner = JsonStorage(path)
            state = initial(); state["records"]["r1"] = E(observed=LATE)
            path.write_bytes(encoded(state)); orphan = path.parent / (owner.prefix + "retained")
            orphan.write_text("invented interrupted source")
            before = {p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in path.parent.iterdir()}
            memory = AdmissibleMemory(owner)
            for operation in (lambda: memory.query(Q()), lambda: memory.delete({"tenant":"tenant-a","scope":"research"})):
                with self.assertRaises(ValueError):
                    operation()
                after = {p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in path.parent.iterdir()}
                self.assertEqual(before, after)

    def test_valid_json_reload_correction_and_deletion_barriers_preserved(self):
        with tempfile.TemporaryDirectory(prefix="ai05-admission-") as directory:
            path = Path(directory) / "state.json"
            first = AdmissibleMemory(JsonStorage(path));second = AdmissibleMemory(JsonStorage(path))
            first.ingest([E()]); ticket = first.prepare(Q())
            second.correct("r1", E("r2", facts={"setting":13}, supersedes=["r1"]))
            self.assertEqual(read(first.query(Q()), Q())["answer"], {"setting":13})
            with self.assertRaises(ValueError):
                first.finish(ticket, Q())
            second.delete({"tenant":"tenant-a","scope":"research"})
            self.assertEqual(read(first.query(Q()), Q())["status"], "abstain")
            self.assertEqual(first.footprint()["record_count"], 0)

    def test_safe_selection_and_reader_match_all_original_strategies(self):
        records = [E("old", facts={"setting":10}), E("now",facts={"setting":12},observed="2026-01-02T00:00:00.123456000Z",supersedes=["old"])]
        for strategy in ("structured", "recent", "full", "summary", "lexical"):
            old, new = Memory(), AdmissibleMemory();old.ingest(records);new.ingest(records)
            req = Q(strategy=strategy)
            a, b = old.query(req), new.query(req)
            a.pop("query_latency_ms");b.pop("query_latency_ms")
            self.assertEqual(a, b)
            self.assertEqual(old_read(a, req), read(b, req))

    def test_source_binding_and_no_network(self):
        with patch("temporal.BINDING_SHA256", "0"*64), self.assertRaises(ValueError):
            AdmissibleMemory()
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), patch("socket.getaddrinfo", side_effect=AssertionError("DNS forbidden")):
            memory=AdmissibleMemory();memory.ingest([E()])
            self.assertEqual(read(memory.query(Q()),Q())["status"],"answered")


if __name__ == "__main__":
    unittest.main()

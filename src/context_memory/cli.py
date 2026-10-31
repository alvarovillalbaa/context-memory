"""JSON CLI for trusted local operators; no network or provider calls."""

import argparse
import json
import sys
from .memory import Memory, read
from .storage import JsonStorage


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["demo", "ingest", "query", "correct", "revoke",
                                            "delete", "export", "import", "footprint"])
    parser.add_argument("--store", help="Managed local JSON state path")
    parser.add_argument("--input", help="JSON input path; stdin if omitted")
    parser.add_argument("--policy", help="JSON source-priority mapping path")
    args = parser.parse_args(argv)
    try:
        if args.operation == "demo":
            from .examples import example
            e, req = example()
            memory = Memory(source_priority={"approved": 10})
            memory.ingest([e])
            bundle = memory.query(req)
            result = {"bundle": bundle, "reader": read(bundle, req)}
        else:
            if not args.store:
                raise ValueError("--store is required")
            policy = json.load(open(args.policy)) if args.policy else {}
            memory = Memory(JsonStorage(args.store), policy)
            value = {} if args.operation == "footprint" else (
                json.load(open(args.input)) if args.input else json.load(sys.stdin))
            if args.operation == "query":
                bundle = memory.query(value)
                result = {"bundle": bundle, "reader": read(bundle, value)}
            elif args.operation == "correct":
                result = memory.correct(value["record_id"], value["replacement"])
            elif args.operation == "import":
                result = memory.import_state(value)
            elif args.operation == "footprint":
                result = memory.footprint()
            else:
                result = getattr(memory, args.operation)(value)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, sort_keys=True))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # Errors never echo arbitrary content supplied by the caller.
        print(json.dumps({"status": "error", "error_type": type(exc).__name__}), file=sys.stderr)
        return 2

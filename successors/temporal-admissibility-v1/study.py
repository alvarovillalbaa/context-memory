"""Source-bound exposed diagnostics and retained invented-story replay only."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from context_memory import Memory, InMemoryStorage
from context_memory.events import digest, time
from context_memory.examples import make_event as E, make_request as Q
from context_memory.memory import read as old_read
from experiments import study as original_study
from temporal import HERE, OWNER, PROFILE, AdmissibleMemory, admitted_time, source_binding


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_freeze():
    freeze = json.loads((HERE / "freeze.json").read_text())
    paths = {p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file()
             and p.suffix in {".py", ".json"} and p.name != "freeze.json"
             and "results" not in p.relative_to(HERE).parts}
    if paths != set(freeze["files"]):
        raise ValueError("Temporal source discovery differs from the freeze")
    for name, expected in freeze["files"].items():
        if sha(HERE / name) != expected:
            raise ValueError("Frozen temporal source changed: " + name)
    for name, expected in freeze["owner_inputs"].items():
        if sha(OWNER / name) != expected:
            raise ValueError("Frozen owner input changed: " + name)
    original = json.loads((OWNER / "protocols/freeze.json").read_text())
    for name, expected in original["files"].items():
        if sha(OWNER / name) != expected:
            raise ValueError("Original frozen source changed: " + name)
    source_binding()
    return freeze


def counterexamples():
    early = "2026-01-01T00:00:00.0000001Z"
    late = "2026-01-01T00:00:00.0000009Z"
    rows = []
    for axis in ("known_at", "as_of"):
        record = E("invented-future-" + axis, facts={"setting":99}, observed=late if axis == "known_at" else "2025-01-01T00:00:00Z",
                   valid="2025-01-01T00:00:00Z" if axis == "known_at" else late)
        req = Q(**{axis:early})
        old = Memory(); old.ingest([record]); bundle = old.query(req)
        state = InMemoryStorage(); new = AdmissibleMemory(state)
        before = digest(state.state)
        try:
            new.ingest([record])
        except ValueError as exc:
            denial = str(exc)
        else:
            raise ValueError("Profile admitted a lossy event")
        if before != digest(state.state):
            raise ValueError("Lossy input changed state")
        if old_read(bundle,req) != {"status":"answered","answer":{"setting":99}}:
            raise ValueError("Original analytic counterexample no longer reproduces")
        difference=Fraction(9,10**7)-Fraction(1,10**7)
        rows.append({"case":axis+"-future-leak","event":record,"request":req,"input_sha256":digest({"event":record,"request":req}),
                     "exact_decimal_fraction_difference_seconds":{"numerator":difference.numerator,"denominator":difference.denominator},
                     "legacy_datetime_values_equal":time(late)==time(early),"legacy_selected_ids":[r["id"] for r in bundle["items"]],
                     "legacy_reader":old_read(bundle,req),"profile_rejected":True,"profile_error":denial,
                     "state_before_sha256":before,"state_after_sha256":digest(state.state)})
    malformed="2026-01-01T00:00:00+00:60"
    try:
        admitted_time(malformed)
    except ValueError as exc:
        denial=str(exc)
    else:
        raise ValueError("Profile admitted malformed offset")
    rows.append({"case":"malformed-offset-minute","input":malformed,"legacy_parsed":time(malformed).isoformat(),"profile_rejected":True,"profile_error":denial})
    return rows


def replay():
    protocol=json.loads((OWNER/"protocols/study.json").read_text())
    rows=[]
    for stage in ("pilot","main"):
        retained=json.loads((OWNER/"results"/stage/"rows.json").read_text())
        dataset=json.loads((OWNER/"results"/stage/"dataset.json").read_text())
        # Retain the frozen generator, schedules, reader and all ablations.
        # Only the Memory class is replaced with the opt-in boundary.
        with patch.object(original_study,"Memory",AdmissibleMemory):
            _,actual,_,_=original_study.synth(stage,len(dataset),protocol)
        stable=lambda row:{k:v for k,v in row.items() if k not in {"latency_ms","deadline_overshoot"}}
        if [stable(r) for r in actual] != [stable(r) for r in retained]:
            raise ValueError("Retained invented-story outcome changed: "+stage)
        rows.append({"stage":stage,"stories":len(dataset),"rows":len(actual),"all_stable_rows_exact":True,
                     "retained_rows_sha256":sha(OWNER/"results"/stage/"rows.json"),
                     "stable_rows_sha256":digest([stable(r) for r in actual]),
                     "compared_fields":"All fields except host latency_ms and deadline_overshoot; no latency equivalence claimed"})
    return rows


def run():
    freeze=check_freeze()
    with patch("socket.socket",side_effect=AssertionError("network forbidden")),patch("socket.getaddrinfo",side_effect=AssertionError("DNS forbidden")):
        diagnostic=counterexamples();compatibility=replay()
    return {"profile":PROFILE,"source_freeze":freeze,"source_binding":source_binding(),"counterexamples":diagnostic,
            "synthetic_compatibility_replay":compatibility,"all_expected":True,"network_and_dns_denied":True,
            "old_source_and_outcomes_rewritten":False,"new_empirical_observations":0,"new_independent_confirmatory_units":0,
            "classification":"Retrospective exposed T2 integrity probes and retained invented-story replay; no public/personal data loaded",
            "claim_limits":["Strict temporal admissibility only; original supported selector/export semantics otherwise remain.",
                            "Trusted caller identity, source authority, stored-state authenticity and policy truth are not established.",
                            "Fixed-reader snapshots do not establish current-policy authorization after later mutations.",
                            "No arbitrary-fraction engine, latency SLA, physical erasure, new scientific confirmation or human audit."]}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.check == (args.out is not None):
        parser.error("Choose exactly --check or an explicit new --out")
    if args.check:
        check_freeze();print(json.dumps({"profile":PROFILE,"source_freeze_exact":True}));return
    if args.out.exists():
        parser.error("Refusing to overwrite temporal evidence")
    result=run();args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x") as stream:
        json.dump(result,stream,sort_keys=True,indent=2,allow_nan=False);stream.write("\n")
    print(json.dumps({"counterexamples":len(result["counterexamples"]),"replayed_rows":sum(r["rows"] for r in result["synthetic_compatibility_replay"]),"all_expected":True}))


if __name__=="__main__":
    main()

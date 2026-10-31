"""Entry point for a gitless, network-denied source export verification."""

import argparse
from pathlib import Path
import runpy
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--contracts-src", type=Path, required=True)
parser.add_argument("--dependency-site", type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
sys.path.extend([str(root), str(root / "src"), str(args.contracts_src.resolve()), str(args.dependency_site.resolve())])


def guard(name, arguments):
    if name in ["socket.connect", "socket.getaddrinfo", "socket.bind"]:
        raise RuntimeError("network disabled for source-export proof")


sys.addaudithook(guard)
runpy.run_path(str(root / "scripts/verify.py"), run_name="__main__")

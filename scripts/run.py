"""Run a verification script with an existing read-only validator dependency site."""

import argparse
from pathlib import Path
import runpy
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--dependency-site", type=Path, required=True)
parser.add_argument("script", type=Path)
parser.add_argument("arguments", nargs=argparse.REMAINDER)
args = parser.parse_args()
sys.path.append(str(args.dependency_site.resolve()))
sys.argv = [str(args.script), *args.arguments]
runpy.run_path(str(args.script), run_name="__main__")

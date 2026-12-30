"""Run the numbered scripts of python/ and R/ in order, and stop at the first one that fails.

    python run_all.py                  every step on the real data (needs data/raw)
    python run_all.py --synthetic      every step on simulated data, in separate folders
    python run_all.py --from 11        from script 11 on
    python run_all.py --only 11 18     these scripts only"""

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SYNTHETIC_ONLY = (0, 27)  # simulated data and the check that the models find their known gap


def steps(synthetic):
    """Script number and path of every step, in order; R/00_setup.R only holds the parameters."""
    scripts = [p for folder in ("python", "R") for p in (ROOT / folder).iterdir() if re.match(r"\d{2}_.*\.(py|R)$", p.name)]
    numbered = sorted((int(p.name[:2]), p) for p in scripts if p.name != "00_setup.R")
    return [(n, p) for n, p in numbered if synthetic or n not in SYNTHETIC_ONLY]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--synthetic", action="store_true", help="simulated data, in data/synthetic and output/synthetic")
    parser.add_argument("--from", dest="first", type=int, default=0, metavar="N", help="first script to run")
    parser.add_argument("--only", type=int, nargs="+", metavar="N", help="scripts to run")
    args = parser.parse_args()

    selected = [(n, p) for n, p in steps(args.synthetic) if n >= args.first and (args.only is None or n in args.only)]
    if not selected:
        sys.exit("no script matches")
    env = {**os.environ, "ESG_SYNTHETIC": "1" if args.synthetic else "0"}
    for _, path in selected:
        script = path.relative_to(ROOT)
        print(f"\n##### {script}", flush=True)
        start = time.time()
        command = [sys.executable if path.suffix == ".py" else "Rscript", str(script)]
        if subprocess.run(command, cwd=ROOT, env=env).returncode != 0:
            sys.exit(f"{script} failed")
        print(f"##### {script}: {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()

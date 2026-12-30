#!/usr/bin/env python3
"""Measure local memory search and source scanning on disposable synthetic repositories."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills/project-memory/scripts"))
import memory

SCAN = ROOT / "skills/onboard-codebase/scripts/scan_repo.py"


def benchmark(size: int, repeats: int) -> dict:
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)

        def run(*args):
            return subprocess.check_output(args, cwd=repo, timeout=120)

        run("git", "init", "-q")
        for n in range(size):
            code = (f"import module{n - 1}\n" if n else "") + f"def value():\n    return {n}\n"
            (repo / f"module{n}.py").write_text(code, encoding="utf-8")
        run("git", "add", ".")
        run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Fixture")
        state = memory.snapshot(repo)
        for n in range(size):
            data = memory.capture_payload({"kind": "lesson", "work": "work:benchmark", "topic": f"module{n}",
                                           "summary": f"Use fixture lookup{n} for this module."})
            memory.save(repo, data, state, {"snapshot": state["fingerprint"]})

        def measure(script, *args):
            durations = []
            for _ in range(repeats):
                start = time.perf_counter()
                raw = run(sys.executable, "-B", script, *args, "--compact")
                durations.append(time.perf_counter() - start)
                result = json.loads(raw)
                if args[0] == "search" and "lookup0" not in json.dumps(result["results"][0]):
                    raise RuntimeError("Oldest fixture did not rank first")
            return round(1000 * statistics.median(durations), 1)

        return {"files": size, "records": size, "repeats": repeats,
                "search_median_ms": measure(memory.__file__, "search", "lookup0"),
                "scan_median_ms": measure(SCAN, "scan")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[100, 1000])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if min(*args.sizes, args.repeats) < 1:
        parser.error("sizes and repeats must be positive")
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    for size in args.sizes:
        print(json.dumps(benchmark(size, args.repeats)), flush=True)

#!/usr/bin/env python3
"""Prints a per-case, per-grader summary of a `claude plugin eval --json` result.

Usage: python3 evals/summarize.py results.json [--failed]
"""

import json
import sys

data = json.load(open(sys.argv[1]))
failed_only = "--failed" in sys.argv
print(f"overall {data['aggregates'].get('overallScore')}  cost ${data.get('costUsd', 0):.2f}  {data.get('durationSeconds')}s")
for case in data["cases"]:
    runs = case["arms"]["with"]
    cost = sum(r.get("costUsd") or 0 for r in runs)
    print(f"\n{case['name']}  score {case['aggregates']['score']:.2f}  runs {len(runs)}  ${cost:.2f}  "
          f"turns {[r.get('turns') for r in runs]}  {[round(r.get('durationSeconds') or 0) for r in runs]}s")
    names = [g["name"] for g in runs[0]["graders"]] if runs and runs[0].get("graders") else []
    for name in names:
        results = [next((g for g in r["graders"] if g["name"] == name), {}) for r in runs]
        passes = sum(1 for g in results if g.get("passed"))
        if failed_only and passes == len(runs):
            continue
        print(f"  {'ok ' if passes == len(runs) else 'BAD'} {name}: {passes}/{len(runs)}  {results[0].get('explanation', '')[:120]}")
    for r in runs:
        if r.get("error"):
            print(f"  error: {str(r['error'])[:300]}")

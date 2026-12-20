#!/usr/bin/env python3
"""Append one step event to a job's trace log, JOB/trace.jsonl.

The dashboard's run debugger reads this file to show a timeline of each
tailoring or application run: which agent ran, on which model, how long it
took, what it read and wrote, and what went wrong.

Examples:
  trace.py JOB --run tailor --step posting-reader --status start --agent posting-reader --model sonnet
  trace.py JOB --run tailor --step posting-reader --status done --outputs posting.json,posting.md
  trace.py JOB --run tailor --step questions --status info --note "3 questions asked" --data '{"round": 1}'
  trace.py JOB --run apply --step form-page --status info --data '{"page": 2, "fields": [{"label": "Phone", "value": "...", "source": "application-data.md"}], "skipped": []}'

Statuses: start, done, error, info. A done or error event closes the most
recent start of the same step, and the dashboard shows the time between them.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

STATUSES = ("start", "done", "error", "info")


def split_list(value):
    return [p.strip() for p in value.split(",") if p.strip()] if value else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job_dir")
    ap.add_argument("--run", required=True, help="tailor, apply, score, cover-letter ...")
    ap.add_argument("--step", required=True)
    ap.add_argument("--status", required=True, choices=STATUSES)
    ap.add_argument("--agent")
    ap.add_argument("--model")
    ap.add_argument("--inputs", help="comma-separated paths, relative to the job folder where possible")
    ap.add_argument("--outputs", help="comma-separated paths")
    ap.add_argument("--note")
    ap.add_argument("--data", help="extra JSON object")
    a = ap.parse_args()

    if not os.path.isdir(a.job_dir):
        sys.exit(f"trace.py: no such job folder: {a.job_dir}")
    event = {
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "run": a.run,
        "step": a.step,
        "status": a.status,
    }
    for key in ("agent", "model", "note"):
        if getattr(a, key):
            event[key] = getattr(a, key)
    if a.inputs:
        event["inputs"] = split_list(a.inputs)
    if a.outputs:
        event["outputs"] = split_list(a.outputs)
    if a.data:
        try:
            event["data"] = json.loads(a.data)
        except json.JSONDecodeError as e:
            sys.exit(f"trace.py: --data is not valid JSON: {e}")
    with open(os.path.join(a.job_dir, "trace.jsonl"), "a") as f:
        f.write(json.dumps(event) + "\n")


if __name__ == "__main__":
    main()

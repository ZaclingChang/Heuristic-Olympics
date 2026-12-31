"""Rerun the film's selected attempts or the complete five-start records."""
import argparse
import json
import math
from pathlib import Path

from olympics.core.registry import make_event
from olympics.core.runner import run_attempt_isolated

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "events.json").read_text())


def check(event, controller, reference):
    seed = reference["seed"]
    _, result = run_attempt_isolated(make_event(event), f"{ROOT / controller}:SubmittedPolicy", seed)
    score = result.raw_score if math.isfinite(result.raw_score) else None
    actual = (bool(result.valid), score, bool(result.integrity_ok), [f.code for f in result.fouls])
    expected = (reference["valid"], reference["raw_score"], reference["integrity_ok"],
                [f["code"] for f in reference["fouls"]])
    if actual != expected or not result.integrity_ok:
        raise SystemExit(f"{event} seed {seed}: expected {expected}, got {actual}")
    mark = f"{score} {result.unit}" if result.valid else ", ".join(actual[-1]) or "invalid"
    print(f"{event:19} seed {seed:5}   {mark}   MATCH", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", choices=[*EVENTS, "all", "touch"])
    parser.add_argument("--five", action="store_true", help="include all five archived public starts")
    args = parser.parse_args()
    if args.event == "touch":
        if args.five:
            parser.error("touch is a paired development example on a single seed")
        for label, policy in [("open", "reach"), ("closed", "fist")]:
            record = json.loads((ROOT / f"evidence/swimming/paired/{label}.json").read_text())
            print(f"{label} fingers", flush=True)
            check("swimming", f"evidence/swimming/{policy}.py", record["attempt"])
        return
    for event in EVENTS if args.event == "all" else [args.event]:
        row = EVENTS[event]
        attempts = json.loads((ROOT / row["results"]).read_text())["attempts"]
        selected = next(a for a in attempts if a["seed"] == row["seed"])
        for attempt in attempts if args.five else [selected]:
            check(event, row["controller"], attempt)


if __name__ == "__main__":
    main()

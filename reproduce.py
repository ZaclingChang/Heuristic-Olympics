"""Reproduce film results, the swimming edit or the sprint comparisons."""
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


def sprint_comparison(full):
    folder = ROOT / "evidence/sprint"
    if full:
        print("a436 retrospective comparison", flush=True)
        for attempt in json.loads((folder / "a436-retest.json").read_text()):
            check("sprint_100m", "evidence/sprint/a436.py", attempt)
        for batch, policy in [("comparison", "evidence/sprint/reference.py"),
                              ("judge", "controllers/sprint_100m.py")]:
            print(policy, flush=True)
            for part in range(8):
                report = json.loads((folder / batch / f"part{part}.json").read_text())
                for attempt in report["attempts"]:
                    check("sprint_100m", policy, attempt)
    else:
        for log, policy in [("a436", "evidence/sprint/a436.py"),
                            ("regression", "controllers/sprint_100m.py")]:
            print(policy, flush=True)
            trials = (folder / f"{log}.jsonl").read_text().splitlines()
            run = next(r for r in map(json.loads, trials) if r["seed"] == 62055)
            check("sprint_100m", policy, dict(seed=run["seed"], valid=run["valid"],
                  integrity_ok=run["integrity"], raw_score=run["time"],
                  fouls=[{"code": code} for code in run["fouls"]]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", choices=[*EVENTS, "all", "touch", "sprint-pair", "sprint-32"])
    parser.add_argument("--five", action="store_true", help="include all five archived public starts")
    args = parser.parse_args()
    if args.five and args.event not in (*EVENTS, "all"):
        parser.error("--five requires an event ID or all")
    if args.event in ("sprint-pair", "sprint-32"):
        sprint_comparison(args.event == "sprint-32")
        return
    if args.event == "touch":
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

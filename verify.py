"""Verify local artifacts and recount the case studies without running physics."""
import hashlib
import json
from pathlib import Path

import numpy as np
from olympics.replay.format import read_olyr

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def rows(path):
    return [json.loads(line) for line in (ROOT / path).read_text().splitlines()]


def check_events():
    events = read("events.json")
    chapters = [c for c in read("docs/chapters.json") if "event" in c]
    assert len(events) == len(chapters) == 19
    assert list(events) == [c["event"] for c in chapters]
    for chapter in chapters:
        key = chapter["event"]
        info = events[key]
        for field in ("controller", "replay", "results"):
            assert digest(info[field]) == info[field + "_sha256"], info[field]
        header, frames = read_olyr(ROOT / info["replay"])
        report = read(info["results"])
        assert report["event_id"] == header["event"]["id"] == key
        assert len(frames) == header["timing"]["n_frames"] and np.isfinite(frames).all()
        assert len(report["attempts"]) == len({a["seed"] for a in report["attempts"]}) == 5
        assert header["seed"] == chapter["seed"] == info["seed"]
        run = next(a for a in report["attempts"] if a["seed"] == info["seed"])
        assert run["valid"] and run["integrity_ok"]
        assert header["result"]["valid"] and header["result"]["integrity_ok"]
        assert run["raw_score"] == header["result"]["raw_score"] == info["score"]
        assert run["unit"] == info["unit"] and chapter["local_result"] == f'{info["score"]} {info["unit"]}'
        assert sum(a["valid"] for a in report["attempts"]) == report["valid_attempts"]
    print("Verified 19 controllers, replays and film chapters against 95 archived attempts.")


def check_sprint():
    folder = Path("evidence/sprint")
    lock = read(folder / "lock.json")
    seeds = read(folder / "seeds.json")["seeds"]
    assert len(set(seeds)) == len(seeds) == 32
    assert digest(folder / "seeds.json") == read(folder / "precommit.json")["heldout_sha256"]
    assert lock["parent"] == digest(folder / "reference.py")
    assert lock["policy"] == digest("controllers/sprint_100m.py")
    before = rows(folder / "a436.jsonl")
    assert all(r["sha256"] == digest(folder / "a436.py") for r in before)
    failure = next(r for r in before if r["seed"] == 62055)
    assert not failure["valid"] and failure["fouls"] == ["FALL_DNF"]
    assert failure["metrics"]["max_x_reached_m"] == 6.843
    revised, = rows(folder / "regression.jsonl")
    assert revised["seed"] == 62055 and revised["sha256"] == lock["policy"]
    assert revised["valid"] and revised["time"] == 10.0045
    candidates = rows(folder / "c.jsonl")
    assert len(candidates) == 360 and candidates[321]["id"] == 321
    assert any(t["seed"] == 62055 for c in candidates for t in c["results"])
    selection = rows(folder / "selection.jsonl")
    assert [r["seed"] for r in selection] == list(range(62100, 62124))
    assert all(r["valid"] and r["integrity"] and r["sha256"] == lock["policy"] for r in selection)

    def batch(name):
        return [a for i in range(8) for a in read(folder / name / f"part{i}.json")["attempts"]]

    parent, early, final = batch("comparison"), read(folder / "a436-retest.json"), batch("judge")
    for group, count in [(parent, 31), (early, 32), (final, 30)]:
        assert [r["seed"] for r in group] == seeds
        assert all(r["integrity_ok"] and r["event_id"] == "sprint_100m" for r in group)
        assert sum(r["valid"] for r in group) == count
    gains = [a["raw_score"] - b["raw_score"] for a, b in zip(early, final) if b["valid"]]
    assert len(gains) == 30 and min(gains) > 0 and round(sum(gains) / len(gains), 5) == 0.47234
    assert [(i, r["fouls"][0]["code"]) for i, r in enumerate(final) if not r["valid"]] == [
        (6, "LANE_FOUL"), (30, "FALL_DNF")]
    print("Sprint: parent 31/32, a436 32/32, c321 30/32. Mean paired time saved: 0.47234 s.")


def check_cases():
    ski = Path("evidence/freestyle_skiing")
    early = rows(ski / "flip1.jsonl")
    assert len(early) == 128 and sum(r["valid"] for r in early) == 6
    assert early[0]["seed"] == 61000 and "left_hand" in early[0]["fouls"][0]["message"]
    pairs = [r for r in rows(ski / "timing.jsonl") if "open" in r and "impact" in r]
    assert len(pairs) == 44 and sum(r["impact"][1] > r["open"][6] for r in pairs) == 38
    trials = rows(ski / "verification.jsonl")
    assert [t["seed"] for t in trials] == list(range(61940, 61988))
    assert [t["seed"] for t in trials if not t["valid"]] == [61969]
    assert digest(ski / "selected.py") == digest("controllers/freestyle_skiing.py")
    print("Skiing: 38/44 angles underestimated, 47/48 valid in final development check.")

    swim = Path("evidence/swimming")
    actions = []
    for name, source in [("open", "reach"), ("closed", "fist")]:
        record = read(swim / f"paired/{name}.json")
        path = swim / f"paired/{name}.npz"
        assert digest(path) == record["data_sha256"]
        assert digest(swim / f"{source}.py") == record["policy"]
        with np.load(ROOT / path) as trace:
            assert int(trace["seed"]) == record["attempt"]["seed"] == 61807
            actions.append(trace["actions"])
        assert hashlib.sha256(actions[-1].tobytes()).hexdigest() == record["actions_sha256"]
    assert digest(swim / "fist.py") == digest("controllers/swimming.py")
    original = (ROOT / swim / "reach.py").read_text().splitlines()
    revised = (ROOT / swim / "fist.py").read_text().splitlines()
    assert original == revised[:45] + revised[47:]
    i, j = np.where(actions[0][:len(actions[1])] != actions[1])
    assert i.min() == 851 and set(j[i == 851]) == {25, 26, 27, 28, 39, 40, 41, 42}
    for name, count in [("reach", 4), ("touch", 6)]:
        batch = [r for r in rows(swim / f"{name}.jsonl") if 61806 <= r["seed"] <= 61811]
        assert [r["seed"] for r in batch] == list(range(61806, 61812))
        assert sum(r["valid"] for r in batch) == count
    print("Swimming: 851 identical commands, then eight finger joints differ. Finishes: 4/6 and 6/6.")

    tri = Path("evidence/triathlon")
    assert digest(tri / "parents/cycle.py") == digest("controllers/cycling.py")
    assert digest(tri / "relay5.py") == digest("controllers/triathlon.py")
    for name, start, count in [("validation", 61860, 14), ("final", 61910, 16)]:
        batch = rows(tri / f"{name}.jsonl")
        assert [r["seed"] for r in batch] == list(range(start, start + 16))
        assert sum(r["valid"] for r in batch) == count
    print("Triathlon: 14/16 and 16/16 on different batches.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable the evidence checks.")
    check_events()
    check_sprint()
    check_cases()

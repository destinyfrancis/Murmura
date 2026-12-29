"""Decide whether a simulation deserves trust, compare versions, keep the score."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import murmura_play as play
from murmura_case import CaseError, read_json, require, text, write_json

CLEAR_GAP = 0.5  # average-stance gap below which options are called too close
MIN_SOURCED = 0.5  # share of traits that must come from the user's material
MIN_ANSWERING = 0.5  # share of answers that must be caused by someone else's words
MIN_PERSONA_GAP = 0.5  # how far the material must move a first reaction; asking twice moves it 0.2 on average
SECRET_WINDOW = 12  # characters of a secret repeated by someone else that count as a leak
ENOUGH_CHECKS = 10
VERDICTS = ("right", "wrong", "unclear")
GATE = ("profile", "interaction", "information", "persona")


def _all_beats(run: Path, case: dict[str, Any], version: str) -> list[tuple[str, int, dict[str, Any]]]:
    return [
        (scene["id"], beat, play.beat_record(run, version, scene["id"], beat))
        for scene in case["scenes"]
        for beat in range(1, len(scene["beats"]) + 1)
    ]


def _item(code: str, good: bool | None, value: Any = "") -> dict[str, Any]:
    return {"code": code, "status": "untested" if good is None else "pass" if good else "fail", "value": value}


def _profile(case: dict[str, Any]) -> dict[str, Any]:
    traits = [t for p in case["people"] if p["played_by"] == "agent" for t in p["traits"]]
    share = sum(bool(t["from"]) for t in traits) / len(traits) if traits else 0.0
    return _item("profile", share >= MIN_SOURCED, round(share, 2))


def _interaction(run: Path, case: dict[str, Any]) -> dict[str, Any]:
    answers = caused = 0
    users = {p["id"] for p in case["people"] if p["played_by"] == "user"}
    for version in case["versions"]:
        for scene, beat, _ in _all_beats(run, case, version["id"]):
            for person, turn in play.spoken(run, version["id"], scene, beat).items():
                views = play.experience(run, case, version["id"], scene, beat, person)
                heard = "\n".join(views[-1]["heard"])  # this scene only; a new scene may start with its own events
                if heard and person not in users:
                    answers += 1
                    caused += play.quotes(turn["because"], heard)
    share = caused / answers if answers else 0.0
    return _item("interaction", share >= MIN_ANSWERING, round(share, 2))


def _windows(value: str) -> set[str]:
    clean = play.squash(value)
    return {clean[i : i + SECRET_WINDOW] for i in range(len(clean) - SECRET_WINDOW + 1)}


def _leaks(run: Path, case: dict[str, Any], version: str) -> list[str]:
    """People whose secret was repeated by someone who had no way to know it."""
    leaked = []
    for owner in case["people"]:
        secret = _windows(owner["secret"])
        for scene, beat, _ in _all_beats(run, case, version):
            for person, turn in play.spoken(run, version, scene, beat).items():
                hits = secret & _windows(turn["says"])
                if person == owner["id"] or not hits:
                    continue
                known = _windows(play.actor_prompt(run, version, scene, beat, person))
                if hits - known:
                    leaked.append(owner["id"])
    return leaked


def _information(run: Path, case: dict[str, Any]) -> dict[str, Any]:
    ids = [v["id"] for v in case["versions"]]
    solo = any(record["mode"] == "solo" for v in ids for _, _, record in _all_beats(run, case, v))
    leaks = sorted({person for v in ids for person in _leaks(run, case, v)})
    return _item("information", not solo and not leaks, "solo" if solo else ", ".join(leaks))


def _expected(options: list[dict[str, Any]]) -> float:
    return sum(o["chance"] * o["stance"] for o in options) / sum(o["chance"] for o in options)


def _persona(run: Path, case: dict[str, Any]) -> dict[str, Any]:
    gaps = []
    for person in play.probe_people(case):
        plain = read_json(play.probe_path(run, person))["options"]
        first = play.own_turns(run, case, case["versions"][0]["id"], person)[0]
        record = play.beat_record(run, case["versions"][0]["id"], first["scene"], first["beat"])
        gaps.append(abs(_expected(record["replies"][person]["options"]) - _expected(plain)))
    return _item("persona", bool(gaps) and max(gaps) >= MIN_PERSONA_GAP, round(max(gaps, default=0.0), 1))


def _paths(run: Path, case: dict[str, Any]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    speakers = [p["id"] for p in case["people"]]
    return {v["id"]: {p: play.own_turns(run, case, v["id"], p) for p in speakers} for v in case["versions"]}


def _finals(paths: dict[str, Any]) -> dict[str, dict[str, int]]:
    return {v: {p: turns[-1]["stance"] for p, turns in people.items() if turns} for v, people in paths.items()}


def _turning_points(paths: dict[str, Any]) -> list[dict[str, Any]]:
    changes = []
    for version, people in paths.items():
        for person, turns in people.items():
            for before, after in zip(turns, turns[1:]):
                if before["stance"] != after["stance"]:
                    where = {"version": version, "person": person, "scene": after["scene"], "beat": after["beat"]}
                    moved = {"from": before["stance"], "to": after["stance"], "because": after["because"]}
                    changes.append({**where, **moved})
    return sorted(changes, key=lambda c: -abs(c["to"] - c["from"]))[:5]


def _sign(value: int) -> int:
    return (value > 0) - (value < 0)


def _firm(case: dict[str, Any], finals: dict[str, dict[str, int]]) -> dict[str, bool]:
    if len(finals) < 2 or case["versions"][0]["kind"] != "reading":
        return {}
    people = next(iter(finals.values()))
    return {p: len({_sign(ends[p]) for ends in finals.values()}) == 1 for p in people}


def _ranking(case: dict[str, Any], finals: dict[str, dict[str, int]]) -> dict[str, Any] | None:
    if len(finals) < 2 or case["versions"][0]["kind"] != "option":
        return None
    options = [{"id": v, "average": sum(e.values()) / len(e), "lowest": min(e.values())} for v, e in finals.items()]
    ordered = sorted(options, key=lambda o: (-o["average"], -o["lowest"]))
    return {"options": ordered, "clear": ordered[0]["average"] - ordered[1]["average"] >= CLEAR_GAP}


def analyse(run: Path) -> dict[str, Any]:
    run = Path(run)
    require(play.next_step(run)["action"] not in ("play", "probe"), "the simulation is not finished; run 'next'")
    case = play.load_case(run)
    paths = _paths(run, case)
    finals = _finals(paths)
    firm = _firm(case, finals)
    outcome = run / "outcome.json"
    checks = [
        _profile(case),
        _interaction(run, case),
        _information(run, case),
        _persona(run, case),
        _item("versions", all(firm.values()) if firm else None),
        _item("reality", True if outcome.exists() else None),
    ]
    first = finals[case["versions"][0]["id"]]
    return {
        "qualified": all(c["status"] == "pass" for c in checks if c["code"] in GATE),
        "checks": checks,
        "finals": finals,
        "firm": firm,
        "ranking": _ranking(case, finals),
        "turning_points": _turning_points(paths),
        "guess": {"different": sum(case["first_guess"][p] != s for p, s in first.items()), "total": len(first)},
    }


# ── Finish and learn ─────────────────────────────────────────────────────────


def _sentences(raw: dict[str, Any], field: str) -> list[str]:
    value = raw.get(field, [])
    valid = isinstance(value, list) and len(value) <= 5 and all(isinstance(v, str) and v.strip() for v in value)
    require(valid, f"final: '{field}' must be a list of up to 5 sentences")
    return value


def _prediction(raw: Any) -> dict[str, str]:
    require(isinstance(raw, dict), "predictions: each one must be an object")
    try:
        due = date.fromisoformat(str(raw.get("check_by"))).isoformat()
    except ValueError:
        raise CaseError("predictions: 'check_by' must be a date like 2027-04-01") from None
    return {"text": text(raw, "text", "predictions"), "check_by": due}


def finish_run(run: Path, raw: Any) -> None:
    action = play.next_step(run)["action"]
    require(action not in ("play", "probe"), "the simulation is not finished; run 'next' to see what is left")
    require(action == "finish", "this simulation already has a report")
    require(isinstance(raw, dict), "final: must be a JSON object")
    predictions = raw.get("predictions")
    require(isinstance(predictions, list) and 1 <= len(predictions) <= 3, "final: give 1 to 3 'predictions'")
    final = {
        "summary": text(raw, "summary", "final"),
        "patterns": _sentences(raw, "patterns"),
        "try_next": _sentences(raw, "try_next"),
        "revised_text": text(raw, "revised_text", "final", required=False),
        "predictions": [_prediction(p) for p in predictions],
    }
    write_json(Path(run) / "final.json", final)


def record_outcome(run: Path, verdicts: list[str], note: str) -> None:
    action = play.next_step(run)["action"]
    require(action != "done", "the outcome is already recorded")
    require(action == "outcome", "finish the simulation before recording what happened")
    expected = len(read_json(Path(run) / "final.json")["predictions"])
    valid = len(verdicts) == expected and all(v in VERDICTS for v in verdicts)
    require(valid, f"give {expected} result(s), each one of: {', '.join(VERDICTS)}")
    write_json(Path(run) / "outcome.json", {"verdicts": verdicts, "note": note, "checked": date.today().isoformat()})


def finished_runs(root: Path) -> list[Path]:
    """Folders with a report, newest first. Names starting with _ hold working files."""
    return sorted((f.parent for f in Path(root).glob("*/final.json") if f.parent.name[0] != "_"), reverse=True)


def track_record(root: Path) -> dict[str, Any]:
    counts, waiting = dict.fromkeys(VERDICTS, 0), 0
    for run in finished_runs(root):
        if not (run / "outcome.json").exists():
            waiting += len(read_json(run / "final.json")["predictions"])
            continue
        for verdict in read_json(run / "outcome.json")["verdicts"]:
            counts[verdict] += 1
    return {**counts, "waiting": waiting, "enough": counts["right"] + counts["wrong"] >= ENOUGH_CHECKS}

#!/usr/bin/env python3
"""Command line for the murmura skill. Needs Python 3.9+ and nothing else."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import murmura_check as check  # noqa: E402
import murmura_pages as pages  # noqa: E402
import murmura_play as play  # noqa: E402
from murmura_case import CaseError, read_json  # noqa: E402


def _files(run: Path, name: str, prompt: str) -> dict[str, str]:
    """Write one prompt and say where its reply belongs."""
    asked, answer = run / "prompts" / f"{name}.md", run / "replies" / f"{name}.json"
    for path in (asked, answer):
        path.parent.mkdir(exist_ok=True)
    ending = (
        "\nIf you can write files, save only the JSON object to this path and then reply with the word done:\n"
        f"{answer}\n"
        "If you cannot write files, reply with only the JSON object.\n"
    )
    asked.write_text(prompt + ending, encoding="utf-8")
    return {"prompt": str(asked), "reply": str(answer)}


def _speaker(run: Path, case: dict[str, Any], job: dict[str, Any], person: str) -> dict[str, str]:
    name = f"{job['version']}-{job['scene']}-{job['beat']}-{person}"
    prompt = play.actor_prompt(run, job["version"], job["scene"], job["beat"], person)
    files = _files(run, name, prompt)
    played_by = next(p["played_by"] for p in case["people"] if p["id"] == person)
    return {**files, "played_by": "user"} if played_by == "user" else files


def _step(run: Path) -> dict[str, Any]:
    step, case = play.next_step(run), play.load_case(run)
    if step["action"] == "play":
        jobs = [{**job, "speakers": {p: _speaker(run, case, job, p) for p in job["speakers"]}} for job in step["jobs"]]
        return {"run": str(run), "action": "play", "calls_left": play.calls_left(run), "jobs": jobs}
    if step["action"] == "probe":
        people = {p: _files(run, f"probe-{p}", play.probe_prompt(run, p)) for p in step["people"]}
        return {"run": str(run), "action": "probe", "calls_left": len(people), "people": people}
    return {"run": str(run), **step}


def _collect(run: Path, names: dict[str, str], problems: list[str]) -> dict[str, Any]:
    """Read the reply files that are there; note the others so all can be fixed in one go."""
    found = {}
    for person, name in names.items():
        try:
            found[person] = read_json(run / "replies" / f"{name}.json")
        except CaseError as exc:
            problems.append(f"{person}: {exc}")
    return found


def _record(run: Path, mode: str) -> dict[str, Any]:
    step, problems = play.next_step(run), []
    for job in step.get("jobs", []):
        place = (job["version"], job["scene"], job["beat"])
        names = {p: "-".join(map(str, (*place, p))) for p in job["speakers"]}
        replies = _collect(run, names, problems)
        if len(replies) == len(names):
            try:
                play.record_beat(run, *place, replies, mode)
            except CaseError as exc:
                problems.append(f"{job['version']}: {exc}")
    for person, raw in _collect(run, {p: f"probe-{p}" for p in step.get("people", [])}, problems).items():
        try:
            play.record_probe(run, person, raw)
        except CaseError as exc:
            problems.append(str(exc))
    if problems:
        raise CaseError(
            "some replies need another try; the rest are saved. Run 'next' to see everyone still to ask:\n"
            + "\n".join(problems)
        )
    return _step(run)


def _finish(run: Path, final: Path) -> dict[str, Any]:
    check.finish_run(run, read_json(final))
    report, index = pages.write_report(run), pages.write_index(run.parent)
    return {"report": str(report), "index": str(index), "qualified": check.analyse(run)["qualified"]}


def _outcome(run: Path, verdicts: list[str], note: str) -> dict[str, Any]:
    check.record_outcome(run, verdicts, note)
    pages.write_report(run)
    pages.write_index(run.parent)
    return check.track_record(run.parent)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("simulations"), help="where simulations are kept")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new", help="start from a case file").add_argument("file", type=Path)
    commands.add_parser("score", help="show the track record")
    texts = {
        "next": "show what to do next and write the prompts",
        "record": "check and save the waiting replies",
        "scene": "open a later scene in a way that follows from events",
        "result": "show the counted result and the quality checks",
        "finish": "save the advice and write the report",
        "outcome": "record what really happened",
        "what-if": "branch from a scene with one thing changed",
    }
    subs = {name: commands.add_parser(name, help=text) for name, text in texts.items()}
    for sub in subs.values():
        sub.add_argument("run", type=Path)
    subs["record"].add_argument("--mode", choices=("isolated", "solo"), required=True)
    for name in ("scene", "what-if"):
        subs[name].add_argument("--version", required=True)
        subs[name].add_argument("--scene", required=True)
    subs["scene"].add_argument("opening")
    subs["finish"].add_argument("file", type=Path)
    subs["what-if"].add_argument("file", type=Path)
    subs["outcome"].add_argument("verdicts", nargs="+", metavar="right|wrong|unclear")
    subs["outcome"].add_argument("--note", default="")
    return parser


def _run(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "new":
        return _step(play.create_run(read_json(args.file), args.root).resolve())
    if args.command == "score":
        return check.track_record(args.root)
    run = args.run.resolve()
    if args.command == "record":
        return _record(run, args.mode)
    if args.command == "result":
        return check.analyse(run)
    if args.command == "finish":
        return _finish(run, args.file)
    if args.command == "outcome":
        return _outcome(run, args.verdicts, args.note)
    if args.command == "what-if":
        return _step(play.what_if(run, args.version, args.scene, read_json(args.file)))
    if args.command == "scene":
        play.stage_scene(run, args.version, args.scene, args.opening)
    return _step(run)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(_run(_parser().parse_args()), ensure_ascii=False, indent=2))
    except CaseError as exc:
        print(f"Problem: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

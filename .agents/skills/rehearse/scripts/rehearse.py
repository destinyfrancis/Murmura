#!/usr/bin/env python3
"""Command line for the rehearse skill. Needs Python 3.9+ and nothing else."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rehearse_engine as engine  # noqa: E402
import rehearse_report as report  # noqa: E402


def _show(data: dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _step(run: Path) -> dict[str, Any]:
    """Return the next step, writing one prompt file per person when it is time to play."""
    step = engine.next_step(run)
    if step["action"] != "play":
        return {"run": str(run), **step}
    jobs = []
    for job in step["jobs"]:
        prompts = {}
        for persona in job["personas"]:
            path = run / "prompts" / f"{job['option']}-{step['round']}-{persona}.md"
            path.parent.mkdir(exist_ok=True)
            path.write_text(engine.persona_prompt(run, job["option"], step["round"], persona), encoding="utf-8")
            prompts[persona] = str(path)
        jobs.append({"option": job["option"], "prompts": prompts})
    return {"run": str(run), "action": "play", "round": step["round"], "jobs": jobs}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("rehearsals"), help="where rehearsals are kept")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new", help="start from a setup file").add_argument("setup", type=Path)
    commands.add_parser("next", help="show what to do next").add_argument("run", type=Path)
    record = commands.add_parser("record", help="save one round for one option")
    record.add_argument("run", type=Path)
    record.add_argument("--option", required=True)
    record.add_argument("--round", type=int, required=True)
    record.add_argument("--mode", choices=("isolated", "solo"), required=True)
    record.add_argument("replies", type=Path)
    commands.add_parser("result", help="show the counted result").add_argument("run", type=Path)
    finish = commands.add_parser("finish", help="save advice and write the report")
    finish.add_argument("run", type=Path)
    finish.add_argument("final", type=Path)
    outcome = commands.add_parser("outcome", help="record what really happened")
    outcome.add_argument("run", type=Path)
    outcome.add_argument("verdicts", nargs="+", metavar="right|wrong|unclear")
    outcome.add_argument("--note", default="")
    commands.add_parser("ledger", help="show the track record")
    return parser


def _run(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "new":
        return _step(engine.create_run(engine.read_json(args.setup), args.root).resolve())
    if args.command == "ledger":
        return engine.ledger(args.root)
    run = args.run.resolve()
    if args.command == "record":
        engine.record_round(run, args.option, args.round, engine.read_json(args.replies), args.mode)
    elif args.command == "result":
        return engine.analyse(run)
    elif args.command == "finish":
        engine.finish_run(run, engine.read_json(args.final))
        return {"run": str(run), "report": str(report.write_report(run))}
    elif args.command == "outcome":
        engine.record_outcome(run, args.verdicts, args.note)
        report.write_report(run)
        return engine.ledger(run.parent)
    return _step(run)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        _show(_run(_parser().parse_args()))
    except engine.RehearseError as exc:
        print(f"Problem: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Shared case builders for the simulation tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".agents" / "skills" / "murmura" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

import murmura_play as play  # noqa: E402

OPENING = "Sunday night. The dishes are still in the sink."


def make_case(**changes) -> dict:
    base = {
        "title": "Dishes again",
        "language": "en",
        "kind": "marriage",
        "adults_only": True,
        "question": "Will this argument ever change?",
        "issue": "sharing the housework",
        "facts": [
            {"id": "f1", "text": "They have two jobs and one child.", "status": "fact", "known_by": ["ann", "bob"]},
            {"id": "f2", "text": "Ann feels ignored.", "status": "feeling", "known_by": ["ann"]},
            {"id": "f3", "text": "Why Bob goes quiet.", "status": "unknown", "known_by": []},
        ],
        "people": [
            {
                "id": "ann",
                "name": "Ann",
                "role": "wife",
                "goal": "wants a fair split",
                "secret": "has looked at renting a flat",
                "traits": [{"text": "raises problems at once", "from": ["f2"]}],
            },
            {
                "id": "bob",
                "name": "Bob",
                "role": "husband",
                "goal": "wants a calm evening",
                "secret": "is afraid of losing his job",
                "traits": [{"text": "goes quiet under pressure", "from": ["f1"]}],
            },
        ],
        "scenes": [
            {"id": "s1", "title": "The sink", "opening": OPENING, "beats": [["ann"], ["bob"]]},
            {"id": "s2", "title": "Next day", "opening": "Monday, on the phone.", "beats": [["bob"], ["ann"]]},
        ],
        "versions": [{"id": "neutral", "label": "As described", "kind": "reading"}],
        "first_guess": {"ann": -1, "bob": 0},
    }
    return {**base, **changes}


def option(stance: int = 0, says: str = "Hm.", chance: int = 100, because: str = "", **extra) -> dict:
    return {"chance": chance, "says": says, "does": "", "thinks": "", "stance": stance, "because": because, **extra}


def reply(*options: dict) -> dict:
    return {"options": list(options) or [option()]}


@pytest.fixture()
def run(tmp_path: Path) -> Path:
    return play.create_run(make_case(), tmp_path)


def play_all(run: Path, version: str = "neutral", mode: str = "isolated") -> None:
    """Ann attacks, Bob withdraws because of her words, then softens."""
    play.record_beat(run, version, "s1", 1, {"ann": reply(option(-2, "You never help."))}, mode)
    play.record_beat(run, version, "s1", 2, {"bob": reply(option(-1, "Not now.", because="You never help"))}, mode)
    play.record_beat(run, version, "s2", 1, {"bob": reply(option(1, "I was wrong.", because="You never help"))}, mode)
    play.record_beat(run, version, "s2", 2, {"ann": reply(option(1, "Thank you.", because="I was wrong"))}, mode)


def probe_all(run: Path, stance: int = 2) -> None:
    for person in ("ann", "bob"):
        play.record_probe(run, person, reply(option(stance)))


FINAL = {
    "summary": "They can repair when Bob names it first.",
    "patterns": ["Attack, then silence"],
    "try_next": ["Bob opens with one sentence"],
    "revised_text": "",
    "predictions": [{"text": "They talk about it before Friday", "check_by": "2027-04-01"}],
}

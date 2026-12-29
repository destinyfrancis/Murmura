"""Read and check a simulation case: the material, the people and the scenes."""

from __future__ import annotations

import json
import re
import secrets
from datetime import date
from pathlib import Path
from typing import Any

LANGUAGES = {"zh-HK": "Hong Kong Traditional Chinese, in the everyday spoken style people use", "en": "English"}
KINDS = ("love", "marriage", "work", "business", "message", "story")
ADULTS_ONLY = ("love", "marriage")
# Did not beat one direct answer in the blind test described in docs/evaluation.md.
EXPERIMENTAL = ("love", "marriage", "work", "message", "story")
MAX_TEXT = 20_000
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,30}")


class CaseError(ValueError):
    """A problem the host agent can fix; the message says how."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CaseError(message)


def text(data: dict[str, Any], field: str, where: str, required: bool = True) -> str:
    value = data.get(field, "")
    require(isinstance(value, str), f"{where}: '{field}' must be text")
    require(bool(value.strip()) or not required, f"{where}: '{field}' is empty")
    require(len(value) <= MAX_TEXT, f"{where}: '{field}' is longer than {MAX_TEXT} characters")
    return value.strip()


def is_stance(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and -2 <= value <= 2


def read_json(path: Path) -> Any:
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise CaseError(f"file not found: {path}") from None
    fenced = re.fullmatch(r"\s*```(?:json)?\s*\n(.*)\n```\s*", raw, re.DOTALL)
    try:
        return json.loads(fenced.group(1) if fenced else raw)
    except json.JSONDecodeError as exc:
        raise CaseError(f"{path} is not valid JSON: {exc}") from None


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    pending.replace(path)


def _items(raw: Any, field: str, low: int, high: int) -> list[dict[str, Any]]:
    valid = isinstance(raw, list) and low <= len(raw) <= high and all(isinstance(i, dict) for i in raw)
    require(valid, f"case: '{field}' must be a list of {low} to {high} objects")
    ids = [item.get("id") for item in raw]
    for item_id in ids:
        good = isinstance(item_id, str) and bool(_ID.fullmatch(item_id))
        require(good, f"{field}: id {item_id!r} may only use letters, digits, - and _")
    require(len({i.lower() for i in ids}) == len(ids), f"{field}: every id must be different")
    return raw


def _known(raw: Any, allowed: set[str], where: str) -> list[str]:
    require(isinstance(raw, list) and all(isinstance(i, str) for i in raw), f"{where}: must be a list of ids")
    odd = sorted(set(raw) - allowed)
    require(not odd, f"{where}: unknown id {', '.join(odd)}")
    return list(raw)


def _texts(raw: Any, allowed: set[str], where: str) -> dict[str, str]:
    require(isinstance(raw, dict), f"{where}: must be an object of id to text")
    _known(list(raw), allowed, where)
    return {key: text(raw, key, where) for key in raw}


def _fact(raw: dict[str, Any], people: set[str]) -> dict[str, Any]:
    where = f"facts/{raw['id']}"
    status = raw.get("status")
    require(status in ("fact", "feeling", "unknown"), f"{where}: 'status' must be fact, feeling or unknown")
    known_by = _known(raw.get("known_by", []), people, f"{where}/known_by")
    require(
        status != "unknown" or not known_by, f"{where}: an unknown cannot be known by anyone; explore it in versions"
    )
    return {"id": raw["id"], "text": text(raw, "text", where), "status": status, "known_by": known_by}


def _person(raw: dict[str, Any], facts: set[str]) -> dict[str, Any]:
    where = f"people/{raw['id']}"
    traits = raw.get("traits", [])
    require(isinstance(traits, list) and all(isinstance(t, dict) for t in traits), f"{where}: 'traits' must be a list")
    played_by = raw.get("played_by", "agent")
    require(played_by in ("agent", "user"), f"{where}: 'played_by' must be agent or user")
    return {
        "id": raw["id"],
        **{field: text(raw, field, where) for field in ("name", "role", "goal")},
        "secret": text(raw, "secret", where, required=False),
        "traits": [
            {"text": text(t, "text", where), "from": _known(t.get("from", []), facts, f"{where}/traits")}
            for t in traits
        ],
        "played_by": played_by,
    }


def _scene(raw: dict[str, Any], people: set[str]) -> dict[str, Any]:
    where = f"scenes/{raw['id']}"
    beats = raw.get("beats")
    require(isinstance(beats, list) and 1 <= len(beats) <= 12, f"{where}: 'beats' must list 1 to 12 turns")
    checked = [_known(beat, people, f"{where}/beats") for beat in beats]
    require(all(b and len(set(b)) == len(b) for b in checked), f"{where}: each beat needs different speakers")
    hears = raw.get("hears", {})
    require(isinstance(hears, dict), f"{where}: 'hears' must be an object of listener to speakers")
    _known(list(hears), people, f"{where}/hears")
    return {
        "id": raw["id"],
        "title": text(raw, "title", where),
        "opening": text(raw, "opening", where),
        "private": _texts(raw.get("private", {}), people, f"{where}/private"),
        "beats": checked,
        "hears": {k: _known(v, people, f"{where}/hears/{k}") for k, v in hears.items()},
    }


def check_version(raw: Any, people: set[str], scenes: set[str]) -> dict[str, Any]:
    named = isinstance(raw, dict) and isinstance(raw.get("id"), str) and bool(_ID.fullmatch(raw["id"]))
    require(named, "versions: each needs a simple 'id'")
    where = f"versions/{raw['id']}"
    require(raw.get("kind") in ("reading", "option"), f"{where}: 'kind' must be reading or option")
    return {
        "id": raw["id"],
        "label": text(raw, "label", where),
        "kind": raw["kind"],
        "people": _texts(raw.get("people", {}), people, f"{where}/people"),
        "openings": _texts(raw.get("openings", {}), scenes, f"{where}/openings"),
    }


def check_case(raw: Any) -> dict[str, Any]:
    """Return a clean copy of the case, or raise CaseError naming the field to fix."""
    require(isinstance(raw, dict), "case: must be a JSON object")
    require(raw.get("kind") in KINDS, f"case: 'kind' must be one of {', '.join(KINDS)}")
    language = raw.get("language", "zh-HK")
    require(language in LANGUAGES, f"case: 'language' must be one of {', '.join(LANGUAGES)}")
    adults = raw["kind"] not in ADULTS_ONLY or raw.get("adults_only") is True
    require(adults, "case: 'adults_only' must be true; couples are only simulated when everyone played is an adult")
    people = _items(raw.get("people"), "people", 2, 8)
    ids = {p["id"] for p in people}
    facts = [_fact(f, ids) for f in _items(raw.get("facts"), "facts", 1, 60)]
    scenes = [_scene(s, ids) for s in _items(raw.get("scenes"), "scenes", 1, 6)]
    versions = _items(raw.get("versions"), "versions", 1, 4)
    require(len({v.get("kind") for v in versions}) == 1, "versions: use only readings or only options in one case")
    guess = raw.get("first_guess")
    complete = isinstance(guess, dict) and set(guess) == ids and all(is_stance(v) for v in guess.values())
    require(complete, "case: 'first_guess' needs a final stance from -2 to 2 for every person")
    seed = raw.get("seed", secrets.randbits(32))
    require(isinstance(seed, int), "case: 'seed' must be a whole number")
    return {
        **{field: text(raw, field, "case") for field in ("title", "question", "issue")},
        "kind": raw["kind"],
        "language": language,
        "facts": facts,
        "people": [_person(p, {f["id"] for f in facts}) for p in people],
        "scenes": scenes,
        "versions": [check_version(v, ids, {s["id"] for s in scenes}) for v in versions],
        "first_guess": guess,
        "seed": seed,
        "created": date.today().isoformat(),
    }


def find(items: list[dict[str, Any]], item_id: str, label: str) -> dict[str, Any]:
    for item in items:
        if item["id"] == item_id:
            return item
    raise CaseError(f"unknown {label} '{item_id}'; use one of {', '.join(i['id'] for i in items)}")

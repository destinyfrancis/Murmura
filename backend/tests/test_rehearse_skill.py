"""Tests for the no-API-key `rehearse` agent skill (stdlib only, no database)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".agents" / "skills" / "rehearse"
SCRIPTS = SKILL / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import rehearse_engine as engine  # noqa: E402
import rehearse_report as report  # noqa: E402

TEXT_A = "From 1 March the monthly fee rises 15%."
TEXT_B = "From 1 March the fee rises 15%. Current members keep the old price for 6 months."


def make_setup(**changes) -> dict:
    base = {
        "title": "Gym price rise",
        "language": "en",
        "question": "Which notice loses fewer members?",
        "situation": "A small gym with 200 members.",
        "options": [{"id": "A", "text": TEXT_A}, {"id": "B", "text": TEXT_B}],
        "personas": [
            {
                "id": "amy",
                "name": "Amy",
                "role": "student member",
                "wants": "cheap gym",
                "worries": "budget",
                "basis": "assumed",
                "hears": ["ben"],
            },
            {
                "id": "ben",
                "name": "Ben",
                "role": "daily member",
                "wants": "quiet gym",
                "worries": "crowds",
                "basis": "given",
                "hears": [],
            },
            {
                "id": "cat",
                "name": "Cat",
                "role": "trainer",
                "wants": "clients",
                "worries": "losing clients",
                "basis": "assumed",
            },
        ],
        "rounds": 2,
        "first_guess": {"A": {"amy": -1, "ben": 0, "cat": 0}, "B": {"amy": 0, "ben": 0, "cat": 1}},
    }
    return {**base, **changes}


def reply(stance: int, says: str = "Hm.", thinks: str = "", trigger: str = "15%") -> dict:
    return {"stance": stance, "says": says, "thinks": thinks, "trigger": trigger, "would_help": "A smaller rise"}


def round_of(a: int, b: int, c: int) -> dict:
    return {"amy": reply(a, "Amy speaks"), "ben": reply(b, "Ben speaks", "Ben secret"), "cat": reply(c, "Cat speaks")}


FINAL = {
    "summary": "B is safer.",
    "revised_text": "New text",
    "changes": ["Lead with the 6 months"],
    "predictions": [{"text": "Fewer than 10 members cancel in March", "check_by": "2027-04-01"}],
}


@pytest.fixture()
def run(tmp_path: Path) -> Path:
    return engine.create_run(make_setup(), tmp_path)


def complete(run: Path) -> None:
    engine.record_round(run, "A", 1, round_of(-2, 0, -1), "isolated")
    engine.record_round(run, "A", 2, round_of(-2, -1, -1), "isolated")
    engine.record_round(run, "B", 1, round_of(0, 1, 1), "isolated")
    engine.record_round(run, "B", 2, round_of(1, 1, 1), "isolated")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"options": []}, "options"),
        ({"rounds": 9}, "rounds"),
        ({"personas": make_setup()["personas"][:1]}, "personas"),
        ({"first_guess": {}}, "first_guess"),
        ({"question": " "}, "question"),
        ({"language": "xx"}, "language"),
    ],
)
def test_bad_setup_is_rejected_with_the_field_name(tmp_path, changes, message):
    with pytest.raises(engine.RehearseError, match=message):
        engine.create_run(make_setup(**changes), tmp_path)


def test_persona_ids_cannot_escape_the_run_folder(tmp_path):
    personas = [{**p} for p in make_setup()["personas"]]
    personas[0]["id"] = "../x"
    with pytest.raises(engine.RehearseError, match="id"):
        engine.create_run(make_setup(personas=personas), tmp_path)


def test_same_title_never_overwrites_an_earlier_run(tmp_path):
    first = engine.create_run(make_setup(), tmp_path)
    second = engine.create_run(make_setup(), tmp_path)
    assert first != second and first.exists() and second.exists()


def test_first_round_prompt_hides_other_options_people_and_the_guess(run):
    prompt = engine.persona_prompt(run, "A", 1, "amy")
    assert TEXT_A in prompt and "student member" in prompt
    assert "6 months" not in prompt
    assert "quiet gym" not in prompt
    assert "first_guess" not in prompt


def test_second_round_shows_only_public_words_of_people_heard(run):
    engine.record_round(run, "A", 1, round_of(-2, 0, -1), "isolated")
    amy = engine.persona_prompt(run, "A", 2, "amy")
    assert "Ben speaks" in amy and "Cat speaks" not in amy
    assert "Ben secret" not in amy
    assert "Ben speaks" in engine.persona_prompt(run, "A", 2, "cat")  # hears everyone by default
    assert "Amy speaks" not in engine.persona_prompt(run, "A", 2, "ben").split("Heard from others")[1]


def test_options_are_separate_worlds(run):
    engine.record_round(run, "A", 1, round_of(-2, 0, -1), "isolated")
    engine.record_round(run, "B", 1, {**round_of(1, 1, 1), "ben": reply(1, "Only in B")}, "isolated")
    assert "Only in B" not in engine.persona_prompt(run, "A", 2, "amy")


def test_round_cannot_be_skipped_or_rewritten(run):
    with pytest.raises(engine.RehearseError, match="round 1"):
        engine.record_round(run, "A", 2, round_of(0, 0, 0), "isolated")
    engine.record_round(run, "A", 1, round_of(0, 0, 0), "isolated")
    with pytest.raises(engine.RehearseError, match="already"):
        engine.record_round(run, "A", 1, round_of(1, 1, 1), "isolated")


@pytest.mark.parametrize(
    "bad",
    [
        {"stance": 5},
        {"stance": True},
        {"stance": "1"},
        {"says": ""},
        {"trigger": "a phrase nobody wrote"},
    ],
)
def test_bad_reply_is_rejected_and_nothing_is_saved(run, bad):
    replies = {**round_of(0, 0, 0), "amy": {**reply(0), **bad}}
    with pytest.raises(engine.RehearseError, match="amy"):
        engine.record_round(run, "A", 1, replies, "isolated")
    assert engine.next_step(run)["round"] == 1


def test_missing_person_is_rejected(run):
    with pytest.raises(engine.RehearseError, match="cat"):
        engine.record_round(run, "A", 1, {k: v for k, v in round_of(0, 0, 0).items() if k != "cat"}, "solo")


def test_trigger_may_quote_something_heard_but_not_something_unheard(run):
    engine.record_round(run, "A", 1, round_of(0, 0, 0), "isolated")
    good = {**round_of(0, 0, 0), "amy": reply(-1, trigger="Ben speaks")}
    bad = {**good, "amy": reply(-1, trigger="Cat speaks")}
    with pytest.raises(engine.RehearseError, match="trigger"):
        engine.record_round(run, "A", 2, bad, "isolated")
    engine.record_round(run, "A", 2, good, "isolated")


def test_negative_replies_lower_the_result_and_ranking_follows(run):
    complete(run)
    result = engine.analyse(run)
    assert [o["id"] for o in result["options"]] == ["B", "A"]
    assert result["options"][1]["average"] < 0 < result["options"][0]["average"]
    assert result["options"][1]["moved"] == ["ben"]
    assert result["clear_winner"] is True


def test_near_tie_is_not_called_a_win(run):
    for option in "AB":
        for number in (1, 2):
            engine.record_round(run, option, number, round_of(0, 0, 1 if option == "B" else 0), "isolated")
    assert engine.analyse(run)["clear_winner"] is False


def test_identical_and_frozen_replies_raise_warnings(run):
    for option in "AB":
        for number in (1, 2):
            engine.record_round(run, option, number, round_of(0, 0, 0), "solo")
    codes = {w["code"] for w in engine.analyse(run)["warnings"]}
    assert {"all_same", "nobody_moved", "solo"} <= codes


def test_analysis_compares_with_the_guess_made_beforehand(run):
    complete(run)
    result = engine.analyse(run)
    assert result["guess"] == {"different": 5, "total": 6}


def test_next_step_walks_to_the_end(run):
    step = engine.next_step(run)
    assert step["action"] == "play" and [job["option"] for job in step["jobs"]] == ["A", "B"]
    complete(run)
    assert engine.next_step(run)["action"] == "finish"
    engine.finish_run(run, FINAL)
    assert engine.next_step(run)["action"] == "outcome"


def test_cannot_finish_early_or_without_a_checkable_prediction(run):
    with pytest.raises(engine.RehearseError, match="not finished"):
        engine.finish_run(run, FINAL)
    complete(run)
    with pytest.raises(engine.RehearseError, match="predictions"):
        engine.finish_run(run, {**FINAL, "predictions": []})
    with pytest.raises(engine.RehearseError, match="check_by"):
        engine.finish_run(run, {**FINAL, "predictions": [{"text": "x", "check_by": "soon"}]})


def test_ledger_counts_only_checked_predictions(run, tmp_path):
    complete(run)
    engine.finish_run(run, FINAL)
    assert engine.ledger(tmp_path) == {"right": 0, "wrong": 0, "unclear": 0, "waiting": 1, "enough": False}
    engine.record_outcome(run, ["right"], "7 cancelled")
    assert engine.ledger(tmp_path)["right"] == 1
    with pytest.raises(engine.RehearseError, match="already"):
        engine.record_outcome(run, ["wrong"], "")


def test_ledger_ignores_the_drafts_folder(run, tmp_path):
    complete(run)
    engine.finish_run(run, FINAL)
    drafts = tmp_path / "_drafts"
    drafts.mkdir()
    (drafts / "final.json").write_text(json.dumps(FINAL), encoding="utf-8")
    assert engine.ledger(tmp_path)["waiting"] == 1


def test_report_escapes_text_and_states_its_limits(tmp_path):
    options = [{"id": "A", "text": "<script>alert(1)</script> 15%"}]
    guess = {"A": {"amy": 0, "ben": 0, "cat": 0}}
    run = engine.create_run(make_setup(options=options, first_guess=guess, rounds=1), tmp_path)
    engine.record_round(run, "A", 1, round_of(-1, 0, 1), "isolated")
    engine.finish_run(run, FINAL)
    page = report.write_report(run).read_text(encoding="utf-8")
    assert "<script" not in page and "&lt;script&gt;" in page
    assert "not a survey of real people" in page


def test_report_in_hong_kong_chinese(tmp_path):
    run = engine.create_run(make_setup(language="zh-HK"), tmp_path)
    complete(run)
    engine.finish_run(run, FINAL)
    page = report.write_report(run).read_text(encoding="utf-8")
    assert 'lang="zh-HK"' in page and "模擬人物" in page


def test_cli_full_flow_without_any_dependency(tmp_path):
    def cli(*args: str) -> subprocess.CompletedProcess:
        command = [sys.executable, "-I", str(SCRIPTS / "rehearse.py"), "--root", str(tmp_path / "runs"), *args]
        return subprocess.run(command, capture_output=True, text=True, timeout=30)

    def save(name: str, data: dict) -> str:
        path = tmp_path / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    guess = {"A": dict.fromkeys(["amy", "ben", "cat"], 0)}
    setup = make_setup(rounds=1, options=[{"id": "A", "text": TEXT_A}], first_guess=guess)
    started = cli("new", save("setup.json", setup))
    assert started.returncode == 0, started.stderr
    step = json.loads(started.stdout)
    prompts = step["jobs"][0]["prompts"]
    assert len(prompts) == 3 and all(Path(p).exists() for p in prompts.values())
    replies = save("r.json", round_of(-1, 0, 1))
    done = cli("record", step["run"], "--option", "A", "--round", "1", "--mode", "solo", replies)
    assert json.loads(done.stdout)["action"] == "finish"
    finished = cli("finish", step["run"], save("f.json", FINAL))
    assert Path(json.loads(finished.stdout)["report"]).exists()
    failed = cli("record", step["run"], "--option", "A", "--round", "1", "--mode", "solo", replies)
    assert failed.returncode == 2 and "already" in failed.stderr and "Traceback" not in failed.stderr


def test_claude_and_antigravity_entries_stay_in_step():
    def header(path: Path) -> str:
        return path.read_text(encoding="utf-8").split("---")[1]

    claude = ROOT / ".claude" / "skills" / "rehearse" / "SKILL.md"
    assert header(claude) == header(SKILL / "SKILL.md")
    assert ".agents/skills/rehearse/SKILL.md" in claude.read_text(encoding="utf-8")

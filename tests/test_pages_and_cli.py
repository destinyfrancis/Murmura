"""Pages, the command line, and the files that ship with the skill."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import murmura_case
import murmura_check as check
import murmura_pages as pages
import murmura_play as play
from conftest import FINAL, ROOT, SCRIPTS, make_case, option, play_all, probe_all, reply

SKILL = ROOT / ".agents" / "skills" / "murmura"


@pytest.mark.parametrize("language", ["en", "zh-HK"])
def test_report_is_escaped_and_says_what_it_is_not(tmp_path, language):
    run = play.create_run(make_case(language=language, title="<script>alert(1)</script>"), tmp_path)
    play_all(run)
    probe_all(run)
    check.finish_run(run, FINAL)
    page = pages.write_report(run).read_text(encoding="utf-8")
    assert "<script" not in page and "&lt;script&gt;" in page
    assert f'lang="{language}"' in page and pages.WORDS[language]["limits"] in page
    index = pages.write_index(tmp_path).read_text(encoding="utf-8")
    assert "<script" not in index and f"{run.name}/report.html" in index


def test_report_says_what_the_positions_are_about(tmp_path):
    run = play.create_run(make_case(), tmp_path)
    play_all(run)
    probe_all(run)
    check.finish_run(run, FINAL)
    assert "sharing the housework" in pages.render(run)


@pytest.mark.parametrize(("kind", "marked"), [("marriage", True), ("business", False)])
def test_kinds_that_did_not_beat_a_direct_answer_are_marked(tmp_path, kind, marked):
    run = play.create_run(make_case(kind=kind), tmp_path)
    play_all(run)
    probe_all(run)
    check.finish_run(run, FINAL)
    assert (pages.WORDS["en"]["experimental"] in pages.render(run)) is marked


def test_failed_quality_gate_is_visible(tmp_path):
    run = play.create_run(make_case(), tmp_path)
    play_all(run, mode="solo")
    probe_all(run)
    check.finish_run(run, FINAL)
    assert pages.WORDS["en"]["unqualified"] in pages.render(run)


def test_both_languages_have_the_same_words():
    assert set(pages.WORDS["en"]) == set(pages.WORDS["zh-HK"])


def cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    command = [sys.executable, "-I", str(SCRIPTS / "murmura.py"), "--root", str(root), *args]
    return subprocess.run(command, capture_output=True, text=True, timeout=30, encoding="utf-8")


def test_cli_plays_from_reply_files_to_report(tmp_path):
    root = tmp_path / "sims"
    case = tmp_path / "case.json"
    case.write_text(json.dumps(make_case()), encoding="utf-8")
    step = json.loads(cli(root, "new", str(case)).stdout)
    assert step["calls_left"] == 6
    lines = {
        ("s1", 1): option(-2, "You never help."),
        ("s1", 2): option(-1, "Not now.", because="You never help"),
        ("s2", 1): option(1, "I was wrong.", because="You never help"),
        ("s2", 2): option(1, "Thank you.", because="I was wrong"),
    }
    for (scene, beat), line in lines.items():
        job = step["jobs"][0]
        assert (job["scene"], job["beat"]) == (scene, beat)
        for speaker in job["speakers"].values():
            assert speaker["reply"] in Path(speaker["prompt"]).read_text(encoding="utf-8")
            Path(speaker["reply"]).write_text("```json\n" + json.dumps(reply(line)) + "\n```", encoding="utf-8")
        done = cli(root, "record", step["run"], "--mode", "isolated")
        assert done.returncode == 0, done.stderr
        step = json.loads(done.stdout)
    assert step["action"] == "probe"
    for speaker in step["people"].values():
        Path(speaker["reply"]).write_text(json.dumps(reply(option(2))), encoding="utf-8")
    assert json.loads(cli(root, "record", step["run"], "--mode", "isolated").stdout)["action"] == "finish"
    final = tmp_path / "final.json"
    final.write_text(json.dumps(FINAL), encoding="utf-8")
    out = json.loads(cli(root, "finish", step["run"], str(final)).stdout)
    assert Path(out["report"]).exists() and Path(out["index"]).exists() and out["qualified"] is True
    assert json.loads(cli(root, "outcome", step["run"], "right").stdout)["right"] == 1


def test_cli_reports_missing_and_bad_replies_together(tmp_path):
    scenes = [{"id": "s1", "title": "x", "opening": "x", "beats": [["ann", "bob"]]}]
    case = tmp_path / "case.json"
    case.write_text(json.dumps(make_case(scenes=scenes)), encoding="utf-8")
    step = json.loads(cli(tmp_path, "new", str(case)).stdout)
    speakers = step["jobs"][0]["speakers"]
    Path(speakers["ann"]["reply"]).write_text("not json", encoding="utf-8")
    failed = cli(tmp_path, "record", step["run"], "--mode", "isolated")
    assert failed.returncode == 2 and "Traceback" not in failed.stderr
    assert "ann" in failed.stderr and "bob" in failed.stderr


def test_every_kind_has_a_guide_and_a_valid_example(tmp_path):
    for kind in murmura_case.KINDS:
        assert (SKILL / "guides" / f"{kind}.md").exists()
        example = ROOT / "examples" / f"{kind}.json"
        play.create_run(murmura_case.read_json(example), tmp_path)


def test_claude_entry_points_to_the_shared_skill():
    def field(path: Path, name: str) -> str:
        return next(line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith(f"{name}:"))

    claude = ROOT / ".claude" / "skills" / "murmura" / "SKILL.md"
    for name in ("name", "description"):
        assert field(claude, name) == field(SKILL / "SKILL.md", name)
    assert ".agents/skills/murmura/SKILL.md" in claude.read_text(encoding="utf-8")

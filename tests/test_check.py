"""The quality gate, the comparison between versions, and the track record."""

from __future__ import annotations

import json

import pytest

import murmura_check as check
import murmura_play as play
from conftest import FINAL, make_case, option, play_all, probe_all, reply
from murmura_case import CaseError


def status(run, code):
    return next(c["status"] for c in check.analyse(run)["checks"] if c["code"] == code)


def test_sound_run_qualifies(run):
    play_all(run)
    probe_all(run)
    result = check.analyse(run)
    assert result["qualified"] is True
    assert {c["code"]: c["status"] for c in result["checks"]} == {
        "profile": "pass",
        "interaction": "pass",
        "information": "pass",
        "persona": "pass",
        "versions": "untested",
        "reality": "untested",
    }


def test_one_agent_playing_everyone_does_not_qualify(run):
    play_all(run, mode="solo")
    probe_all(run)
    assert status(run, "information") == "fail"
    assert check.analyse(run)["qualified"] is False


def test_people_talking_past_each_other_does_not_qualify(run):
    for scene, beat, who in (("s1", 1, "ann"), ("s1", 2, "bob"), ("s2", 1, "bob"), ("s2", 2, "ann")):
        play.record_beat(run, "neutral", scene, beat, {who: reply(option(-1, "Same line"))}, "isolated")
    probe_all(run)
    assert status(run, "interaction") == "fail"


def test_a_secret_repeated_by_someone_else_is_caught(run):
    leak = "I know she has looked at renting a flat"
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply()}, "isolated")
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply(option(0, leak))}, "isolated")
    play.record_beat(run, "neutral", "s2", 1, {"bob": reply()}, "isolated")
    play.record_beat(run, "neutral", "s2", 2, {"ann": reply()}, "isolated")
    probe_all(run)
    assert status(run, "information") == "fail"


def test_a_secret_already_shared_is_not_a_leak(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(0, "I has looked at renting a flat"))}, "isolated")
    play.record_beat(
        run, "neutral", "s1", 2, {"bob": reply(option(0, "You has looked at renting a flat?"))}, "isolated"
    )
    play.record_beat(run, "neutral", "s2", 1, {"bob": reply()}, "isolated")
    play.record_beat(run, "neutral", "s2", 2, {"ann": reply()}, "isolated")
    probe_all(run)
    assert status(run, "information") == "pass"


def test_same_reaction_without_a_personality_fails(run):
    play_all(run)
    play.record_probe(run, "ann", reply(option(-2)))
    play.record_probe(run, "bob", reply(option(-1)))
    assert status(run, "persona") == "fail"


def test_invented_personalities_fail(tmp_path):
    people = [{**p, "traits": [{"text": "x", "from": []}]} for p in make_case()["people"]]
    run = play.create_run(make_case(people=people), tmp_path)
    play_all(run)
    probe_all(run)
    assert status(run, "profile") == "fail"


def readings(tmp_path, last: int):
    versions = [{"id": v, "label": v, "kind": "reading"} for v in ("neutral", "kind", "harsh")]
    run = play.create_run(make_case(versions=versions), tmp_path)
    for version in ("neutral", "kind"):
        play_all(run, version)
    play.record_beat(run, "harsh", "s1", 1, {"ann": reply(option(-2, "You never help."))}, "isolated")
    play.record_beat(run, "harsh", "s1", 2, {"bob": reply(option(1, "Hm."))}, "isolated")
    play.record_beat(run, "harsh", "s2", 1, {"bob": reply(option(1, "I was wrong."))}, "isolated")
    play.record_beat(run, "harsh", "s2", 2, {"ann": reply(option(last, "Hm.", because="I was wrong"))}, "isolated")
    probe_all(run)
    return check.analyse(run)


def test_result_is_firm_only_when_every_reading_agrees(tmp_path):
    assert readings(tmp_path / "a", 1)["firm"] == {"ann": True, "bob": True}
    assert readings(tmp_path / "b", -1)["firm"] == {"ann": False, "bob": True}


def test_turning_points_name_the_words_that_did_it(run):
    play_all(run)
    probe_all(run)
    top = check.analyse(run)["turning_points"][0]
    assert (top["person"], top["from"], top["to"], top["because"]) == ("ann", -2, 1, "I was wrong")


def test_options_are_ranked_and_small_gaps_are_not_wins(tmp_path):
    versions = [{"id": v, "label": v, "kind": "option"} for v in ("a", "b")]
    run = play.create_run(make_case(versions=versions), tmp_path)
    play_all(run, "a")
    for scene, beat, who in (("s1", 1, "ann"), ("s1", 2, "bob"), ("s2", 1, "bob"), ("s2", 2, "ann")):
        play.record_beat(run, "b", scene, beat, {who: reply(option(-1))}, "isolated")
    probe_all(run)
    ranking = check.analyse(run)["ranking"]
    assert [o["id"] for o in ranking["options"]] == ["a", "b"] and ranking["clear"] is True


def test_finish_needs_a_complete_run_and_checkable_predictions(run):
    with pytest.raises(CaseError, match="not finished"):
        check.finish_run(run, FINAL)
    play_all(run)
    probe_all(run)
    with pytest.raises(CaseError, match="predictions"):
        check.finish_run(run, {**FINAL, "predictions": []})
    with pytest.raises(CaseError, match="check_by"):
        check.finish_run(run, {**FINAL, "predictions": [{"text": "x", "check_by": "soon"}]})


def test_track_record_ignores_drafts_and_unchecked_runs(run, tmp_path):
    play_all(run)
    probe_all(run)
    check.finish_run(run, FINAL)
    drafts = tmp_path / "_drafts"
    drafts.mkdir()
    (drafts / "final.json").write_text(json.dumps(FINAL), encoding="utf-8")
    assert check.track_record(tmp_path) == {"right": 0, "wrong": 0, "unclear": 0, "waiting": 1, "enough": False}
    check.record_outcome(run, ["wrong"], "They did not talk")
    assert check.track_record(tmp_path)["wrong"] == 1
    assert status(run, "reality") == "pass"
    with pytest.raises(CaseError, match="already"):
        check.record_outcome(run, ["right"], "")


def test_opening_a_new_scene_is_not_counted_as_ignoring_the_other(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(-1, "You never help."))}, "isolated")
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply(option(-1, "No.", because="never help"))}, "isolated")
    play.record_beat(run, "neutral", "s2", 1, {"bob": reply(option(-1, "Hello."))}, "isolated")
    play.record_beat(run, "neutral", "s2", 2, {"ann": reply(option(-1, "What.", because="Hello"))}, "isolated")
    probe_all(run)
    assert next(c["value"] for c in check.analyse(run)["checks"] if c["code"] == "interaction") == 1.0

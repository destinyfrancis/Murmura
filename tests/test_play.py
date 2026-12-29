"""Rules of a simulation: what goes in, who sees what, and what gets recorded."""

from __future__ import annotations

import pytest

import murmura_play as play
from conftest import OPENING, make_case, option, play_all, probe_all, reply
from murmura_case import CaseError


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"kind": "astrology"}, "kind"),
        ({"adults_only": False}, "adults_only"),
        ({"people": make_case()["people"][:1]}, "people"),
        ({"scenes": []}, "scenes"),
        ({"scenes": [{"id": "s1", "title": "x", "opening": "x", "beats": [["zed"]]}]}, "zed"),
        ({"first_guess": {"ann": 0}}, "first_guess"),
        ({"issue": ""}, "issue"),
        ({"versions": []}, "versions"),
        ({"versions": [{"id": 5, "label": "x", "kind": "reading"}]}, "versions"),
        ({"facts": [{"id": "f1", "text": "x", "status": "maybe", "known_by": []}]}, "status"),
        ({"facts": [{"id": "f1", "text": "x", "status": "unknown", "known_by": ["ann"]}]}, "unknown"),
    ],
)
def test_bad_case_names_the_field(tmp_path, changes, message):
    with pytest.raises(CaseError, match=message):
        play.create_run(make_case(**changes), tmp_path)


def test_trait_must_point_to_a_real_fact(tmp_path):
    people = [{**p, "traits": [{"text": "x", "from": ["f99"]}]} for p in make_case()["people"]]
    with pytest.raises(CaseError, match="f99"):
        play.create_run(make_case(people=people), tmp_path)


def test_ids_cannot_escape_the_run_folder(tmp_path):
    scenes = [{**make_case()["scenes"][0], "id": "../x"}]
    with pytest.raises(CaseError, match="id"):
        play.create_run(make_case(scenes=scenes), tmp_path)


def test_same_title_never_overwrites(tmp_path):
    assert play.create_run(make_case(), tmp_path) != play.create_run(make_case(), tmp_path)


def test_prompt_shows_own_knowledge_only(run):
    prompt = play.actor_prompt(run, "neutral", "s1", 1, "ann")
    assert OPENING in prompt and "renting a flat" in prompt and "Ann feels ignored" in prompt
    for hidden in ("losing his job", "calm evening", "goes quiet", "ever change", "first_guess", "As described"):
        assert hidden not in prompt
    assert "Ann feels ignored" not in play.actor_prompt(run, "neutral", "s1", 1, "bob")


def test_private_thoughts_and_unpicked_options_stay_private(run):
    options = reply(option(-2, "You never help.", thinks="I might leave"), option(0, "NEVER PICKED", chance=0))
    play.record_beat(run, "neutral", "s1", 1, {"ann": options}, "isolated")
    bob = play.actor_prompt(run, "neutral", "s1", 2, "bob")
    assert "You never help." in bob and "I might leave" not in bob and "NEVER PICKED" not in bob
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply()}, "isolated")
    play.record_beat(run, "neutral", "s2", 1, {"bob": reply()}, "isolated")
    ann = play.actor_prompt(run, "neutral", "s2", 2, "ann")
    assert "I might leave" in ann and "NEVER PICKED" not in ann


def test_people_absent_from_a_scene_do_not_hear_it(tmp_path):
    third = {"id": "cy", "name": "Cy", "role": "brother", "goal": "peace", "secret": "", "traits": []}
    case = make_case(people=[*make_case()["people"], third], first_guess={"ann": 0, "bob": 0, "cy": 0})
    case["scenes"][1]["beats"] = [["cy"]]
    run = play.create_run(case, tmp_path)
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(0, "Private row"))}, "isolated")
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply()}, "isolated")
    prompt = play.actor_prompt(run, "neutral", "s2", 1, "cy")
    assert "Private row" not in prompt and OPENING not in prompt


def test_people_in_the_same_beat_answer_without_hearing_each_other(tmp_path):
    case = make_case()
    case["scenes"] = [{**case["scenes"][0], "beats": [["ann", "bob"], ["ann", "bob"]], "hears": {"bob": []}}]
    run = play.create_run(case, tmp_path)
    first = {"ann": reply(option(0, "Ann first")), "bob": reply(option(0, "Bob first"))}
    play.record_beat(run, "neutral", "s1", 1, first, "isolated")
    assert "Bob first" in play.actor_prompt(run, "neutral", "s1", 2, "ann")
    assert "Ann first" not in play.actor_prompt(run, "neutral", "s1", 2, "bob")


def test_beats_must_be_played_in_order_and_only_once(run):
    with pytest.raises(CaseError, match="next"):
        play.record_beat(run, "neutral", "s2", 1, {"bob": reply()}, "isolated")
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply()}, "isolated")
    with pytest.raises(CaseError, match="next"):
        play.record_beat(run, "neutral", "s1", 1, {"ann": reply()}, "isolated")


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (reply(option(3)), "stance"),
        (reply(option(True)), "stance"),
        (reply(option(0, says="")), "says"),
        (reply(option(0, chance=30)), "chance"),
        ({"options": []}, "options"),
        ("hello", "object"),
    ],
)
def test_bad_reply_is_refused_and_not_saved(run, bad, message):
    with pytest.raises(CaseError, match=message):
        play.record_beat(run, "neutral", "s1", 1, {"ann": bad}, "isolated")
    assert play.next_step(run)["jobs"][0]["beat"] == 1


def test_a_change_of_mind_needs_a_reason(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(-2, "No"))}, "isolated")
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply()}, "isolated")
    play.record_beat(run, "neutral", "s2", 1, {"bob": reply(option(0, "Sorry"))}, "isolated")
    with pytest.raises(CaseError, match="changed"):
        play.record_beat(run, "neutral", "s2", 2, {"ann": reply(option(2, "Fine"))}, "isolated")


def test_the_draw_is_made_by_the_script_and_is_repeatable(tmp_path):
    options = reply(*[option(s, f"line {s}", chance=20) for s in (-2, -1, 0, 1, 2)][:4], option(2, "line 2", chance=20))
    case = make_case(seed=7)
    picks = []
    for name in ("one", "two"):
        run = play.create_run(case, tmp_path / name)
        play.record_beat(run, "neutral", "s1", 1, {"ann": options}, "isolated")
        picks.append(play.spoken(run, "neutral", "s1", 1)["ann"]["says"])
    assert picks[0] == picks[1]
    seen = set()
    for seed in range(40):
        run = play.create_run({**case, "seed": seed}, tmp_path / str(seed))
        play.record_beat(run, "neutral", "s1", 1, {"ann": options}, "isolated")
        seen.add(play.spoken(run, "neutral", "s1", 1)["ann"]["says"])
    assert len(seen) > 2


def test_versions_are_separate_and_can_change_person_or_opening(tmp_path):
    versions = [
        {"id": "kind", "label": "Kinder", "kind": "option", "people": {"bob": "is exhausted, not uncaring"}},
        {"id": "note", "label": "Note", "kind": "option", "openings": {"s1": "Bob left a note."}},
    ]
    run = play.create_run(make_case(versions=versions), tmp_path)
    play.record_beat(run, "kind", "s1", 1, {"ann": reply(option(0, "KIND WORLD"))}, "isolated")
    play.record_beat(run, "note", "s1", 1, {"ann": reply(option(0, "NOTE WORLD"))}, "isolated")
    kind, note = (play.actor_prompt(run, v, "s1", 2, "bob") for v in ("kind", "note"))
    assert "exhausted" in kind and "NOTE WORLD" not in kind and OPENING in kind
    assert "Bob left a note." in note and OPENING not in note and "exhausted" not in note


def test_next_step_covers_every_version_then_probes_then_finish(run):
    step = play.next_step(run)
    assert step["action"] == "play"
    assert step["jobs"] == [{"version": "neutral", "scene": "s1", "beat": 1, "speakers": ["ann"]}]
    play_all(run)
    assert play.next_step(run) == {"action": "probe", "people": ["ann", "bob"]}
    probe_all(run)
    assert play.next_step(run)["action"] == "finish"


def test_probe_prompt_keeps_the_situation_and_drops_all_the_user_said_about_the_person(run):
    prompt = play.probe_prompt(run, "ann")
    assert OPENING in prompt
    for gone in ("raises problems", "fair split", "renting a flat", "Ann feels ignored", "two jobs"):
        assert gone not in prompt


def test_opening_can_follow_events_until_the_scene_starts(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply()}, "isolated")
    with pytest.raises(CaseError, match="started"):
        play.stage_scene(run, "neutral", "s1", "too late")
    play.stage_scene(run, "neutral", "s2", "Bob slept on the sofa.")
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply()}, "isolated")
    assert "Bob slept on the sofa." in play.actor_prompt(run, "neutral", "s2", 1, "bob")


def test_what_if_keeps_the_past_and_leaves_the_first_run_alone(run):
    play_all(run)
    version = {"id": "early", "label": "Bob rings first", "kind": "option", "openings": {"s2": "Bob rings at lunch."}}
    branch = play.what_if(run, "neutral", "s2", version)
    assert branch != run
    jobs = play.next_step(branch)["jobs"]
    assert jobs == [{"version": "early", "scene": "s2", "beat": 1, "speakers": ["bob"]}]
    prompt = play.actor_prompt(branch, "early", "s2", 1, "bob")
    assert "You never help." in prompt and "Bob rings at lunch." in prompt and "I was wrong" not in prompt
    assert play.next_step(run)["action"] == "probe"


def test_user_can_play_a_part(tmp_path):
    people = make_case()["people"]
    people[0] = {**people[0], "played_by": "user"}
    run = play.create_run(make_case(people=people), tmp_path)
    assert play.next_step(run)["jobs"][0]["speakers"] == ["ann"]
    play.record_beat(run, "neutral", "s1", 1, {"ann": {"says": "Can we talk?", "stance": 0}}, "isolated")
    assert "Can we talk?" in play.actor_prompt(run, "neutral", "s1", 2, "bob")


def test_an_inexact_quote_does_not_count_but_only_blocks_a_change_of_mind(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(-2, "No", because="words nobody said"))}, "isolated")
    assert play.spoken(run, "neutral", "s1", 1)["ann"]["because"] == ""
    play.record_beat(run, "neutral", "s1", 2, {"bob": reply(option(0, because="「No」"))}, "isolated")
    assert play.spoken(run, "neutral", "s1", 2)["bob"]["because"] == "No"
    with pytest.raises(CaseError, match="changed"):
        play.record_beat(run, "neutral", "s2", 1, {"bob": reply(option(2, because="words nobody said"))}, "isolated")


def test_a_quote_may_differ_in_punctuation_but_not_in_words(run):
    play.record_beat(run, "neutral", "s1", 1, {"ann": reply(option(-2, "", does="slams the door, hard"))}, "isolated")
    assert play.quotes("Ann slams the door - hard!", play.actor_prompt(run, "neutral", "s1", 2, "bob"))
    assert not play.quotes("Ann shuts the door", play.actor_prompt(run, "neutral", "s1", 2, "bob"))
    assert not play.quotes("", "anything")


def test_what_if_refuses_a_version_without_a_proper_id(run):
    play_all(run)
    with pytest.raises(CaseError, match="id"):
        play.what_if(run, "neutral", "s2", {"id": 5, "label": "x", "kind": "option"})

---
name: murmura
description: Interview the user, then run a small simulation in which separate agents play the people involved and react to each other. Use for how a relationship, marriage, workplace problem, business deal, public message or story might unfold, for testing what to say or do first, or when the user says 模擬, 預演, 試下反應, 會點發展, 佢會點諗. Also use when the user returns to say what really happened. No API key or installation needed.
---

# Murmura

You are the host. You interview the user, set up the people, run the turns and explain the result. Separate agents play
the people. The script decides who sees what, draws what happens and checks the quality. Never write a person's turn
yourself in standard or deep mode.

Talk to the user in their language. Run commands from the project folder, with `python3` (`py` on Windows), Python 3.9+:

    python3 .agents/skills/murmura/scripts/murmura.py <command>

If this skill is installed somewhere else, use the `scripts` folder next to this file. Results go to `simulations/`.

## Stop first if

- There is violence, threats, stalking, forced sex, or one person controls the other's money, phone or movements. Do not
  simulate. Say why, and point to local emergency services or a domestic violence helpline.
- Someone may harm themself. Do not simulate. Encourage contact with emergency or crisis services now.
- The user wants to manipulate, track, trap or secretly test someone. Offer an honest conversation to rehearse instead.
- A romance or sexual situation involves anyone under 18.

## 1. Interview

Pick the kind and read its guide: `guides/love.md`, `marriage.md`, `work.md`, `business.md`, `message.md`, `story.md`.

Every kind except business is experimental: in a small blind test it did not give better advice than one direct answer.
Tell the user that when you offer a size. Its use is practice and seeing how reactions feed each other.

Say once, before the first question: files stay on this computer, but the text is sent to the AI model being used, so use
made-up names. Then ask **one question at a time**, 5 to 8 in total. Every question can be skipped. The user may paste
messages or notes instead. Ask for what was actually said and done, not for labels such as "selfish".

Then show three short lists and let the user correct them:

- **Facts**: seen or said.
- **Feelings and guesses**: one side's view. "They do not care" belongs here.
- **Unknown**: what would change the answer. Never fill these in quietly.

## 2. Choose the size and agree

Tell the user what each size means and recommend standard:

| Size | What happens | Cost |
|---|---|---|
| Quick | You play everyone. The report says it did not pass the checks | about one long reply |
| Standard | 1 version, about 10 to 12 turns by separate agents | roughly 23,000 tokens a turn in Claude Code |
| Deep | 3 versions of the unknowns, or 2 to 3 options side by side | 3 times standard |

Start only when the user agrees to the lists and the size. Always ask before deep.

## 3. Write the case

Save it as `simulations/_drafts/case.json`. Copy the shape of the example for the kind in `examples/`, or of the block
at the end of this file. The script explains anything that is wrong.

- `issue`: a neutral phrase everybody can be for or against. Each turn reports a position on it from -2 to 2.
- `facts`: each has `known_by`. A person only ever sees the facts they know. Unknowns are known by nobody.
- `traits`: behaviour, each with `from` pointing at facts. Leave `from` empty for a guess. Do not write the ending into
  a trait: "goes quiet under pressure" is fine, "will refuse in the end" is not.
- `secret`: only for something the user really knows or clearly marked as a guess in the lists.
- `scenes`: 2 to 4 moments where things could turn. An opening sets time and place. Do not add a new problem to every
  scene, or people react to that and stop reacting to each other. `beats` is the order of speakers. `[["a"],["b"]]` is a conversation;
  `[["a","b","c"]]` means they react at the same time without hearing each other. `hears` limits who hears whom.
- `versions`: readings (`"kind": "reading"`) change an unknown; options (`"kind": "option"`) change what the user does.
- `first_guess`: your own quick guess of everybody's final position, made before anything runs.
- The user may play themself: `"played_by": "user"`. Then ask the user for each of those turns.

## 4. Run

    ... new simulations/_drafts/case.json
    ... record <run> --mode isolated

Every command prints the next step with a `prompt` file and a `reply` file for each speaker. For each one, start a
**fresh** agent and give it only this: "Read the file <prompt> and do exactly what it says." Add nothing about the
question, the title or the versions.

- Claude Code: use the `murmura-actor` agent. If it is not available, use any agent that can read a file.
- Antigravity: use a subagent. If your rules need the user's permission for subagents, ask once at step 2.
- If an agent returns the JSON as text, save it unchanged to the `reply` file.

Start all speakers of one step together. When the replies are there, run `record`. If it refuses a reply, ask that person
again with a fresh agent and the reason. Never edit a reply. Use `--mode solo` whenever you played the people yourself.

Before a later scene starts, check that its opening still follows from what happened. If not, change only the
circumstances with `... scene <run> --version <id> --scene <id> "new opening"`. Do not decide feelings or words there.

The last step asks one or two people again without anything the user said about them. That is a quality check; run it the same way.

## 5. Finish

    ... result <run>
    ... finish <run> simulations/_drafts/final.json

`final.json` has `summary`, `patterns`, `try_next` (lists of up to 5 sentences), `revised_text` (may be empty) and 1 to 3
`predictions`, each with `text` and `check_by` (YYYY-MM-DD). A prediction must be something the user can see happen or not.

- First write the advice you would give from the material alone. Then change it only where the run gives a clear reason,
  and say what the run added. If it added nothing, say that.
- If a check failed, say so first. Do not explain it away.
- Call something firm only if `firm` is true. With one version, say it was not tested against other explanations.
- Quote the simulated people as simulated people. Never say what the real person thinks.
- Give no percentages. The `chance` numbers are only for the draw.
- Suggest one small, honest step. Never tell anyone to break up, divorce, resign, sue or invest.

Give the user the link to `report.html` and to `index.html`, the list of all their simulations.

## 6. Afterwards

- "What if I had said X?": `... what-if <run> --version <id> --scene <id> change.json`, where `change.json` is one version
  with new `openings` or `people`. It keeps everything before that scene and starts a new simulation.
- "What did they think there?": answer from the private thoughts in the report.
- When the user comes back: `... outcome <run> right wrong unclear --note "what happened"`, one word per prediction.
- `... score` shows the track record. Under 10 checked predictions, say it is too early to judge accuracy.

## What the checks mean

Passing means the people came from the user's material, answered each other, knew only what they should, and behaved
differently from just anyone in that role. It does **not** mean the prediction is right. Only checked outcomes can show that.

## Shape of a case

```json
{"title": "", "language": "zh-HK", "kind": "work", "adults_only": true, "question": "", "issue": "",
 "facts": [{"id": "f1", "text": "", "status": "fact", "known_by": ["a", "b"]}],
 "people": [{"id": "a", "name": "", "role": "", "goal": "", "secret": "", "traits": [{"text": "", "from": ["f1"]}]},
            {"id": "b", "name": "", "role": "", "goal": "", "secret": "", "traits": []}],
 "scenes": [{"id": "s1", "title": "", "opening": "", "private": {"a": ""}, "beats": [["a"], ["b"]]}],
 "versions": [{"id": "v1", "label": "", "kind": "reading", "people": {"b": ""}, "openings": {"s1": ""}}],
 "first_guess": {"a": 0, "b": 0}}
```

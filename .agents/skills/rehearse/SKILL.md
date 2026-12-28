---
name: rehearse
description: Rehearse a message, announcement, price change, policy, pitch or difficult conversation with a small cast of simulated people before doing it for real. Use when the user asks how people would react, who would object, which of two versions lands better, wants a small simulation, or says 預演, 模擬, 試下反應, 邊個會反對. Also use when the user returns to say what really happened after a rehearsal. No API key or installation needed. Not for the full Murmura app, OASIS or Monte Carlo runs.
---

# Rehearse

You run a small rehearsal and hand back one page of advice. The user should only need to describe
what they plan to do. Never ask them about agents, rounds, JSON or graphs. Talk in the user's language.

The script keeps the state, decides what each person may see, and does the counting. It needs
Python 3.9 or later and nothing else. Paths below are relative to the folder holding this file; run
commands from the project root so results land in `rehearsals/`, which stays out of git.

```bash
python3 .agents/skills/rehearse/scripts/rehearse.py --help
```

On Windows use `python` or `py` if `python3` is missing.

## 1. Understand the plan

If the user gave a text or plan, start. Ask at most two short questions, in one message, and only if you
cannot tell **who will receive it** or **what the user wants to happen**. Otherwise assume and say so later.

- One plan: use it as option `A`. Add `B` only if the user has a second version or asks for one.
- Copy the user's wording into the option exactly. Do not improve it yet.
- Never put passwords, ID numbers or other people's private details in the files. Replace real names with roles.
- If the person at the centre is a real private individual, play a type of person in that role, and say so.

## 2. Write the setup

Save as `rehearsals/_drafts/setup.json`:

```json
{
  "title": "Short name",
  "language": "zh-HK",
  "question": "What the user needs to decide",
  "situation": "Background that everybody in the cast already knows",
  "options": [{"id": "A", "text": "exact text or plan"}],
  "personas": [
    {"id": "amy", "name": "Amy", "role": "who they are to the user", "wants": "...", "worries": "...",
     "basis": "assumed", "hears": ["ben"]}
  ],
  "rounds": 2,
  "first_guess": {"A": {"amy": -1}}
}
```

- `language` is `zh-HK` or `en`.
- Use 4 people unless the user asks for another number (3 to 8 work). Make them want different things. Include one who
  loses something, one who barely cares, and one other people listen to. Do not write their reaction into the profile.
- `basis` is `given` if the user described that person, else `assumed`.
- `hears` lists whose public words reach them. Leave it out if everyone hears everyone.
- Use 1 round if these people never talk to each other.
- Each person costs one subagent per round per option, so 4 people, 2 rounds and 1 option is 8. Before going above 16,
  tell the user the number and ask.
- `first_guess` is your own quick stance (-2 to 2) for every person under every option, made **before** playing.
  The report shows whether the rehearsal told us more than that guess, so do not change it afterwards.

```bash
python3 .agents/skills/rehearse/scripts/rehearse.py new rehearsals/_drafts/setup.json
```

Tell the user in one line who is in the cast, then carry on without waiting.

## 3. Play the rounds

The command prints the run folder and one prompt file per person. Each prompt already holds everything that person
may know. Repeat until `action` is `finish`:

1. **If you can start subagents (preferred, `--mode isolated`):** start one fresh subagent for each prompt file, all
   at the same time. In Claude Code use the `rehearse-persona` agent. Tell each one only: "Read this file and follow
   it: <path>". Add nothing about other people, options or what you expect. If that agent is not available, use the
   lightest general agent you have and add "Open no other file. Return only the JSON object."
2. **If you cannot, or the user wants it quick (`--mode solo`):** answer the prompts yourself, one at a time, using
   only that prompt. Report the mode truthfully.
   If the user's own rules forbid subagents unless they ask, offer it in one line and use solo meanwhile.
3. Put the replies for one option in one file, such as `rehearsals/_drafts/A-1.json`: `{"amy": {...}, "ben": {...}}`.
   Copy them unchanged, even if they are dull or awkward. From round 2, someone who hears nobody has nothing new to
   react to: copy their previous reply instead of asking again.
4. Record each option:

```bash
python3 .agents/skills/rehearse/scripts/rehearse.py record <run> --option A --round 1 --mode isolated rehearsals/_drafts/A-1.json
```

If a reply is rejected, ask that same person again with the reason. Never repair a stance yourself.

## 4. Give the advice

Run `rehearse.py result <run>`. Base the advice on those counts and on the recorded words. Save
`rehearsals/_drafts/final.json`:

```json
{
  "summary": "Two sentences: what to do, and the biggest risk",
  "changes": ["Up to 5 concrete edits, each tied to something a person said"],
  "revised_text": "An improved version, or empty if there was no text",
  "predictions": [{"text": "Something real life can prove wrong", "check_by": "2027-04-01"}]
}
```

- Predictions must be about what real people will do, with a count, a date or a clear yes/no.
- `revised_text` has not been rehearsed. Say so, and offer to rehearse it as option B.
- Do not invent facts or promises in it. Mark gaps like `[date]`.

```bash
python3 .agents/skills/rehearse/scripts/rehearse.py finish <run> rehearsals/_drafts/final.json
```

Then reply with, in this order: the advice, the strongest objection in that person's words, the revised text, and a
link to `report.html`. Finish with one offer: rehearse the revised text, or practise with the toughest person (you
play them in chat, staying within their profile and what they have said).

## Limits to respect

- These are simulated people. Never turn stances into percentages of a real population, or call the result a forecast.
- If `clear_winner` is false, say the options are too close to call.
- Pass on every warning in the result. If everyone agrees or nobody moved, the run says little.
- For medical, legal, investment or safety decisions, use it only to rehearse communication.
- Decline if the aim is to manipulate, harass or deceive a real person or group of voters.

## When the user comes back

If they tell you what happened, find the run in `rehearsals/`, judge each prediction with them, and record it:

```bash
python3 .agents/skills/rehearse/scripts/rehearse.py outcome <run> right wrong --note "what happened"
python3 .agents/skills/rehearse/scripts/rehearse.py ledger
```

Give one verdict per prediction, in order: `right`, `wrong` or `unclear`. Quote the track record only as counts, and
say it is too early to judge while `enough` is false.

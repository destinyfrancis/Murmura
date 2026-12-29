# Murmura – guide for coding agents

Murmura is a skill that runs small simulations of real situations inside a coding agent. The agent interviews the user,
separate agents play the people, and a small script keeps the rules. There is no server, database, API key or package
to install.

To **run** a simulation, follow `.agents/skills/murmura/SKILL.md`. This file is about **changing** the project.

## Map

| Path | What it holds |
|---|---|
| `.agents/skills/murmura/SKILL.md` | The host's instructions. The single source for Antigravity, Claude Code and others |
| `.agents/skills/murmura/guides/` | What to ask and watch for, one file per kind |
| `.agents/skills/murmura/scripts/murmura.py` | Command line |
| `.../murmura_case.py` | Reading and checking a case |
| `.../murmura_play.py` | Who sees what, prompts, the draw, recording turns, what-if |
| `.../murmura_check.py` | Quality checks, comparison of versions, track record |
| `.../murmura_pages.py` | The report and the list of simulations |
| `.claude/` | Thin entry points for Claude Code. Keep the header equal to the shared `SKILL.md` |
| `.claude-plugin/` | Lets people install the skill in Claude Code from this repository |
| `examples/` | One fictional, valid case per kind |
| `tests/` | Everything that must stay true |
| `docs/evaluation.md` | What was tested, and how it did. Update it when a test is repeated |

## Rules that must not break

1. A person never sees another person's thoughts, goal, secret, traits or undrawn options, nor the user's question, the
   title, the version label or the first guess.
2. The script draws what happens. The host never picks or edits a reply.
3. Failed checks are shown at the top of the report. Do not lower a limit to make a run pass; find out why it failed.
4. No made-up percentages or confidence. Accuracy may only come from checked outcomes.
5. Nothing recorded is changed. "What if" makes a new folder.
6. Couples are adults only. Violence, control and self-harm stop the simulation.
7. A kind leaves `EXPERIMENTAL` only after beating one direct answer in a blind test.
8. `simulations/` is private and never committed.

## Working on it

- Python 3.9 or later, standard library only. No nested quotes of the same kind inside f-strings.
- Write the failing test first. Functions under 50 lines, files under 400.
- User text in HTML always goes through `escape`.
- Every word on a page exists in both `en` and `zh-HK`.

```bash
python3 -m pip install pytest ruff
python3 -m pytest tests
python3 -m ruff check . && python3 -m ruff format --check .
```

The earlier Murmura workbench (web app, OASIS engine, forecasting) is kept at the git tag `legacy-workbench`.

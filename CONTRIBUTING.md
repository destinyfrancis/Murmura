# Contributing to Murmura

Murmura is a set of instructions and a small standard-library Python script. [AGENTS.md](AGENTS.md) has the map and the
rules that must not break.

## Useful contributions

- A better guide in `.agents/skills/murmura/guides/`, with a fictional example in `examples/`.
- A run that passed the checks but clearly should not have, or the other way round.
- Predictions you checked, right or wrong. Remove everything personal first.
- Support for another coding agent.

## Checks

```bash
python3 -m pip install pytest ruff
python3 -m pytest tests
python3 -m ruff check . && python3 -m ruff format --check .
```

Write a failing test before changing behaviour. Never commit `simulations/`, and never post a real person's story.

Report security problems privately, as described in [SECURITY.md](SECURITY.md).

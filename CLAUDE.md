# research-anything (RA) — CLAUDE.md

## ⛔ STOP. Read before you write.

**Do not write, edit, or plan code until you have read every file in this list.**

1. `SKILL.md` — the main skill: product loop, lab manager, safety harness, the 8 stages
2. `README.md` — the public front page: plain words, one screen per idea, credits
3. `docs/REFERENCE.md` — every sub-skill, CLI reference, safety harness limits, changelog
4. `skills/<name>/SKILL.md` — the sub-skill you are touching
5. `docs/design/` and `docs/plans/` — every file (why the v1.6 harness and the planned ideas look the way they do)

## The docs can be wrong. The code cannot.

Where a doc and the code disagree, **the code is right.** Fix the doc then and there and say so.

## Before you write ANY function

Search `scripts/` first. Shared helpers live in `scripts/ra_common.py` (hashing, `RA_SCORE` parsing,
state, identity, agent grants). Gate commands live in `scripts/ra_gate.py`. Import them; never copy them.

## Project specifics

- **Stack:** Python 3.8+ stdlib only. `ra-evolve` is the one optional exception (`pip install openevolve`).
- **Source of truth:** this repo. `skills/research-anything/` is a mirror the installer syncs — never edit it.
- **Install after a change:** `python -I install.py --target all` (all 5 harnesses).
- **Tests:** `python -m pytest -q tests` (not `-I`: pytest lives in user site-packages). ~3 minutes.
- **New sub-skill:** `skills/<name>/SKILL.md` + `agents/openai.yaml`, add it to `ALL_SKILLS` in `install.py`,
  the table in `SKILL.md`, `skills/ra-ask/SKILL.md`, `README.md` and `docs/REFERENCE.md`.
- **Line endings:** LF everywhere.
- **Git identity:** commits and tags as `Kanorin <8781tyo@gmail.com>` only. The repo is public.

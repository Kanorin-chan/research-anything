---
name: ra-brainstorm
description: Make new ideas without the user. Loads the project's records, lists everything that already exists by name, then mutates it (flip, merge, remove, steal, extreme) in fresh sub-agents, and a separate critic attacks the result. Use when RA needs approaches for a hypothesis, when the Option Sweep is empty or textbook, when the lab keeps working one way, or when asked to brainstorm alone or come up with something new.
---

# RA Brainstorm (`ra-brainstorm`)

**The idea is fixed; the route to it is what mutates.** The user has the idea; nothing off the shelf does it. A round seeks ways to make it work, never something else to do.

**You never have nothing.** Every new thing is made from what is already there (the world, the project, the user's words, the dead ends): list it, then bend it on purpose. Nobody asks the user.

## Both contexts come first
- **The project.** `open` writes `CONTEXT.md` from the records (the idea, invariants, the user's directives verbatim, what exists, dead ends, lessons), with nothing of yours in it; without it ideas are generic.
- **The world.** Each mutator first lists a shelf: at least 12 real names from at least 3 fields, each tagged `WORLD`, `PROJECT`, `USER` (with its `U-` id) or `WALL` (dead end or kill reason). No shelf, nothing to mutate.

## The round, in order
1. Open it on one question, "how do we make <this part of the idea> work?":
   ```bash
   python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" open --slug <name> \
     --question "how do we make <part> work?" --mutators <a> [b c] --critic <d> [--seed "<the user's words>"]
   ```
   Use 1 to 3 mutators, three for a choice the architecture rests on; the critic is never one.
2. Dispatch each mutator fresh with the line `open` prints for it (native sub-agent tool, worker's name as description); the critic goes once every IDEAS file exists.
3. Register:
   ```bash
   python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" register --round R001
   ```
   Send each refused line back to its worker; never fix a worker's file yourself.
4. Start a hypothesis from the round (pre-fills the Option Sweep; later hypotheses on that part reuse it):
   ```bash
   python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_gate.py" new-hypothesis --id <Hnnn> --slug <name> --ideas R001
   ```

`show` lists rounds; `close --round R001 --reason "<why>"` abandons one.

## What a mutator writes
- `OBVIOUS` first: the textbook answer, with `FITS THE IDEA: YES` (may be the baseline) or `NO` (noted, never raced). It is then banned as a mutant.
- At least 6 mutants using at least 3 operators, each naming its `PARENT` from the shelf. Strange is fine; the critic judges.

| Operator | The move | Parent → change → result |
|---|---|---|
| `FLIP` | reverse an assumption the parent rests on | compare a typo with every dictionary word → generate its one-edit variants, look each up → Norvig's corrector |
| `MERGE` | one parent's mechanism does the other's job | redraw the screen on each change, plus a text diff → the diff does the updating → React's virtual DOM |
| `REMOVE` | delete the part everyone treats as required | curtain hung on rings → drop them, sew a channel into the top hem → the rod-pocket curtain |
| `STEAL` | lift a mechanism from a far field | starlings flock by three local rules → use them for enemy movement → boids swarms |
| `EXTREME` | push one property to zero, one, all, instant or never | gearbox with fixed ratios → every ratio → the continuously variable transmission |

## At the wall
About to park a core need, do a side job, or ask the user? Open a round on that need first:
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" open --need N-01 --wall --tried "<what was tried, where it stopped>" --mutators <a> --critic <b>
```
`CONTEXT.md` gains `## THE WALL`: the `--tried` text and the facts of each hypothesis that served the need.

## Fewer than 3 survivors
Open a second pass with new worker names; it mutates around the kills, toward the build targets:
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" open --round R001 --again --mutators <e> --critic <f>
```
Or register with `--accept-shortfall`. Two passes at most. An all-dead round still registers: its build targets (what would have to exist) are what to build next.

## Alone
Without `research/`, `open` makes only `research/ideas/` and builds `CONTEXT.md` from `README.md`, `CLAUDE.md`, `docs/`. No gate applies.

## What this is not
- Not `ra-grilling` (interviews the user), not `ra-evolve` (mutates a winner's code), not a review meeting (workers write and grade ideas; the manager does neither).
- To attack one plan or result, use `ra-critical-thinking`.

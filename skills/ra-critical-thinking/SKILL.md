---
name: ra-critical-thinking
description: Attack an idea, plan, result or design without the user. For each claim: what it assumes, what would kill it, the cheapest test, and its nearest existing twin. Use inside an idea round, before building on a plan, or when a result looks too good. Not a review meeting, and it never asks the user.
---

# RA Critical Thinking (`ra-critical-thinking`)

A critic finds where a route to the user's idea breaks, and what would have to exist to get past that spot. It never ends at "this cannot work": the idea is not on trial. It never asks the user. The critic is a fresh worker, never the target's author. In an idea round, see `ra-brainstorm`.

## Five lines per claim
For each claim (one thing the target says is true, will work, or was shown):
- `ASSUMES:` what must be true for it to work.
- `KILLS:` what would break it, and `TEST:` the cheapest experiment that would show it.
- `TWIN:` the nearest thing that already exists, then the concrete difference. `NO DIFFERENCE` makes it `DEAD` with `KILLED BY: RENAMED: <the twin>`.
- `BREAKS:` the invariant or user directive it violates, quoted, or `none`.
- `VERDICT:` `SURVIVES`, `NEEDS-TEST` or `DEAD`.

A `DEAD` adds `KILLED BY:` and, unless the kill is `RENAMED` or `SWAP`, `NEEDS:`: what would have to exist for it to work. The file ends with `## BUILD TARGETS`, the `NEEDS` lines worth building, best first.

A survivor still carries its `KILLS` and `TEST`: one with nothing that could kill it has not been thought about. A `NEEDS-TEST` claim's test is the first thing to run.

## What kills, and what does not
A kill cites something: an invariant (`INV-...`), a user directive (`U-...`), a dead end (`H...`), a named law or proof, the twin (`RENAMED`), or what it swapped the idea for (`SWAP`). Cited ids and quotes must be in the context file. Strange, unusual and not standard kill nothing; with nothing to cite, the verdict is `NEEDS-TEST` or `SURVIVES`.

Wrong:
```
- VERDICT: DEAD
- KILLED BY: too unusual
```
Right, if U-183 is the user's "it runs offline, on the phone":
```
- VERDICT: DEAD
- KILLED BY: DIRECTIVE: U-183
- NEEDS: an index small enough to live on the phone
```
A route that drops the idea for the normal thing is a `SWAP`, with no `NEEDS` line. For a project built without neural networks:
```
- VERDICT: DEAD
- KILLED BY: SWAP: a trained neural network classifier
```

## One target: `attack`
For one plan, report, result or design:
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" attack --workspace "." --target <file> --slug <name> --critic <worker>
```
It writes the critic's brief and context file under `research/ideas/`; no round, no gate, no state change.
1. Dispatch the critic fresh with the line `attack` prints, its name as the description.
2. It writes `research/ideas/CRITIQUE_<slug>.md`. Check it; send refused lines back to the critic:
   ```bash
   python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py" attack --workspace "." --check research/ideas/CRITIQUE_<slug>.md
   ```
3. Answer every entry in writing, `- <claim>: ACCEPTED - <what changes>` or `- <claim>: REJECTED - <why>`, then act on the accepted ones. Alone, they go under `## Manager answers` at the end of the critique. On a lab the critic owes a review meeting like any worker: they go in its `research/reviews/REVIEW_<n>.md`.

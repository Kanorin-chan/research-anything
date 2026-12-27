# RA Idea Rounds: `ra-brainstorm` + `ra-critical-thinking`: design

Date: 2026-12-10 · Target: the next RA release (on top of the unreleased v1.7.0 work) · Status: draft for Kano's approval

## 1. Why this exists

RA can check an idea, race it, lock it and bury it. It has nothing that **makes** one. On a novel project the ideas come out as the textbook answer, or do not come out at all.

Kano's words (2026-12-10):
- "i want RA have a skill call critical thinking. and brainstorm. Without the user."
- "not just review. RA need a mutation idea. a more creative idea."
- "KOIA already shows how it does not work properly. When we do brainstorm with user/self brainstorm. you feels like missing context. and its not a great approach. in this mode, you should be... more creative. should think in a mutated way...?"

What the code and a real run show:
- The only skills for thinking, `ra-grilling` and `ra-talk`, interview the user. Without the user they have nothing to do.
- The only place the agent is asked for its own different ideas is the Option Sweep table (REPORT.md Section 3, at least 3 approach families). The manager fills it alone, from inside its own run.
- The gate does refuse a blank sweep (`OPTION_SWEEP_PLACEHOLDERS`, `ra_gate.py`), but only at one door: leaving Stage 2 through `advance`. In `F:\koia-lab`, 8 of 21 hypothesis reports (H007, H014 to H020) still hold the blank template row `<approach family A>`. Those hypotheses ended or were parked before that door, so the check never ran.
- Review meetings are written by the same agent that did the work. The cold review is the only outside eye and it wakes only on a plateau lock.

"Missing context" means two things, and Kano confirmed both:
1. **The brainstorm does not know the project**: the user's directives, the dead ends, what the thing can already do. So the ideas are generic.
2. **The brainstorm does not know the world**: it never lists the full shelf of what exists, so it has nothing rich to mutate from.

## 2. What it is

Two new sub-skills that share one loop, the **idea round**:

- **`ra-brainstorm`** makes ideas. It loads the project, lists the shelf, then **mutates**: every new idea is an existing idea bent on purpose.
- **`ra-critical-thinking`** attacks ideas. For each one: what it assumes, what would kill it, and whether it is an old idea under a new name.

Mutation without attack gives wild junk. Attack without mutation gives safe boredom. The round runs both, in that order, with different fresh agents, and never asks the user anything.

The survivors become the Option Sweep. A hypothesis starts from a survivor, so the sweep can no longer be blank or written from inside the tunnel.

Both skills also work alone, outside a full RA run (§7).

How it sits next to what exists:
- **Option Sweep**: stays. The round is where its rows now come from.
- **`ra-evolve`**: mutates the *code* of a winner that already graduated. An idea round mutates *ideas* before anything is built.
- **Field experts** (`2026-11-11-field-experts-design.md`, not built): stays parked. This design borrows its "list first, then think" rule and its `[MEMORY]` / `[CHECKED]` tags. If panels are built later, an expert's catalogue can be a round's shelf.
- **`ra-grilling`**: stays the with-user interview. Unchanged.
- **Review meeting, cold review, plateau lock**: unchanged.
- Trigger overlap with `superpowers:brainstorming`, `perspectives` and the `thinking-*` skills: left as-is (Kano's standing ruling for RA sub-skills, 2026-11-08).

## 3. Goals, non-goals, anti-goals

**Goals**
1. RA can produce ideas that are not the textbook answer, with no user in the loop.
2. No idea is made before both contexts are loaded: the project (from the records) and the world (the shelf, by real names).
3. Every idea names its parent and the operator that bent it, so "creative" can be checked, not claimed.
4. Every idea is attacked by an agent that did not make it, before it can become a hypothesis.
5. A hypothesis on a full RA project starts from a survivor of a registered round, or from the user's own words.
6. Works on every harness RA supports. Checks live in the scripts, not only in Claude Code hooks.

**Non-goals**
- Not building the field-experts panel, rankers or its Stage 0 gate.
- Not changing review meetings, the cold review, the plateau lock or the scoreboard.
- Not making idea workers write code. They write `.md` under `research/ideas/` only.
- Not a general "be critical" reminder injected everywhere.

**Anti-goals** (failure even if it technically works)
- **A list of textbook answers with fancy names.** The obvious answer is written down first and then banned from the mutant list (§5.3).
- **A critic that kills an idea for being strange.** "Unfamiliar" is not a kill reason. A kill cites something (§5.4).
- **A critic that passes everything.** Every survivor still carries the cheapest test that would falsify it.
- **Asking the user to pick.** The Autonomy Contract stands. The round ends in a ranked list and RA races the top of it.
- **The manager writing its own ideas and grading them.** Mutator and critic are workers, and not the same worker.
- **A token burst on every small step.** One round serves a whole component until its survivors are used up (§6).

## 4. Where a round lives

`research/ideas/R001_<slug>/`

| File | Written by | Holds |
|---|---|---|
| `CONTEXT.md` | the script | the project, as bare facts |
| `IDEAS_<worker>.md` | each mutator (fresh worker) | the shelf, the obvious answer, the mutants |
| `CRITIQUE.md` | the critic (a different fresh worker) | the attack on every mutant, verdicts, the ranked survivors |

## 5. How a round runs

### 5.1 Open the round (manager)
`ra_ideas.py open --workspace . --slug <name> --question "<the one question>" [--component <stop-rule component>] [--seed "<an idea to start from>"]`

The question is one sentence about one thing ("how does she tell that cup B is the same kind of thing as cup A?"). A round with two questions is two rounds.

### 5.2 Know the project: `CONTEXT.md` (the script, not the manager)
The script builds it from the records with no manager reasoning in it:
- the aim (`VISION_AND_MISSION.md`) and every rule in `INVARIANTS.md`;
- the user's directives, verbatim, newest first (`DIRECTIVES.md`);
- what exists and works (`INVENTORY.md`: the brick, its status, its weakest link);
- the dead ends as facts: each graveyard and concluded hypothesis as `<name>: tried, scored <x>, failed because <y>` (the same facts the review-meeting injection already pulls);
- the lessons (`SELF_LEARNING.md`, the `Found` lines only);
- the question, and the seed if one was given.

No manager notes, no current favourite approach, no "I think". That is what keeps the workers out of the manager's tunnel.

### 5.3 Know the world, then mutate: `IDEAS_<worker>.md` (fresh mutator)
One brief per mutator from a new template, `MUTATOR_BRIEF.md`. The mutator gets `CONTEXT.md` and the brief, nothing else. Required parts, in this order:

1. `SHELF:` **list first, then think.** Everything that exists and touches the question, by its real name, one line each: methods, algorithms, mechanisms, papers, products, and things from nature or other trades. From memory first; names the mutants lean on get checked and tagged `[CHECKED: <source>]`, the rest stay `[MEMORY]`. Tripwire: at least 12 named entries from at least 3 different fields. Category names ("tree-based methods") do not count. The dead ends from `CONTEXT.md` are on the shelf too: a failed idea is a parent like any other.
2. `OBVIOUS:` the answer that came to mind first, in two lines. It is the textbook answer. It may enter the sweep as the baseline to beat. It may not be a mutant.
3. `MUTANTS:` each one as:
   - `M<n>: <short name>`
   - `PARENT:` one or two names, each of them on the shelf
   - `OPERATOR:` one of the operators below
   - `CHANGE:` what exactly was bent, in one line
   - `MECHANISM:` how it would work here, concretely enough to build a spike from
   - `PREDICTS:` what it should do better than `OBVIOUS`, and what it costs

**The operators** (the skill teaches each with a worked example):

| Operator | The move |
|---|---|
| `FLIP` | take an assumption the parent depends on and reverse it |
| `MERGE` | A + B: one parent's mechanism doing the other parent's job |
| `REMOVE` | delete the part everyone treats as required, and make the rest still work |
| `STEAL` | lift a mechanism from a far field (biology, logistics, music, games) and set it down here |
| `EXTREME` | push one property to its limit: zero, one, all, instant, never |

Rules for the mutator:
- No mutant without a parent and an operator. An idea with no parent is the textbook answer in a costume.
- At least 6 mutants, using at least 3 different operators, and at least one `STEAL` or `MERGE` across two fields.
- Strange is allowed. Whether it can be built is the critic's job, not the mutator's. The mutator does not judge its own mutants.
- It may not break an `INVARIANTS.md` rule. Bending anything else is the point.
- Before handing over, it answers a new worker-answered injection, `idea-handover`, in its file under `## Handover answers`: which names were checked and which are memory only; for each mutant, the nearest existing method and the concrete difference. This replaces the standard `worker-handover` questions for idea workers (§11.2).

How many mutators: the manager's call, 1 to 3. One is the minimum. Three, each told to lead with a different operator pair, is the full round for a decision that shapes the architecture. On 1-concurrency setups they run one after another as a baton relay.

### 5.4 Attack: `CRITIQUE.md` (fresh critic, never a mutator of this round)
From a new template, `CRITIC_BRIEF.md`. The critic gets `CONTEXT.md` and every `IDEAS_*.md`. For each mutant:

- `ASSUMES:` what must be true for it to work, one line each
- `KILLS:` what would break it, and `TEST:` the cheapest experiment that would show that
- `TWIN:` the nearest thing on the shelf or in the dead ends, and the concrete difference. If there is none, the verdict is `DEAD: RENAMED`.
- `BREAKS:` the invariant or user directive it violates, quoted, or `none`
- `VERDICT: SURVIVES | NEEDS-TEST | DEAD`

Rules for the critic:
- A `DEAD` needs `KILLED BY:` and it must cite something: an invariant, a user directive, a dead-end fact from `CONTEXT.md`, or a named law or proof. "Too strange", "unusual", "not standard" kill nothing.
- A `SURVIVES` still carries its `KILLS` and `TEST`. A survivor with nothing that could kill it has not been thought about.
- `NEEDS-TEST` survives into the ranking with its test named as the first thing to run.
- It ends with `RANKING:`, best first, by predicted outcome, cost and fit to this project, and `HYBRIDS:` for any two mutants worth merging.

### 5.5 Fewer than three survive
The kill reasons become parents. The manager opens a second pass in the same round (`ra_ideas.py open --round R001 --again`): the mutator gets the dead mutants and their `KILLED BY` lines and mutates **around the kill**. Two passes at most. After that the round registers with whatever survived, and the shortfall is shown on the board. A round where everything died is still registrable: its kill reasons are the record of what the next idea must get past.

### 5.6 Register
`ra_ideas.py register --workspace . --round R001`

The script checks, and refuses with the exact line that is wrong:
- shelf: at least 12 named entries, at least 3 fields;
- `OBVIOUS` present and not repeated as a mutant;
- at least 6 mutants, at least 3 operators, every `PARENT` found on that file's shelf, handover answers present;
- every mutant has a critique entry; every `DEAD` has a `KILLED BY`; every survivor has a `KILLS` and a `TEST`;
- the mutator files and the critique came from workers, and the critic is not one of the mutators (§11.2 says what counts as evidence).

On success it stores the ranked survivors in the state file, writes one `decide` entry to `research/DECISIONS.md` (survivor 1 first, the rest as alternatives), and counts as the review meeting for the round's workers.

## 6. How the survivors plug into RA

- **A hypothesis starts from a survivor.** `ra_gate.py new-hypothesis ... --ideas R001` on a full RA project. The script fills the Option Sweep rows in the new REPORT.md from the round's ranking (survivors as families, `OBVIOUS` as the baseline row), so the table starts filled. The manager adds ceiling and cost.
- **Or from the user's words.** `new-hypothesis ... --user-idea "<the user's exact words>"` needs no round. The user's idea always wins the right to be tried, like every other gate in RA. The board notes that no round ran, and the idea can be the `--seed` of a round.
- **Neither given**: `new-hypothesis` is refused, with both commands in the message.
- **A round belongs to a question, not to one hypothesis.** Later hypotheses on the same component reuse it and take the next unused survivor. That list is also the default for `stop-rule --if-never-works` and for the next family after a cold-review `SWITCH`. A new round is needed only when the survivors are used up.
- **The brick included.** On a novel project the brick is the decision everything is built around.
- **Exempt**: workspaces made by `/ra-workflow-map` or `/ra-systemic-debug`. A bug has a culprit, not a sweep. The exemption is a fact about the workspace, never a flag the manager can pass (§11.1).
- **Existing projects**: no retroactive block. `resume` prints that the open hypothesis has no round and recommends one. The rule applies from the next `new-hypothesis`.
- **Board**: `ra_gate.py board` lists each round: question, survivors used and left, and any shortfall.
- **The builder carries the idea.** The worker brief for a chosen survivor includes its mutant entry and its critique entry verbatim, so the builder knows the mechanism and what is expected to kill it.

## 7. Using the two skills alone

- **`/ra-brainstorm "<question>"`** in any folder. With `research/` present it runs the round as above. Without it, it creates `research/ideas/` only, the script builds `CONTEXT.md` from whatever project docs exist (README, CLAUDE.md, `docs/`), and nothing is gate-enforced. The result is the ranked survivors.
- **`/ra-critical-thinking <target>`** attacks one thing that already exists: a plan, a hypothesis report, a claimed result, a design doc. Same five lines per claim (`ASSUMES`, `KILLS` + `TEST`, `TWIN`, `BREAKS`, `VERDICT`), written by a fresh worker to `research/ideas/CRITIQUE_<slug>.md`. It asks the user nothing. The manager answers each point in writing: accepted and what changes, or rejected and why. This use is optional and has no gate.

## 8. Hook change

`ra_hooks.py` blocks a new dispatch while a worker's report is unreviewed (`review_pending`). A round dispatches up to 4 workers, so it would block after the first one. While a round is open, its named workers are exempt from that block; `register` is their review meeting and clears them. Nothing else changes: the manager still writes no code, and idea workers write only `.md` under `research/ideas/`.

## 9. Files touched (for the plan)

- New: `skills/ra-brainstorm/SKILL.md`, `skills/ra-critical-thinking/SKILL.md` (+ `agents/openai.yaml` each).
- New: `scripts/ra_ideas.py` (`open`, `register`, `show`, `close`, `attack`). A round's record is `research/ideas/<round>/ROUND.json`, the way `ra-evolve` keeps `EVOLVE.json`. Shared pieces go in `scripts/ra_common.py`.
- New templates in `resources/templates/`: `MUTATOR_BRIEF.md`, `CRITIC_BRIEF.md`, `IDEAS.md`, `CRITIQUE.md`.
- `scripts/ra_gate.py`: `new-hypothesis --ideas / --user-idea`, sweep pre-fill, `board` and `resume` lines, cold-review next-family default.
- `scripts/ra_hooks.py`: the exemption in §8.
- `install.py`: both names in `ALL_SKILLS`.
- Root `SKILL.md`: the skills table, Product Loop step 5, Stage 2. `skills/ra-ask/SKILL.md`: the router. `README.md`: the suite table, CLI reference, changelog. Repo `CLAUDE.md` is already correct.
- `tests/test_ideas.py`, built from real shapes: a koia-lab style report with the blank sweep, a round with a renamed twin, a critic that kills with no citation, a critic that is also a mutator.
- Verification as for earlier releases: the full test suite, a scenario run of the scripts, and one live round on the installed skill with fresh workers on a real question.

## 10. Who decided what

**Kano decided:** two skills, called brainstorm and critical thinking; they run without the user; it is more than a review; ideas come by mutation and should be more creative; both kinds of missing context are real (the project and the world); approach A (two small skills on one loop, with a gate, field-experts panel left parked).

**My calls (Kano can overrule):** the names `ra-brainstorm` / `ra-critical-thinking` and "idea round"; the five operators; `OBVIOUS` written first and banned as a mutant; the script, not the manager, writing `CONTEXT.md`; the mutator writing the shelf itself (listing is what primes it); the numbers (12 shelf entries, 3 fields, 6 mutants, 3 operators, 3 survivors, 2 passes, 1 to 3 mutators); a kill must cite something; a round per question, reused down the list; the gate sitting on `new-hypothesis` with `--user-idea` as the user's door; the brick included; debug and map workspaces exempt; no retroactive block; critical thinking gated only inside a round.

**Left to the builder:** exact message wording; validation regexes; state-file schema; how `open` names the workers so the hook can match them; how `CONTEXT.md` is trimmed when `DIRECTIVES.md` is very long (koia-lab has 185 entries); the worked example for each operator; test structure.

## 11. Builder-check resolutions (2026-12-10)

A fresh reviewer read this design against the code and asked four things. None needed Kano; all four are my calls.

**11.1 How the gate knows a workspace is exempt.** By how the workspace was made, recorded once in the state file:
- `ra_gate.py init` marks it a **lab**. The round rule applies.
- The auto-init done by `map-context` (the path `/ra-workflow-map` and `/ra-systemic-debug` use) marks it a **fix** workspace. Exempt.
- An existing workspace with no mark counts as a lab when `research/INVENTORY.md` is filled in (`is_inventory_populated`); every workspace gets the blank template, only full RA fills it.
- Running `init` on a fix workspace turns it into a lab. Nothing turns a lab back.
- There is no per-hypothesis `--bugfix` flag: a flag the manager can pass is a side door. A bug fix inside a lab enters by `--user-idea` (the user's report, in their words) or by a round.

**11.2 What counts as "came from a worker".** A tripwire, stated honestly as one: no script can prove who typed a file.
- Each round worker is named at `open` (`--mutators a b c --critic d`). `register` needs every named worker to have a dispatch record and a finished hand-back, and the critic's name to differ from every mutator's.
- Dispatch goes through a new `ra_context_harness.py fork --ideas <round>` mode: a fresh session, no snapshot, and the packet is `CONTEXT.md` plus the brief. (The field-experts design already called for a snapshot-free expert mode; this is that.) `ra_context_harness.py` joins the files touched.
- On Claude Code a native `Agent` dispatch recorded by the hook counts as well. On harnesses without hooks, fork and baton are required.
- Both review-pending blocks (the hook's and `ra_context_harness.py`'s) exempt a round's named workers while it is open.
- Idea workers answer `idea-handover` (a new worker-answered template in `resources/injections/`), not `worker-handover`. `handover_problems()` takes the moment as a parameter.
- The README's limits section gets one line: the round checks names and records, not authorship.

**11.3 What "used" means, and short rounds.**
- A survivor is **used** when its family was actually raced (it has a scoreboard round) or was retired (`SWITCH`, or a concluded hypothesis that built it). Opening a hypothesis uses nothing by itself.
- The sweep pre-fill writes every survivor not yet used, plus `OBVIOUS` as the baseline row.
- For a round-backed hypothesis, `advance` accepts the rows the round gave, even when that is fewer than 3; the shortfall is on the board. A row the manager adds by hand is allowed, is marked `(manager)`, and does not count toward the round.
- `--ideas R001` is refused when every survivor is used or the round is all dead. The message says to open a new round seeded with the kill reasons. If that round also ends all dead, the sweep is exhausted, which is already a moment where the Autonomy Contract has RA ask the user once.

**11.4 The second pass on disk.**
- Mutator file: `IDEAS_<worker>_p2.md`. It may point at the first pass's shelf and add to it; no second 12-entry minimum. At least 3 mutants; each `PARENT` is a dead mutant or a shelf entry, and each names the `KILLED BY` line it gets around.
- A new fresh critic writes `CRITIQUE_p2.md`. It may not be a mutator from either pass.
- Survivors are counted across both passes. The final `RANKING` lives in the last critique and ranks all of them.

## 12. Repoint: the idea stays in the centre (Kano, 2026-12-10, during the build)

Kano's words:
- "RA is not just a skill to "research" do you get what i mean."
- "the whole idea of RA is to makes novelty idea works."
- "to be honest, i think RA failed at every task of tis now. ... ((maybe not all)"
- "when its something... hit AI self wall. AI dint able to think or reason out. or make something. (out of nothing) or i can say its not never out of nothing. its always something."

What this means: the user already has the idea, and it is one nothing off the shelf fits. RA does not exist to find ideas; it exists to make that idea work. An idea round is not an idea generator with a judge. It is how RA gets the user's idea past a wall. Where this section and §1 to §11 disagree, this section wins.

**12.1 The idea is fixed; the route is what mutates.**
- `CONTEXT.md` opens with `## THE IDEA`: the user's idea as `VISION_AND_MISSION.md` and the directives state it, and one line: "This is fixed. You are looking for a way to make it work, not for something to do instead."
- The round's question is always of the form "how do we make <this part of the idea> work".
- A mutant is a route to the idea. A mutant that swaps the idea for the normal thing has failed, however good it is. The critic marks it `DEAD` with `KILLED BY: SWAP: <what it swapped the idea for>`. `SWAP` is a sixth `KILLED BY` kind; it needs at least 15 characters after the kind.

**12.2 The obvious answer guards against the swap.**
- The mutator still writes `OBVIOUS` first and may not use it as a mutant.
- It adds one line under it: `FITS THE IDEA: YES | NO - <why>`. `NO` means the obvious answer is the thing the idea refuses (for a no-neural-network project: "use a neural network").
- `FITS THE IDEA: YES`: it may enter the sweep as the baseline row, as before.
- `FITS THE IDEA: NO`: it is recorded in the round as **not doing**, is never a sweep row and never a fallback, and the sweep pre-fill writes the line `- **Not doing**: <text>` under the table instead of a baseline row.

**12.3 A critic never ends at "this cannot work".**
- Every `DEAD` (except `RENAMED` and `SWAP`) carries one more line: `NEEDS: <what would have to exist for this to work>`: a new mechanism, a new piece, an assumption to drop. `register` refuses a `DEAD` without it.
- The critic's job is to find where the route breaks so that spot can be built, not to vote on whether the idea deserves to live. The critique may never say the idea itself cannot work.
- `CRITIQUE.md` ends with `## BUILD TARGETS`: the `NEEDS` lines worth building, most promising first. When fewer than three mutants survive, the build targets are what the second pass mutates toward, and in an all-dead round they are the round's result: the next thing to build.

**12.4 It is never nothing.**
- "No mutant without a parent" is the method, not only a check. The brief says so in plain words: you do not have nothing; everything new is made from things that were already there.
- The shelf must draw on four sources and tag each entry with one: `WORLD` (what exists out there), `PROJECT` (what this project has already built, from `WHAT EXISTS`), `USER` (something the user said, with its `U-` id), `WALL` (a dead end or a kill reason). A shelf with no `PROJECT` or `USER` entry is refused when `CONTEXT.md` has any to offer. The shelf line format becomes `- <name> | <field> | <WORLD|PROJECT|USER|WALL> | [MEMORY] or [CHECKED: <source>] | <one line>`.

**12.5 Worker names are fresh.** A second pass uses names not used anywhere in the first pass, and `register` only accepts worker evidence newer than the moment that pass was opened (`ROUND.json` keeps `opened_at` and `opened_at_p2`).

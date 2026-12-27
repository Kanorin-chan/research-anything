# RA Map, Compass and Presentation: design

Date: 2026-12-11 · Target: the next RA release, built right after idea rounds (`2026-12-10-idea-rounds-design.md`) · Status: Kano said build without waiting for him ("sure. just build it i guess. no need to wait for me this"); every choice below not quoted from him is my call.

## 1. Why this exists

Kano's words (2026-12-11):
- "RA also need to add something. 1. Presentation. - Not everyone knows whats working behind... So your presentation should be fair clear. Easy understanding. Lesser technical unless user ask for."
- "2. Inventory mapping. Before this, your inventory doesnt consist enough proper data. \ things that you have or you need. nothing state."
- "3. Your workflow. You jump from one the three. skipping almost everything basis."
- "like when you are working on something. you tend to skip some important things.. like in KOIA, you kept working on the wrong part. which things i need most is never touched. or core data never reach."
- "i already tell you most of the thing. core is named. but you just never work it out...."

What the records show:
- `resources/templates/INVENTORY.md` has "what we already have" and "known vs unknown parts". It has no list of what the idea **needs**. In `F:\koia-lab` such a list exists only because Kano forced a section 0 into the file by hand (her spec as checkboxes: parts, functions, data, methods).
- RA picks work by "the brick's weakest link", a score on whatever already runs. Nothing asks what the user needs most. In koia-lab, hypotheses H009, H010 and H013 are all benches (the ruler, rebuilt), while the centre of the idea had no work reaching it: 22 hypotheses, none proven.
- The core was never unnamed. It was in the user's directives and the inventory the whole time. The agent worked around it, because the core is the new part and the new part is where it does not know what to do. That is the same wall the idea round exists for.
- Everything RA shows is written for the agent: stages, gates, hypothesis ids, `RA_SCORE`. Nothing is written for the person whose idea it is.

## 2. What it is

Three parts of one loop: **map** what the idea needs, **go at the core**, and when the core hits a wall, **build from what is on the table** (an idea round). Then **show it in plain words**.

1. **The need map**: a new first section of `INVENTORY.md` listing everything the idea needs, each marked have, partly or missing, with the core marked.
2. **The compass**: every piece of work says which need it serves. Work that keeps landing away from the core is caught, and a wall at the core opens an idea round instead of a side job.
3. **Presentation**: a plain-language status for the user, built from the records, with the technical layer only on request.

## 3. Goals, non-goals, anti-goals

**Goals**
1. Before any hypothesis on a lab, the page states what the idea needs, what exists, what is missing, and which needs are the core.
2. The core comes from what the user already said. RA does not ask the user to name it again.
3. The core is worked first and keeps being worked. Support work is allowed only when the core needs it now.
4. Working around the core is caught by the scripts and shown on the board every time.
5. A user who knows nothing about RA's machinery can read where their idea stands.

**Non-goals**
- No new sub-skill. This lives in the main skill, `ra_gate.py`, `ra_common.py` and `ra_ideas.py`.
- No web page or chart generator. Plain text only.
- No change to the plateau lock, scoreboard, review meetings or safety harness.

**Anti-goals**
- **A need map filled with the agent's own favourite parts.** A `CORE` row without the user's words behind it is refused.
- **Paperwork that replaces the work.** One page, one flag on `new-hypothesis`, one line on the board. No new files to maintain per hypothesis.
- **A "plain" report that hides bad news.** Missing stays missing in plain words too.
- **Asking the user what matters.** They said it. Read it.

## 4. The need map (`INVENTORY.md` section 0)

```markdown
## 0. What the Idea Needs (the need map)
> Everything the idea needs to exist, in the user's own terms. Built from what the user already said. CORE = what everything else exists for.

| ID | Need | Kind | Core | State | Where it is, or what is missing | From |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| N-01 | <the need, in plain words> | <PART / FUNCTION / DATA / METHOD> | <CORE / for N-xx / -> | <HAVE / PARTLY / MISSING> | <path or item from section 1; or what is not there> | <U-012, or a quoted line of the vision> |
```

Rules, checked by the script:
- At least one row. Every row has an id (`N-<digits>`, unique), a kind from the four, and a state from the three.
- At least one `CORE` row. Every `CORE` row's `From` holds a `U-<digits>` id that exists in `DIRECTIVES.md`, or a quoted phrase found in `VISION_AND_MISSION.md`. A core without the user's words is refused.
- `Core` is `CORE`, `for N-xx` (support: this need exists so that core need can work; the id must be a `CORE` row), or `-`.
- A `HAVE` or `PARTLY` row says where it is. A `MISSING` row says what is not there.
- Section 3 (the brick) gains one line: `- **Runs through the core**: <YES: N-01, ... / NO: why not yet>`. A brick whose data never reaches the core is not yet the brick. `NO` is allowed and is shown on the board.

`is_inventory_populated` (the Stage 1 to 2 gate that already exists) now also needs a valid need map on a lab workspace. The map is the manager's page: a `.md` it edits itself, updated whenever a need changes state.

## 5. The compass

- **Every hypothesis serves a need.** `new-hypothesis ... --serves N-01[,N-04]` on a lab. With `--ideas R001` it defaults to the round's need (below). Stored in the state file; refused when an id is not on the map.
- **On core / off core.** A hypothesis is on core when it serves at least one `CORE` need. Anything else is off core, support rows (`for N-xx`) included.
- **Off-core work must say what it unblocks.** An off-core hypothesis needs `--because "<why the core cannot move without this, now>"` (at least 20 characters), recorded and shown on the board.
- **Running from the core is caught.** After 2 off-core hypotheses in a row, the next off-core `new-hypothesis` is refused. The message names the core needs and their states and gives the two ways forward: open a hypothesis on the core, or, when the core is stuck, open a wall round (below). The user's words override it (`--user-approved`), like every other gate. Opening an on-core hypothesis resets the count.
- **The board says it every time.** Directly under the aim: one line per core need, in the need's own words, with its state and when it was last worked ("never", or the hypothesis and how many hypotheses ago). When the off-core count is 1 or more: `OFF CORE x<n>`. When a concluded-PROVEN hypothesis served a need still marked `MISSING`: a one-line mismatch note. When the brick does not run through the core: one line.
- **A lab cannot open its next hypothesis without a map.** Existing labs included: the open hypothesis continues, the next `new-hypothesis` is refused until section 0 is valid. `resume` says so and points at whatever the project already has (koia-lab: its hand-made section 0). This is retroactive on purpose; it is the fix for the project that showed the problem.
- **Keeping the map true.** `conclude` and `graduate` print the needs the hypothesis served and ask for the row update. No block; the board's mismatch note carries it.

### The wall

A wall is the moment RA is about to give up on a core need: about to park it, about to do a side job instead, about to ask the user what to do, or out of survivors after a falsified attempt.

- `ra_ideas.py open --need N-01 --wall --tried "<what was tried and where it stopped>"`: the question is formed from the need ("how do we make <need> work"), and `CONTEXT.md` gains `## THE WALL` with the `--tried` text plus the facts of every concluded hypothesis that served that need. `--need` without `--wall` is the ordinary round on a need.
- A round opened with `--need` stores it; `new-hypothesis --ideas` inherits it as `--serves`.
- The Autonomy Contract changes: an exhausted sweep or five falsifications on a core need no longer go straight to the user. A wall round runs first. RA asks the user only when a wall round also ends with nothing surviving, and then it brings the build targets with it.
- The off-core refusal and the `conclude --verdict FALSIFIED` output of an on-core hypothesis both print the exact wall-round command.

## 6. Presentation

- **`ra_gate.py tell`** prints the status for the user, from the records, in this order: **The idea** (the aim), **The core** (each core need in its own words and whether it exists yet), **What works now** (needs marked HAVE), **What is still missing** (PARTLY and MISSING, core first), **What just happened** (the plain summaries of the last 3 concluded hypotheses), **What is next** (the open hypothesis's plain summary, or the next decision), **What I need from you** (only when something is waiting on the user; otherwise the line is left out). No ids, stage names, scores or file paths. `tell --technical` adds them in brackets after each line.
- **Plain summary.** `HYPOTHESIS_REPORT.md` gains, at the top, `- **Plain summary**: <one or two sentences a person outside the project can follow: what this tries, and when concluded, what happened>`. `advance` out of Stage 2 and `conclude` refuse the unfilled placeholder. `tell` is assembled from these lines and the need map's own wording, so the script never has to translate jargon.
- **How the manager talks to the user** (main skill, a short section): what changed for their idea first; plain words first, the real term once in brackets; a number always with what it means ("she recognised 3 of 10 new cups", not a bare score); bad news stated as plainly as good; no stage numbers or hypothesis ids unless the user uses them or asks; technical detail on request.
- **A reminder at the moments RA speaks to the user.** A new reminder-level injection, `user-update`, shown by `conclude`, `graduate`, and whenever a gate tells the manager to ask the user: three lines restating the rules above and pointing at `ra_gate.py tell`.

## 7. Existing projects

- No need map: the next `new-hypothesis` is refused (§5). Everything else keeps working.
- Reports without a `Plain summary` line: `conclude` asks for it on the open hypothesis only; old reports are left alone and `tell` skips them.
- Fix workspaces (made by `/ra-workflow-map` or `/ra-systemic-debug`) are exempt from the map, `--serves` and the off-core count.

## 8. Who decided what

**Kano decided:** RA needs presentation that is clear, easy and less technical unless asked; an inventory that states what you have and what you need; a workflow that stops working on the wrong part and reaches what he needs most; the core is already named in what he said and RA must work it, not ask again; build it without waiting for him.

**My calls:** the table and its columns; four kinds, three states; `CORE` needing the user's words; `for N-xx` support rows; "Runs through the core" on the brick; `--serves` and `--because`; the off-core limit of 2; the retroactive map requirement; the wall round and its `--tried`; the Autonomy Contract change; `tell` and its sections; the `Plain summary` line; the `user-update` reminder; no new sub-skill.

**Left to the builder:** message wording; regexes; state keys; how `tell` wraps text; test structure.

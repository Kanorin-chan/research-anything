# RA Idea Rounds Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give RA two sub-skills, `ra-brainstorm` and `ra-critical-thinking`, that make and attack ideas with no user in the loop, and make every new hypothesis on a lab workspace start from a survivor of a registered idea round or from the user's own words.

**Architecture:** A new script, `scripts/ra_ideas.py`, owns the idea round: it builds `CONTEXT.md` from the records, writes worker briefs, validates the workers' files and stores the round in `research/ideas/<round>/ROUND.json` (the pattern `ra_evolve.py` uses with `EVOLVE.json`). `ra_gate.py` reads that record at `new-hypothesis`, pre-fills the Option Sweep and shows rounds on the board. `ra_hooks.py` and `ra_context_harness.py` let a round's named workers through the review-pending block while the round is open.

**Tech Stack:** Python 3.8+ stdlib only. pytest for tests (`python -m pytest -q tests`, never `-I`).

**Spec:** `docs/design/2026-12-10-idea-rounds-design.md`. Read it whole before any task; §11 holds the rulings.

## Global Constraints

- Read the repo `CLAUDE.md` read-list first: `SKILL.md`, `README.md`, the sub-skill you touch, every file in `docs/design/` and `docs/plans/`.
- Stdlib only. No new dependency.
- LF line endings in every file written. Read worker-written files as `utf-8-sig`, and accept CRLF.
- Search `scripts/` before writing any function. Import from `ra_common.py`; never copy a helper.
- Never edit `skills/research-anything/`; it is a mirror the installer syncs.
- **No commits.** Kano commits on request. Where a task says "Checkpoint", run the tests named and stop.
- Do not bump any version string and do not tag. The release is Kano's call.
- The numbers, verbatim from the spec: shelf at least **12** named entries from at least **3** fields; at least **6** mutants using at least **3** operators, at least one `STEAL` or `MERGE` whose two parents come from different fields; **3** survivors wanted; **2** passes at most; **1 to 3** mutators; second pass at least **3** mutants.
- The operators, exactly: `FLIP`, `MERGE`, `REMOVE`, `STEAL`, `EXTREME`.
- Verdicts, exactly: `SURVIVES`, `NEEDS-TEST`, `DEAD`.
- Every refusal names the file and the line that is wrong, in the `[RA IDEAS] REFUSED: ...` style of the other scripts.
- A mutant's name is its approach-family name, so it must match `FAMILY_RE` in `ra_gate.py` (`[A-Za-z0-9_-]`), and be unique in its round.

## Review Focus

1. A worker writes `**PARENT:**`, `Parent:` or `- parent :` instead of `- PARENT:`. Expected: the parser accepts bold, any case and loose spacing around the colon.
2. Two mutators give two mutants the same name. Expected: `register` refuses and names both files.
3. `DIRECTIVES.md` is very long (koia-lab has 185 entries). Expected: `CONTEXT.md` keeps the newest 60 verbatim, says how many older ones were left out and where to read them, and never crashes.
4. A round is opened and never registered. Expected: only one round can be open; the board shows it; `close` abandons it and its workers go back to the normal review rule.
5. A worker file has a BOM, CRLF, or non-ASCII text on a cp932 Windows console. Expected: parsed the same; nothing printed raises `UnicodeEncodeError`.

---

## File formats (every task relies on these)

`research/ideas/R001_<slug>/` holds `ROUND.json`, `CONTEXT.md`, `MUTATOR_BRIEF_<worker>.md`, `CRITIC_BRIEF.md`, `IDEAS_<worker>.md`, `CRITIQUE.md`, and for a second pass `IDEAS_<worker>_p2.md`, `CRITIC_BRIEF_p2.md`, `CRITIQUE_p2.md`.

**`IDEAS_<worker>.md`**

```markdown
# IDEAS - R001 - <worker>

## SHELF
- <Real name> | <field> | [MEMORY] | <one line>
- <Real name> | <field> | [CHECKED: <source>] | <one line>

## OBVIOUS
<the first answer that came to mind, two lines>

## MUTANTS

### M1: <family-name>
- PARENT: <shelf name>; <shelf name>
- OPERATOR: MERGE
- CHANGE: <what was bent>
- MECHANISM: <how it works here>
- PREDICTS: <better than OBVIOUS at what, and the cost>

## Handover answers
1. ...
2. ...
3. ...
```

A second-pass mutant adds `- AROUND: <the KILLED BY line it gets past>`, and its `PARENT` may be a dead mutant's name.

**`CRITIQUE.md`**

```markdown
# CRITIQUE - R001 - <critic>

## M: <family-name>
- ASSUMES: <...>
- KILLS: <...>
- TEST: <the cheapest experiment>
- TWIN: <nearest existing thing> - <the concrete difference, or NO DIFFERENCE>
- BREAKS: none
- VERDICT: DEAD
- KILLED BY: DIRECTIVE: U-183

## RANKING
1. <family-name>
2. <family-name>

## HYBRIDS
- <family-name> + <family-name>: <why>
```

`KILLED BY` kinds: `INVARIANT`, `DIRECTIVE`, `DEAD-END`, `LAW`, `RENAMED`. For the first three, the text after the kind must contain an id (`INV-…`, `U-…`, `H…`) or a quoted phrase that appears in `CONTEXT.md`. `LAW` needs at least 15 characters naming it. `RENAMED` needs the twin's name and is required when `TWIN` says `NO DIFFERENCE`.

**`ROUND.json`**

```json
{
  "id": "R001", "slug": "same-kind", "question": "...", "component": "", "seed": "",
  "status": "OPEN", "opened_at": "<iso>", "registered_at": "", "pass": 1,
  "mutators": ["mut-a", "mut-b"], "critic": "crit-a",
  "mutators_p2": [], "critic_p2": "",
  "obvious": [{"worker": "mut-a", "text": "..."}],
  "survivors": [{"family": "echo-gate", "worker": "mut-a", "verdict": "SURVIVES", "rank": 1, "pass": 1,
                 "predicts": "...", "test": "..."}],
  "dead": [{"family": "x", "worker": "mut-b", "killed_by": "DIRECTIVE: U-183", "pass": 1}],
  "shortfall": 0
}
```

`status` is `OPEN`, `REGISTERED` or `ABANDONED`.

---

## Amendment A (spec §12, added during the build; binding on Tasks 2, 3, 4, 6)

Read spec §12. Where it differs from the text below it, §12 wins. In short:
- `CONTEXT.md` starts with `## THE IDEA` (before `QUESTION`): the aim plus the fixed-idea line from §12.1.
- Shelf line: `- <name> | <field> | <WORLD|PROJECT|USER|WALL> | [MEMORY] or [CHECKED: <source>] | <one line>` (five parts). `register` refuses a shelf with no `PROJECT` and no `USER` entry when `CONTEXT.md` has a non-empty `WHAT EXISTS` or `THE USER SAID`.
- Under `## OBVIOUS`, a line `FITS THE IDEA: YES | NO - <why>`. `ROUND.json` `obvious` entries gain `"fits": true|false`.
- `KILLED BY` kinds: `INVARIANT`, `DIRECTIVE`, `DEAD-END`, `LAW`, `RENAMED`, `SWAP`. Every `DEAD` except `RENAMED` and `SWAP` needs a `- NEEDS: <...>` line. `ROUND.json` `dead` entries gain `"needs"`.
- `CRITIQUE.md` ends with `## BUILD TARGETS` (after `## HYBRIDS`); `ROUND.json` gains `"build_targets": [str]`. Required non-empty when fewer than 3 mutants survive.
- Pass-2 worker names must be unused in pass 1; `ROUND.json` gains `opened_at_p2`; worker evidence must be newer than the pass's open time.
- Task 4 pre-fill: an `OBVIOUS` with `fits: false` is written as `- **Not doing**: <text>` under the table, never as a row.
- Also fix (found by Task 2): `ra_common.py` defines `_PLACEHOLDER_RE` twice; the second (injection slots) shadows the first, so `board_aim` and `brick_status` no longer see `<...>` placeholders. Rename the injection one to `_SLOT_RE`, with a test that `board_aim` returns "" for the untouched VISION template.

---

### Task 1: Shared round helpers and the `idea-handover` template

**Files:**
- Modify: `scripts/ra_common.py` (new block after `lab_reviews`, near line 1205)
- Create: `resources/injections/idea-handover.md`
- Test: `tests/test_ideas.py`

**Interfaces:**
- Produces, all in `ra_common.py`:
  - `ideas_root(workspace: Path) -> Path` : `<workspace>/research/ideas`
  - `list_rounds(workspace: Path) -> List[Dict[str, Any]]` : every readable `ROUND.json`, sorted by id; `[]` when none
  - `load_round(workspace: Path, rid: str) -> Tuple[Path, Dict[str, Any]]` : the round dir and its record; raises `KeyError` when missing
  - `save_round(rdir: Path, meta: Dict[str, Any]) -> None` : atomic, LF, uses `_atomic_write`
  - `open_round_workers(workspace: Path) -> List[str]` : every mutator and critic name (both passes) of rounds whose status is `OPEN`; never raises
  - `survivor_used(state: Dict[str, Any], family: str) -> bool` : true when any hypothesis scoreboard holds a round for `approach_key(family)` or that approach's status is retired
  - `unused_survivors(state: Dict[str, Any], meta: Dict[str, Any]) -> List[Dict[str, Any]]` : `meta["survivors"]` in rank order, minus used ones
- Consumes: `_atomic_write`, `approach_key`, `sb_get`, `check_answers`, `load_injection` (all existing).

- [ ] **Step 1: Write the failing tests** in `tests/test_ideas.py` (header copied from `tests/test_evolve.py`: `ROOT`, `sys.path` insert, `import ra_common as rc`):

```python
def test_round_record_round_trips(tmp_path):
    rdir = rc.ideas_root(tmp_path) / "R001_same-kind"
    rdir.mkdir(parents=True)
    meta = {"id": "R001", "status": "OPEN", "mutators": ["mut-a"], "critic": "crit-a",
            "mutators_p2": ["mut-c"], "critic_p2": "", "survivors": []}
    rc.save_round(rdir, meta)
    assert b"\r\n" not in (rdir / "ROUND.json").read_bytes()
    assert rc.load_round(tmp_path, "R001")[1]["mutators"] == ["mut-a"]
    assert rc.open_round_workers(tmp_path) == ["mut-a", "crit-a", "mut-c"]


def test_open_round_workers_ignores_registered_and_broken(tmp_path):
    for rid, status in (("R001_a", "REGISTERED"), ("R002_b", "ABANDONED")):
        d = rc.ideas_root(tmp_path) / rid
        d.mkdir(parents=True)
        rc.save_round(d, {"id": rid[:4], "status": status, "mutators": ["m"], "critic": "c"})
    bad = rc.ideas_root(tmp_path) / "R003_c"
    bad.mkdir()
    (bad / "ROUND.json").write_text("{not json", encoding="utf-8")
    assert rc.open_round_workers(tmp_path) == []


def test_survivor_used_when_raced_or_retired():
    state = {"scoreboard": {"H001_x": {"approaches": {
        "echo-gate": {"rounds": [{"score": 0.4}], "status": "RACING"},
        "far-steal": {"rounds": [], "status": "SWITCHED"},
        "untouched": {"rounds": [], "status": "RACING"}}}}}
    assert rc.survivor_used(state, "echo-gate") and rc.survivor_used(state, "far-steal")
    assert not rc.survivor_used(state, "untouched") and not rc.survivor_used(state, "never-seen")


def test_idea_handover_has_three_questions():
    assert len(rc.load_injection("idea-handover")["questions"]) == 3
    assert rc.check_answers("1. a\n2. b\n3. c\n", "idea-handover") == []
```

Before writing the third test, open `sb_get` and `RETIRED_STATUSES` and match the real scoreboard shape and status names; fix the fixture, not the helper, if they differ.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ideas.py`. Expected: 4 failures, `AttributeError` / missing injection.

- [ ] **Step 3: Create `resources/injections/idea-handover.md`** with this exact body (frontmatter in the same shape as `worker-handover.md`; `level: answer`):

```markdown
---
moment: idea-handover
level: answer
placeholders: [worker, round]
---
# Idea handover
Mutator {worker}, before you hand round {round} back: answer in your IDEAS file under `## Handover answers`. One answer per number, 1. to 3.:
1. Which shelf names did you check, and where? Which are from memory only?
2. For each mutant: what is the nearest thing that already exists, and what is the concrete difference?
3. Which mutant is closest to your OBVIOUS answer, and what stops it from being the same thing?
```

- [ ] **Step 4: Implement the seven helpers** in `ra_common.py`. `list_rounds` and `open_round_workers` swallow every read error (the hooks call them).

- [ ] **Step 5: Run** `python -m pytest -q tests/test_ideas.py tests/test_injections.py`. Expected: all pass.

- [ ] **Step 6: Checkpoint.** No commit.

---

### Task 2: `ra_ideas.py open`: the round, `CONTEXT.md` and the briefs

**Files:**
- Create: `scripts/ra_ideas.py`
- Create: `resources/templates/MUTATOR_BRIEF.md`, `resources/templates/CRITIC_BRIEF.md`, `resources/templates/IDEAS.md`, `resources/templates/CRITIQUE.md`
- Test: `tests/test_ideas.py`

**Interfaces:**
- Consumes: Task 1 helpers; from `ra_common`: `board_aim`, `read_directives`, `brick_status`, `read_lessons`, `graveyard_facts`, `read_state`, `render_injection`.
- Produces:
  - CLI `ra_ideas.py open --workspace W --slug S --question Q --mutators A [B C] --critic D [--component C] [--seed TEXT]`
  - CLI `ra_ideas.py open --workspace W --round R001 --again --mutators A [..] --critic D`
  - CLI `ra_ideas.py close --workspace W --round R001 --reason TEXT`
  - CLI `ra_ideas.py show --workspace W [--round R001]`
  - `build_context(workspace: Path, question: str, seed: str) -> str`
  - `DIRECTIVE_CAP = 60`
- Shape the script like `ra_evolve.py`: `fail(msg, code=2)`, `_utf8_console()`, `build_parser()`, `main()`.

`CONTEXT.md` sections, in this order, each a `##` heading: `QUESTION`, `SEED` (only when given), `AIM`, `INVARIANTS` (the file verbatim), `WHAT EXISTS` (the INVENTORY section 3 lines: brick status and weakest link), `THE USER SAID` (newest first, `U-id: quote`, capped at `DIRECTIVE_CAP`, then one line `(<n> older directives are in research/DIRECTIVES.md)`), `DEAD ENDS` (`graveyard_facts`, one per line), `LESSONS` (`read_lessons(workspace, n=0)` returns none, so pass a large `n`).

Without `research/.ra_state.json` (standalone use): create only `research/ideas/`; `CONTEXT.md` holds `QUESTION`, `SEED`, and `PROJECT DOCS` = `README.md` and `CLAUDE.md` verbatim up to 200 lines each, plus the titles of `docs/**/*.md`.

`open` rules: names must match `[A-Za-z0-9_-]+`; 1 to 3 mutators; the critic is not a mutator; refuse while another round is `OPEN`. `--again` needs a round whose first pass has a `CRITIQUE.md`, sets `pass` to 2, refuses a third pass, and refuses a critic or mutator name already used as the other role in either pass.

The brief templates carry the rules of spec §5.3 and §5.4 word for word in meaning, the operator table, the file format from "File formats" above, the path to write, and for the mutator the rendered `idea-handover` text. `MUTATOR_BRIEF_<worker>.md` for a 2 or 3 mutator round tells each worker which operator pair to lead with: worker 1 `FLIP` + `REMOVE`, worker 2 `MERGE` + `STEAL`, worker 3 `EXTREME` + `STEAL`. `open` prints, per worker, the brief path and the one line to dispatch it.

- [ ] **Step 1: Write the failing tests.** Helper `run(ws, *args)` as in `tests/test_evolve.py` but pointed at `ra_ideas.py`. A lab fixture: `make_ws` from `tests/test_permissions.py`, then write `research/DIRECTIVES.md` with 70 entries in the `## U-001` / `> quote` shape `read_directives` parses.

```python
def test_open_writes_round_context_and_briefs(tmp_path):
    ws = lab(tmp_path)
    code, out = run(ws, "open", "--slug", "same-kind", "--question", "how does she tell cup B is a cup?",
                    "--mutators", "mut-a", "mut-b", "--critic", "crit-a")
    assert code == 0, out
    rdir = ws / "research" / "ideas" / "R001_same-kind"
    ctx = (rdir / "CONTEXT.md").read_text(encoding="utf-8")
    assert "how does she tell cup B is a cup?" in ctx
    assert "U-070" in ctx and "U-011" in ctx and "U-010" not in ctx
    assert "(10 older directives are in research/DIRECTIVES.md)" in ctx
    assert ctx.index("U-070") < ctx.index("U-011")
    assert (rdir / "MUTATOR_BRIEF_mut-a.md").is_file() and (rdir / "CRITIC_BRIEF.md").is_file()
    assert "FLIP" in (rdir / "MUTATOR_BRIEF_mut-a.md").read_text(encoding="utf-8")
    assert "MERGE" in (rdir / "MUTATOR_BRIEF_mut-b.md").read_text(encoding="utf-8")
    assert rc.load_round(ws, "R001")[1]["status"] == "OPEN"


def test_open_refusals(tmp_path):
    ws = lab(tmp_path)
    base = ["open", "--slug", "s", "--question", "q?"]
    assert run(ws, *base, "--mutators", "a", "--critic", "a")[0] != 0            # critic is a mutator
    assert run(ws, *base, "--mutators", "a", "b", "c", "d", "--critic", "e")[0] != 0  # 4 mutators
    assert run(ws, *base, "--mutators", "a", "--critic", "b")[0] == 0
    code, out = run(ws, "open", "--slug", "t", "--question", "q2?", "--mutators", "c", "--critic", "d")
    assert code != 0 and "R001" in out                                              # one open round at a time


def test_close_abandons_and_frees_workers(tmp_path):
    ws = lab(tmp_path)
    run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")
    assert rc.open_round_workers(ws) == ["a", "b"]
    assert run(ws, "close", "--round", "R001", "--reason", "question was wrong")[0] == 0
    assert rc.open_round_workers(ws) == [] and rc.load_round(ws, "R001")[1]["status"] == "ABANDONED"


def test_open_standalone_without_research(tmp_path):
    ws = tmp_path / "plain"
    ws.mkdir()
    (ws / "README.md").write_text("# Curtain shop\nPattern design.\n", encoding="utf-8")
    assert run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")[0] == 0
    assert sorted(p.name for p in (ws / "research").iterdir()) == ["ideas"]
    assert "Curtain shop" in (ws / "research" / "ideas" / "R001_s" / "CONTEXT.md").read_text(encoding="utf-8")
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ideas.py`. Expected: the 4 new tests fail (script missing).
- [ ] **Step 3: Write the four templates**, then `ra_ideas.py` with `open`, `close`, `show`.
- [ ] **Step 4: Run** `python -m pytest -q tests/test_ideas.py`. Expected: all pass.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 3: `ra_ideas.py register`: parse, validate, record

**Files:**
- Modify: `scripts/ra_ideas.py`
- Test: `tests/test_ideas.py`

**Interfaces:**
- Consumes: Task 1 and 2; `ra_common.answers_section`, `check_answers`, `pending_reviews_detail`, `clear_reviews`, `read_state`.
- Produces:
  - `parse_ideas(text: str) -> Dict[str, Any]` : `{"shelf": [{"name","field","tag","line"}], "obvious": str, "mutants": [{"family","parent": [str],"operator","change","mechanism","predicts","around","line"}], "handover": str}`
  - `parse_critique(text: str) -> Dict[str, Any]` : `{"entries": {family: {"assumes","kills","test","twin","breaks","verdict","killed_by","line"}}, "ranking": [family], "hybrids": [str]}`
  - `ideas_problems(parsed, pass_no: int, dead_names: List[str]) -> List[str]`
  - `critique_problems(parsed, families: List[str], context_text: str) -> List[str]`
  - CLI `ra_ideas.py register --workspace W --round R001`
  - On success: `ROUND.json` gets `status: REGISTERED`, `survivors`, `dead`, `obvious`, `shortfall`; one `ra_gate.py decide`-style entry is appended to `research/DECISIONS.md` through the same function `cmd_decide` uses (find it, import it; do not hand-write the entry); `clear_reviews` runs for the round's workers.

Field keys are matched loosely (Review Focus 1): strip `*`, `-`, spaces; compare upper-case. A shelf line with fewer than three `|` parts is not a shelf entry and is reported.

Worker evidence (spec §11.2): every named worker of the pass being registered must appear in `pending_reviews_detail(workspace)`, or have a returned baton in the context-harness registry. Standalone rounds (no state file) skip this check and print one line saying so.

When pass 1 leaves fewer than 3 survivors, `register` refuses once and prints the exact `open --round R001 --again ...` command. `register --accept-shortfall` registers anyway and records `shortfall`. After pass 2 it registers with whatever survived.

- [ ] **Step 1: Write the failing tests.** Build fixture files with two small helpers in the test module, `ideas_md(worker, shelf, obvious, mutants, handover=True)` and `critique_md(critic, entries, ranking)`, that emit the formats above; a `good_round(ws)` helper opens a round with one mutator and writes a valid pair (12 shelf entries over 3 fields, 6 mutants, operators `FLIP`, `MERGE`, `STEAL`, 4 survivors, 2 dead) and marks both workers finished with `rc.mark_worker_finished`.

```python
def test_register_good_round(tmp_path):
    ws = good_round(tmp_path)
    code, out = run(ws, "register", "--round", "R001")
    assert code == 0, out
    meta = rc.load_round(ws, "R001")[1]
    assert meta["status"] == "REGISTERED" and [s["rank"] for s in meta["survivors"]] == [1, 2, 3, 4]
    assert len(meta["dead"]) == 2 and meta["shortfall"] == 0
    assert rc.review_pending(ws) == []
    assert "R001" in (ws / "research" / "DECISIONS.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("break_it, needle", [
    (lambda f: f.shelf_drop_to(11), "12"),
    (lambda f: f.shelf_single_field(), "3 different fields"),
    (lambda f: f.mutants_drop_to(5), "6 mutants"),
    (lambda f: f.operators_all("FLIP"), "3 different operators"),
    (lambda f: f.parent_of("M1", "Not On The Shelf"), "Not On The Shelf"),
    (lambda f: f.mutant_named_like_obvious(), "OBVIOUS"),
    (lambda f: f.drop_handover(), "Handover answers"),
    (lambda f: f.mutant_name("M2", "bad name!"), "A-Za-z0-9_-"),
    (lambda f: f.critique_drop("M3"), "no critique"),
    (lambda f: f.dead_without_killed_by(), "KILLED BY"),
    (lambda f: f.killed_by("too strange, not standard"), "cite"),
    (lambda f: f.killed_by("DIRECTIVE: U-999"), "U-999"),
    (lambda f: f.survivor_without_test(), "TEST"),
    (lambda f: f.twin_no_difference_but_survives(), "RENAMED"),
    (lambda f: f.critic_is("mut-a"), "critic"),
])
def test_register_refuses(tmp_path, break_it, needle):
    fx = RoundFixture(tmp_path)          # wraps good_round and exposes the mutators above
    break_it(fx)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and needle in out
    assert rc.load_round(fx.ws, "R001")[1]["status"] == "OPEN"


def test_register_loose_keys_bom_crlf(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.rewrite_ideas(lambda t: "﻿" + t.replace("- PARENT:", "**Parent** :").replace("\n", "\r\n"))
    assert run(fx.ws, "register", "--round", "R001")[0] == 0


def test_register_duplicate_family_names_both_files(tmp_path):
    fx = RoundFixture(tmp_path, mutators=("mut-a", "mut-b"))
    fx.same_family_in_both("echo-gate")
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "IDEAS_mut-a.md" in out and "IDEAS_mut-b.md" in out


def test_register_needs_worker_evidence(tmp_path):
    fx = RoundFixture(tmp_path, finished=())
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "mut-a" in out and "crit-a" in out


def test_second_pass(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "--again" in out
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-c", "--critic", "crit-b")[0] == 0
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-d", "--critic", "mut-a")[0] != 0
    fx.write_pass2(mutants=3, survivors=2, around=True)      # parents are dead mutants, each has AROUND
    assert run(fx.ws, "register", "--round", "R001")[0] == 0
    meta = rc.load_round(fx.ws, "R001")[1]
    assert len(meta["survivors"]) == 4 and {s["pass"] for s in meta["survivors"]} == {1, 2}


def test_all_dead_round_registers_with_shortfall(tmp_path):
    fx = RoundFixture(tmp_path, survivors=0)
    assert run(fx.ws, "register", "--round", "R001", "--accept-shortfall")[0] == 0
    meta = rc.load_round(fx.ws, "R001")[1]
    assert meta["survivors"] == [] and meta["shortfall"] == 3
```

- [ ] **Step 2: Run** the file. Expected: the new tests fail (`register` missing).
- [ ] **Step 3: Implement** the two parsers, the two validators and `cmd_register`. Each problem string starts with the file name and line number.
- [ ] **Step 4: Run** `python -m pytest -q tests/test_ideas.py`. Expected: all pass.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 4: The gate: a hypothesis starts from a survivor or from the user's words

**Files:**
- Modify: `scripts/ra_gate.py` (`ensure_initialized` ~330, `cmd_init` ~688, `cmd_new_hypothesis` ~1097, `cmd_advance` ~1330, `cmd_cold_review` ~2194, `cmd_resume` ~2858, parser ~2960)
- Modify: `scripts/ra_common.py` (`_board_full` ~1569, `_board_summary` ~1624, protected paths near `protected_list` ~2351)
- Test: `tests/test_ideas.py`

**Interfaces:**
- Consumes: `list_rounds`, `load_round`, `unused_survivors` (Task 1); `reason_problem`, `family_in_report`, `is_inventory_populated`, `FAMILY_RE` (existing).
- Produces:
  - `workspace_kind(workspace: Path, state: Dict[str, Any]) -> str` in `ra_gate.py`: `state["workspace_kind"]` when set, else `"lab"` when `is_inventory_populated`, else `"fix"`.
  - `cmd_init` sets `state["workspace_kind"] = "lab"` always. The auto-init path (`ensure_initialized` called from the state loader, line ~392) sets `"fix"` only when the key is absent.
  - `new-hypothesis --ideas R00n` and `--user-idea "<words>"` (mutually exclusive). Stored as `state["idea_source"][full_id] = {"round": "R001"}` or `{"user_idea": "<words>", "at": ts}`.
  - `cold-review ... VERDICT: SWITCH` with no `--next-approach` on a round-backed hypothesis uses the first unused survivor.

Rules for `new-hypothesis` on a `lab` workspace (a `fix` workspace is untouched; so is a rerun of the open hypothesis):
- neither flag: refuse, and print both forms plus `ra_ideas.py open ...`;
- `--user-idea`: `reason_problem(text, "--user-idea", min_len=10)` must pass; a LAB_LOG row records the words;
- `--ideas`: the round must be `REGISTERED` and have at least one unused survivor; otherwise refuse and say to open a new round seeded with the kill reasons.

Sweep pre-fill, when `--ideas` creates a new `REPORT.md`: replace the three template rows (`| A | <approach family A> ...` through `| C | ...`) with one row per unused survivor, lettered from `A`, columns: family name, `predicts` clipped to 140, `-`, `-`, `YES` for the first three and `LATER` after; then a row `| base | OBVIOUS: <text clipped to 100> | - | - | - | baseline |`. Add the line `- **Idea round**: R001` under the table.

`advance` out of Stage 2, round-backed hypothesis: every unused survivor's family must still be in Section 3 (`family_in_report`); refuse naming the missing one.

Board (`_board_full`): one line per round that is `OPEN` or has unused survivors: `IDEAS R001 : "<question clipped 60>" | <used> used, <left> left` plus ` | SHORT by <n>` and ` | OPEN since <date>`. `_board_summary`: one line only when a round is `OPEN` or the open hypothesis on a lab has no `idea_source`.

`stop-rule` on a round-backed hypothesis: when `--if-never-works` is not given, it defaults to `next survivor: <family>` (the first unused survivor that is not the one being built); add `test_stop_rule_defaults_if_never_works_to_next_survivor`.

`resume`: in the gaps list for the open hypothesis on a lab, add `no idea round (ra_ideas.py open ...)` when `idea_source` has no entry for it. No block.

Protected records: add `research/ideas/` to the protected folders the delete door refuses (same list as `research/reviews/`).

- [ ] **Step 1: Write the failing tests** (gate driven through `run(GATE, [...], env, tmp_path)` from `tests/test_permissions.py`; `registered_round(ws)` = `good_round` + `register`; the lab fixture must have a populated INVENTORY with the brick BUILT so the brick rule stays out of the way; look at `tests/test_lock_holes.py` for how it fills INVENTORY):

```python
def test_new_hypothesis_needs_a_source_on_a_lab(tmp_path):
    ws = lab_brick_built(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x")
    assert code != 0 and "--ideas" in err and "--user-idea" in err


def test_user_idea_is_a_door(tmp_path):
    ws = lab_brick_built(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x",
                          "--user-idea", "things first with words; keep, split, merge")
    assert code == 0, err
    assert gate(ws, "new-hypothesis", "--id", "H002", "--slug", "y", "--user-idea", "ok")[0] != 0  # too short


def test_ideas_prefills_the_sweep(tmp_path):
    ws = registered_round(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code == 0, err
    rep = (ws / "research" / "hypotheses" / "H001_x" / "REPORT.md").read_text(encoding="utf-8")
    assert "<approach family A>" not in rep and "**Idea round**: R001" in rep
    for fam in ("echo-gate", "far-steal", "no-clock", "one-cell"):
        assert fam in rep
    assert "OBVIOUS:" in rep


def test_ideas_refused_when_open_or_used_up(tmp_path):
    ws = lab_brick_built(tmp_path)
    open_round_only(ws)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] != 0
    ws2 = registered_round(tmp_path / "b")
    mark_all_survivors_raced(ws2)
    code, out, err = gate(ws2, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code != 0 and "new round" in err


def test_fix_workspace_is_exempt(tmp_path):
    ws = tmp_path / "fixws"
    ws.mkdir()
    env = env_for(tmp_path)
    assert run(GATE, ["map-context", "--workspace", str(ws), "--agent", "t", "--files"], env, tmp_path)[0] in (0, 1)
    state = rc.read_state(ws)
    assert state and state.get("workspace_kind") == "fix"
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "bug")
    assert "--user-idea" not in err


def test_init_turns_a_fix_workspace_into_a_lab(tmp_path): ...   # init after auto-init -> "lab"
def test_unmarked_workspace_with_filled_inventory_is_a_lab(tmp_path): ...   # delete the key, fill INVENTORY
def test_advance_refuses_when_a_survivor_row_was_deleted(tmp_path): ...     # needle: the family name
def test_cold_review_switch_defaults_to_next_survivor(tmp_path): ...
def test_board_and_resume_show_rounds(tmp_path): ...            # "IDEAS R001", "no idea round"
def test_delete_door_refuses_ideas_folder(tmp_path): ...        # ra_gate.py remove --path research/ideas/R001_x
def test_koia_shape_blank_sweep_cannot_be_opened(tmp_path): ...
```

Write each stubbed test in full, in the style of the ones above. The last one is the real case this work exists for: on a lab, `new-hypothesis` with no source is refused, so a report with the blank row `<approach family A>` can no longer come into being; assert no `H001_*` folder exists after the refusal. In the fix-workspace test, check how `map-context` is really invoked in `tests/` and use that form.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ideas.py`. Expected: the new tests fail.
- [ ] **Step 3: Implement** in `ra_gate.py` and `ra_common.py` as specified above.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass. Existing tests that call `new-hypothesis` on an `init` workspace now need a source: give those calls `--user-idea "<a real sentence>"` in the shared helper they use, not one by one. Report the count of tests touched.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 5: Round workers pass the review-pending block

**Files:**
- Modify: `scripts/ra_hooks.py` (`on_pre_tool`, the `Agent`/`Task` branch ~1072; `pending_line` ~822)
- Modify: `scripts/ra_context_harness.py` (`cmd_fork` ~555 and its parser ~1074)
- Test: `tests/test_ideas.py`

**Interfaces:**
- Consumes: `open_round_workers` (Task 1).
- Produces: `ra_context_harness.py fork --ideas R001 --subagent <worker>`: no `--snapshots` needed; the fork packet is the worker's brief file plus `CONTEXT.md`, by path; the worker must be one of the round's named workers; `return-baton` for such a worker checks `## Handover answers` in `IDEAS_<worker>.md` against `idea-handover` for mutators and checks nothing extra for the critic.

Rule in both places: `pending = [w for w in review_pending(ws) if w not in open_round_workers(ws)]`. A pending worker outside the round still blocks. After `close` or `register` the exemption is gone because the round is no longer `OPEN`.

- [ ] **Step 1: Write the failing tests.** For the hook, copy how `tests/test_fix_wave2.py` or `tests/test_moments.py` feeds a PreToolUse payload to `ra_hooks.py pre-tool` (find the helper; reuse it).

```python
def test_hook_lets_round_workers_through(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a", "mut-b"), critic="crit-a")
    rc.mark_worker_finished(ws, "mut-a", "test")
    assert pre_tool_agent(ws, description="mut-b") == 0          # second mutator may go
    rc.mark_worker_finished(ws, "someone-else", "test")
    assert pre_tool_agent(ws, description="crit-a") == 2          # an outside worker still blocks


def test_hook_blocks_again_after_close(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a",), critic="crit-a")
    rc.mark_worker_finished(ws, "mut-a", "test")
    run(ws, "close", "--round", "R001", "--reason", "wrong question")
    assert pre_tool_agent(ws, description="anything") == 2


def test_fork_ideas_needs_no_snapshot_and_checks_the_name(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a",), critic="crit-a")
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "mut-a", "--task", "mutate")
    assert code == 0, err
    assert "MUTATOR_BRIEF_mut-a.md" in out and "CONTEXT.md" in out
    assert harness(ws, "fork", "--ideas", "R001", "--subagent", "stranger", "--task", "x")[0] != 0


def test_return_baton_checks_idea_handover(tmp_path): ...   # mutator file without answers -> refused
```

- [ ] **Step 2: Run** the file. Expected: the new tests fail.
- [ ] **Step 3: Implement.** Keep every other check in `cmd_fork` (identity, grants, baton) as it is.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 6: `attack`, the two skills, the docs, the install

**Files:**
- Modify: `scripts/ra_ideas.py` (`attack`)
- Create: `skills/ra-brainstorm/SKILL.md`, `skills/ra-brainstorm/agents/openai.yaml`
- Create: `skills/ra-critical-thinking/SKILL.md`, `skills/ra-critical-thinking/agents/openai.yaml`
- Modify: `install.py` (`ALL_SKILLS`), `SKILL.md` (root), `skills/ra-ask/SKILL.md`, `README.md`
- Test: `tests/test_ideas.py`

**Interfaces:**
- Produces: CLI `ra_ideas.py attack --workspace W --target <file> --slug S --critic NAME`: writes `research/ideas/CRITIC_BRIEF_<slug>.md` (the critic rules, the target's path, `CONTEXT` built as in Task 2) and names the output file `research/ideas/CRITIQUE_<slug>.md`. No round, no gate, no state change.

Frontmatter, exact:

```yaml
name: ra-brainstorm
description: Make new ideas without the user. Loads the project's records, lists everything that already exists by name, then mutates it (flip, merge, remove, steal, extreme) in fresh sub-agents, and a separate critic attacks the result. Use when RA needs approaches for a hypothesis, when the Option Sweep is empty or textbook, when the lab keeps working one way, or when asked to brainstorm alone or come up with something new.
```

```yaml
name: ra-critical-thinking
description: Attack an idea, plan, result or design without the user. For each claim: what it assumes, what would kill it, the cheapest test, and its nearest existing twin. Use inside an idea round, before building on a plan, or when a result looks too good. Not a review meeting, and it never asks the user.
```

`ra-brainstorm/SKILL.md` must contain: the two contexts and why both come first; the round in order with each command (`"${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_ideas.py"`, the path form the other sub-skills use; check one and copy it); the operator table with **one worked example per operator**, each written as parent, change, result, on a different subject (one algorithm, one design or craft example such as curtains, one software framework, one game mechanic, one hardware or physical example) so it reads as RA-wide, not code-only; `OBVIOUS` first, then banned; "strange is allowed, judging is the critic's job"; the second pass; standalone use; and a short "what this is not" (not `ra-grilling`, not `ra-evolve`, not a review). Under 700 words.

`ra-critical-thinking/SKILL.md` must contain: the five lines per claim; what counts as a kill and what does not, with one worked wrong and right example (`KILLED BY: too unusual` wrong; `KILLED BY: DIRECTIVE: U-183` right); a survivor still carries its test; `attack` for one target; the manager answers each point in writing, accepted or rejected with a reason; never asks the user. Under 500 words.

Docs:
- `install.py`: add both names to `ALL_SKILLS` after `ra-evolve`.
- Root `SKILL.md`: two rows in the skills table; Product Loop step 5 says the sweep rows come from an idea round; Stage 2 shows `new-hypothesis ... --ideas R001` and `--user-idea`; one red flag: "an Option Sweep the manager wrote alone".
- `skills/ra-ask/SKILL.md`: route "need ideas / stuck on one way" to `ra-brainstorm`, "is this plan or result sound" to `ra-critical-thinking`.
- `README.md`: suite table rows, the skill count wherever it is stated, a CLI reference block `### 7. ra_ideas.py`, a changelog line under the unreleased entry, and one line in the limits section: the round checks worker names and records, not authorship.

- [ ] **Step 1: Write the failing tests:**

```python
def test_attack_writes_a_brief_and_changes_nothing(tmp_path):
    ws = lab(tmp_path)
    plan = ws / "PLAN.md"
    plan.write_text("We will cache everything forever.\n", encoding="utf-8")
    before = rc.read_state(ws)
    code, out = run(ws, "attack", "--target", "PLAN.md", "--slug", "cache-plan", "--critic", "crit-x")
    assert code == 0, out
    brief = (ws / "research" / "ideas" / "CRITIC_BRIEF_cache-plan.md").read_text(encoding="utf-8")
    assert "PLAN.md" in brief and "KILLED BY" in brief and "CRITIQUE_cache-plan.md" in brief
    assert rc.read_state(ws) == before and rc.list_rounds(ws) == []


def test_new_skills_are_installed_and_documented():
    import install
    assert "ra-brainstorm" in install.ALL_SKILLS and "ra-critical-thinking" in install.ALL_SKILLS
    for name in ("ra-brainstorm", "ra-critical-thinking"):
        text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\nname: " + name + "\n") and b"\r\n" not in text.encode()
        assert (ROOT / "skills" / name / "agents" / "openai.yaml").is_file()
        for doc in ("SKILL.md", "README.md", "skills/ra-ask/SKILL.md"):
            assert name in (ROOT / doc).read_text(encoding="utf-8")
    brain = (ROOT / "skills" / "ra-brainstorm" / "SKILL.md").read_text(encoding="utf-8")
    for op in ("FLIP", "MERGE", "REMOVE", "STEAL", "EXTREME"):
        assert op in brain
```

- [ ] **Step 2: Run** the file. Expected: both fail.
- [ ] **Step 3: Implement** `attack`, write both skills and their `openai.yaml` (copy the shape of `skills/ra-evolve/agents/openai.yaml`), update the four docs.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass; report the totals (before this work: 555 pass / 2 skip).
- [ ] **Step 5: Install** `python -I install.py --target all`. Expected: the "Synchronized 14 skills" line, and both folders present under `~/.claude/skills/`.
- [ ] **Step 6: Checkpoint.** No commit.

---

### Task 7: One live round

Not code. Run by the session's manager, not a worker, after Task 6.

- [ ] **Step 1:** In a scratch copy of a real lab workspace (never the original), run `ra_ideas.py open` on a real open question from that lab, with 2 mutators and 1 critic.
- [ ] **Step 2:** Dispatch the three workers with the harness's native sub-agent tool on its own model, each given only its brief path.
- [ ] **Step 3:** `ra_ideas.py register`. Fix whatever it refuses by sending the worker back, not by editing its file.
- [ ] **Step 4:** `ra_gate.py new-hypothesis --ideas R001` and read the pre-filled sweep.
- [ ] **Step 5:** Report to Kano: the question, the `OBVIOUS` answers, the survivors with parents and operators, what the critic killed and why, and every place a worker's real output did not fit the format. Format misfits found here go back into the parser or the brief, with a test.

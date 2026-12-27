# RA Map, Compass and Presentation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make RA state what the user's idea needs, keep its work on the core of that idea, open an idea round when the core hits a wall, and report to the user in plain words.

**Architecture:** A need map becomes section 0 of `INVENTORY.md`, parsed by `ra_common.py`. `ra_gate.py new-hypothesis` records which needs a hypothesis serves and refuses a third off-core hypothesis in a row; the board shows the core needs under the aim. `ra_ideas.py open` gains `--need` and `--wall`. `ra_gate.py tell` prints a plain-language status assembled from the need map and a `Plain summary` line in each hypothesis report.

**Tech Stack:** Python 3.8+ stdlib only. pytest (`python -m pytest -q tests`, never `-I`).

**Spec:** `docs/design/2026-12-11-map-compass-presentation-design.md`. Read it whole before any task.

**Builds on:** `docs/plans/2026-12-10-idea-rounds.md`, Tasks 1 to 6, already in this working tree (`scripts/ra_ideas.py`, `workspace_kind`, `new-hypothesis --ideas / --user-idea`, `tests/test_ideas.py`). Tasks here are numbered 8 to 11 to follow it.

## Global Constraints

- Read the repo `CLAUDE.md` read-list first.
- Stdlib only. LF line endings in every file written.
- Search `scripts/` before writing any function. Import from `ra_common.py`; never copy a helper.
- Never edit `skills/research-anything/` (a mirror).
- **No commits.** "Checkpoint" = run the tests named and stop. No version bumps.
- Need ids: `N-<digits>`. Kinds, exactly: `PART`, `FUNCTION`, `DATA`, `METHOD`. States, exactly: `HAVE`, `PARTLY`, `MISSING`. Core column, exactly: `CORE`, `for N-<digits>`, or `-`.
- The off-core limit is **2**: the third off-core hypothesis in a row is refused.
- `--because` needs at least **20** characters. `tell` shows the last **3** concluded hypotheses.
- Everything here applies to `lab` workspaces only (`workspace_kind` from the idea-rounds work). `fix` workspaces are untouched.
- Gate refusals keep the `[RA GATE] ...` style of `ra_gate.py`; `ra_ideas.py` keeps `[RA IDEAS] REFUSED: ...`.
- Table cells are read loosely: surrounding spaces, backticks and `**` are stripped; kind, state and `CORE` are compared upper-case.

## Review Focus

1. A need map whose `CORE` row cites a `U-` id that does not exist, or quotes a phrase not in the vision. Expected: refused, naming the row.
2. An existing lab (koia-lab shape) with a hand-made checkbox section 0 and no table. Expected: the next `new-hypothesis` is refused with a message that says to turn the existing section into the table; the open hypothesis keeps working.
3. A table cell that contains a pipe inside backticks or an escaped `\|`. Expected: the row still parses to 7 cells, or is refused naming the row; never a silent wrong column.
4. `tell` on a console that cannot print a character in the need text (cp932). Expected: prints, never `UnicodeEncodeError`.
5. `tell` with nothing concluded and no open hypothesis. Expected: the sections that have content print; empty ones say so in one plain line; no traceback.

---

### Task 8: The need map

**Files:**
- Modify: `resources/templates/INVENTORY.md` (new section 0 above section 1; the `Runs through the core` line in section 3)
- Modify: `scripts/ra_common.py` (need-map block next to `brick_status`)
- Modify: `scripts/ra_gate.py` (`is_inventory_populated`, and the message where Stage 1 to 2 is blocked on the inventory)
- Test: `tests/test_needs.py` (new)

**Interfaces:**
- Produces, in `ra_common.py`:
  - `read_need_map(workspace: Path) -> List[Dict[str, Any]]` : rows of section 0 as `{"id","need","kind","core","core_for","state","where","source","line"}`; `core` is a bool; `core_for` is the `N-` id of a `for N-xx` row or `""`; `[]` when there is no section 0 table; template placeholder rows (cells starting `<`) are skipped
  - `need_map_problems(workspace: Path) -> List[str]` : `[]` when valid; each problem names the row id or line
  - `core_needs(workspace: Path) -> List[Dict[str, Any]]`
  - `brick_through_core(workspace: Path) -> str` : `"YES"`, `"NO"`, or `""` when the line is missing or a placeholder
- Consumes: `_read_text`, `_rdir`, `read_directives`, `_PLACEHOLDER_RE` (existing).

The template text for section 0 is the block in spec §4, verbatim. Problems `need_map_problems` reports: no table; no rows; duplicate id; bad id; kind not one of the four; state not one of the three; core cell not one of the three forms; `for N-xx` pointing at a row that is not `CORE`; no `CORE` row; a `CORE` row whose `From` has neither an existing `U-` id nor a quoted phrase (text inside `"..."`, at least 8 characters) found in `VISION_AND_MISSION.md` after whitespace is collapsed; an empty `Where` cell.

`is_inventory_populated(rdir)` keeps its current checks; on a lab it additionally requires `need_map_problems == []`. Find how it learns the workspace kind; if it only has `rdir`, derive the workspace from it.

- [ ] **Step 1: Write the failing tests** in `tests/test_needs.py` (header as `tests/test_ideas.py`; a `lab(tmp_path)` fixture = `make_ws` + three directives `U-001..U-003` + a one-line vision "A reasoner that learns from single examples."; a helper `write_map(ws, rows)` that writes section 0 into `research/INVENTORY.md` above the existing sections):

```python
GOOD = [
    ("N-01", "she tells a new cup is a cup", "FUNCTION", "CORE", "MISSING", "no generalising step exists", "U-002"),
    ("N-02", "cells that hold one seen thing", "PART", "for N-01", "HAVE", "`sandbox/H015/her/`", "U-001"),
    ("N-03", "a set of cups that differ", "DATA", "-", "PARTLY", "3 of 10 drawn", '"learns from single examples"'),
]

def test_read_need_map(tmp_path):
    ws = lab(tmp_path); write_map(ws, GOOD)
    rows = rc.read_need_map(ws)
    assert [r["id"] for r in rows] == ["N-01", "N-02", "N-03"]
    assert rows[0]["core"] and not rows[1]["core"] and rows[1]["core_for"] == "N-01"
    assert rows[1]["where"] == "sandbox/H015/her/" and rows[2]["state"] == "PARTLY"
    assert rc.need_map_problems(ws) == [] and [r["id"] for r in rc.core_needs(ws)] == ["N-01"]

def test_untouched_template_has_no_map(tmp_path):
    ws = lab(tmp_path)
    assert rc.read_need_map(ws) == [] and rc.need_map_problems(ws)

@pytest.mark.parametrize("row, needle", [
    (("N-01", "x", "FUNCTION", "CORE", "MISSING", "gap", "U-999"), "U-999"),
    (("N-01", "x", "FUNCTION", "CORE", "MISSING", "gap", '"a phrase the vision never says"'), "vision"),
    (("N-01", "x", "FUNCTION", "CORE", "MISSING", "gap", "because I think so"), "N-01"),
    (("N-01", "x", "WIDGET", "CORE", "MISSING", "gap", "U-001"), "WIDGET"),
    (("N-01", "x", "PART", "CORE", "SOON", "gap", "U-001"), "SOON"),
    (("N-01", "x", "PART", "CORE", "HAVE", "", "U-001"), "Where"),
    (("N-01", "x", "PART", "-", "HAVE", "here", "U-001"), "CORE"),          # no core row at all
])
def test_need_map_refusals(tmp_path, row, needle):
    ws = lab(tmp_path); write_map(ws, [row])
    assert any(needle in p for p in rc.need_map_problems(ws))

def test_support_row_must_point_at_a_core_row(tmp_path): ...     # "for N-03" where N-03 is "-"
def test_duplicate_ids(tmp_path): ...
def test_cells_with_backticks_bold_and_escaped_pipe(tmp_path): ...  # `a \| b` stays one cell
def test_brick_through_core(tmp_path): ...                           # YES: N-01 / NO: why / placeholder -> ""
def test_inventory_not_populated_without_a_map_on_a_lab(tmp_path): ...  # gate advance message names section 0
def test_fix_workspace_needs_no_map(tmp_path): ...
```

Write every stubbed test in full, in the style of the first three.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_needs.py`. Expected: failures (`AttributeError`).
- [ ] **Step 3: Implement** the template change, the four helpers, and the `is_inventory_populated` extension.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass. Existing tests that rely on a populated inventory on a lab now need a valid section 0: add it in the shared fixture they already use, once.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 9: The compass and the wall

**Files:**
- Modify: `scripts/ra_gate.py` (`cmd_new_hypothesis`, `cmd_conclude`, `cmd_graduate`, `cmd_resume`, the parser)
- Modify: `scripts/ra_common.py` (`_board_full`, `_board_summary`)
- Modify: `scripts/ra_ideas.py` (`open`: `--need`, `--wall`, `--tried`; `build_context`)
- Test: `tests/test_needs.py`

**Interfaces:**
- Consumes: Task 8 helpers; `load_round`, `workspace_kind`, `reason_problem`.
- Produces:
  - `new-hypothesis --serves N-01[,N-04] [--because "<text>"]`. State: `state["serves"][full_id] = {"needs": [...], "on_core": bool, "because": str}` and `state["off_core_streak"]: int`.
  - `ra_ideas.py open ... --need N-01 [--wall --tried "<text>"]`; `ROUND.json` gains `"need": "N-01"`, `"wall": bool`, `"tried": str`.
  - `ra_common.core_status(workspace: Path, state: Dict[str, Any]) -> List[Dict[str, Any]]` : per core need `{"id","need","state","last_hyp","ago"}` where `ago` counts hypotheses opened since the last one serving it, and `last_hyp` is `""` when never worked.

Rules for `new-hypothesis` on a lab (after the idea-rounds source check, before anything is written):
1. `need_map_problems` non-empty: refuse; print the problems and, when `INVENTORY.md` has a section headed `## 0.` that is not the table, the sentence "Turn the existing section 0 into the table; keep its content." `--user-approved` does not waive this.
2. Needs: from `--serves`; else from the `--ideas` round's `need`; else refuse and list the map's ids with their needs. Unknown id: refuse.
3. On core = any served need is `CORE`.
4. Off core: `--because` required, at least 20 characters.
5. Off core and `off_core_streak >= 2`: refuse unless `--user-approved` passes its existing check. The message lists each core need with its state and prints both ways forward, the second being the exact command `ra_ideas.py open --need <first core id> --wall --tried "<what you tried and where it stopped>" --slug ... --mutators ... --critic ...`.
6. On success: on core sets `off_core_streak = 0`; off core adds 1. A rerun of the open hypothesis changes nothing.

`ra_ideas.py open`: `--need` must be on the map (lab only; standalone rounds refuse `--need`). With `--need` and no `--question`, the question is `how do we make "<need text>" work`. `--wall` requires `--need` and `--tried` (at least 20 characters). `CONTEXT.md` gains `## THE WALL` right after `## QUESTION`: the `--tried` text, then one line per concluded hypothesis that served that need (from `state["serves"]` and the same facts `graveyard_facts` gives).

Board, directly under the `AIM` line in `_board_full`, one line per core need:
`CORE N-01    : <need clipped 70> | MISSING | last worked: never` or `| last worked: H015_x, 6 hypotheses ago`.
Then, when they apply: `OFF CORE x<n>  : the last <n> hypotheses did not serve the core`; `MAP MISMATCH  : N-03 is MISSING but H015_x, which served it, is PROVEN`; `BRICK         : does not run through the core yet`. `_board_summary` carries the `CORE` lines and `OFF CORE` only.

`conclude` and `graduate`: after their normal output, print `Update the need map (research/INVENTORY.md section 0): <ids and needs this hypothesis served>`. `conclude --verdict FALSIFIED` on an on-core hypothesis also prints the wall-round command from rule 5.

`resume`: add to the gaps list `no need map (INVENTORY.md section 0)` when `need_map_problems` is non-empty, and `open hypothesis serves no recorded need` when `state["serves"]` lacks it.

- [ ] **Step 1: Write the failing tests** (fixture `mapped_lab(tmp_path)` = lab + `GOOD` map + brick BUILT; `hyp(ws, id, slug, *flags)` wraps `new-hypothesis` with `--user-idea "a real sentence from the user"`; `finish(ws)` concludes or parks the open one in whatever way the existing lock-hole tests do):

```python
def test_serves_is_required_and_checked(tmp_path):
    ws = mapped_lab(tmp_path)
    code, out, err = hyp(ws, "H001", "a")
    assert code != 0 and "N-01" in err and "--serves" in err
    assert hyp(ws, "H001", "a", "--serves", "N-99")[0] != 0
    assert hyp(ws, "H001", "a", "--serves", "N-01")[0] == 0
    assert rc.read_state(ws)["serves"]["H001_a"]["on_core"] is True

def test_off_core_needs_because(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "bench", "--serves", "N-03")[0] != 0
    assert hyp(ws, "H001", "bench", "--serves", "N-03", "--because", "too short")[0] != 0
    assert hyp(ws, "H001", "bench", "--serves", "N-03",
               "--because", "the core test cannot run until ten distinct cups exist")[0] == 0

def test_third_off_core_in_a_row_is_refused(tmp_path):          # the koia shape: bench, bench, bench
    ws = mapped_lab(tmp_path)
    why = ("--because", "the core test cannot run until this exists")
    for n, slug in ((1, "bench-v1"), (2, "bench-v2")):
        assert hyp(ws, f"H00{n}", slug, "--serves", "N-03", *why)[0] == 0
        finish(ws)
    code, out, err = hyp(ws, "H003", "bench-v3", "--serves", "N-03", *why)
    assert code != 0 and "N-01" in err and "--wall" in err and "ra_ideas.py open" in err
    assert not (ws / "research" / "hypotheses" / "H003_bench-v3").exists()
    assert hyp(ws, "H003", "the-core", "--serves", "N-01")[0] == 0
    assert rc.read_state(ws)["off_core_streak"] == 0

def test_support_row_is_still_off_core(tmp_path): ...             # N-02 ("for N-01") counts toward the streak
def test_no_map_refuses_even_with_user_approved(tmp_path): ...
def test_koia_shape_checkbox_section0_message(tmp_path): ...       # "## 0. spec, marked" + checkboxes -> "Turn the existing section 0 into the table"
def test_round_need_is_inherited_by_ideas(tmp_path): ...           # open --need N-01, register, new-hypothesis --ideas R001 -> serves N-01
def test_open_need_forms_the_question(tmp_path): ...               # 'how do we make "she tells a new cup is a cup" work'
def test_wall_round_context(tmp_path): ...                         # ## THE WALL has --tried and the concluded H001 line; --wall without --tried refused
def test_board_shows_core_lines(tmp_path): ...                     # "CORE N-01", "last worked: never", then "OFF CORE x1"
def test_board_map_mismatch_and_brick_line(tmp_path): ...
def test_conclude_prints_map_update_and_wall_command(tmp_path): ...
def test_resume_gaps(tmp_path): ...
def test_fix_workspace_untouched(tmp_path): ...
```

Write every stubbed test in full.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_needs.py`. Expected: the new tests fail.
- [ ] **Step 3: Implement** as specified.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass. Existing lab tests that open hypotheses get `--serves` through their shared helper, once.
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 10: Presentation

**Files:**
- Modify: `resources/templates/HYPOTHESIS_REPORT.md` (the `Plain summary` line, first item under the title block)
- Create: `resources/injections/user-update.md`
- Modify: `scripts/ra_gate.py` (`cmd_tell` + parser; `cmd_advance` Stage 2 check; `cmd_conclude`; `cmd_graduate`; the places that tell the manager to ask the user)
- Modify: `scripts/ra_common.py` (`plain_summary`)
- Test: `tests/test_tell.py` (new)

**Interfaces:**
- Produces:
  - `ra_common.plain_summary(workspace: Path, hyp: str) -> str` : the text of `- **Plain summary**: ...` in that hypothesis's `REPORT.md` (graveyard copy included); `""` when missing or still the placeholder
  - CLI `ra_gate.py tell --workspace W [--technical]`
- Consumes: `board_aim`, `read_need_map`, `core_needs`, `next_decision`, `render_injection`, `state["serves"]`.

Template line, exact: `- **Plain summary**: <One or two sentences a person outside the project can follow: what this tries, and once concluded, what happened>`.

`advance` out of Stage 2 and `conclude` refuse while the open hypothesis's summary is the placeholder or under 20 characters. Reports created before this change have no such line: `conclude` asks for it to be added to the open report; older reports are never checked.

`tell` output: plain text, wrapped at 88 columns, these headings in this order, each followed by short lines:

```
THE IDEA
THE CORE
WHAT WORKS NOW
WHAT IS STILL MISSING
WHAT JUST HAPPENED
WHAT IS NEXT
WHAT I NEED FROM YOU
```

- `THE IDEA`: the aim.
- `THE CORE`: each core need's text, then `: not there yet` / `: partly there` / `: working`.
- `WHAT WORKS NOW`: needs with state `HAVE`.
- `WHAT IS STILL MISSING`: `PARTLY` then `MISSING`, core needs first.
- `WHAT JUST HAPPENED`: the plain summaries of the last 3 concluded hypotheses, newest first, each followed by `It worked.` / `It did not work.` from the verdict.
- `WHAT IS NEXT`: the open hypothesis's plain summary, else `next_decision` text.
- `WHAT I NEED FROM YOU`: printed only when a graduation sign-off is pending or the state records a pending question for the user; otherwise the heading is left out.
- A section with nothing to show prints one line: `Nothing yet.`
- Without `--technical` the output contains no `N-` ids, no `H<digits>` ids, no `STAGE_`, no `RA_SCORE`, no file paths. With it, each line ends with its ids, state, score or path in square brackets.
- Console safety as in `ra_evolve.py` (`_utf8_console` or its equivalent in `ra_gate.py`).

`user-update.md` (level `reminder`, no placeholders), exact body:

```markdown
# Before you tell the user
1. Start with what changed for their idea. Plain words first; the real term once, in brackets.
2. A number always comes with what it means. Bad news is said as plainly as good news.
3. No stage numbers, hypothesis ids or scores unless they ask. `ra_gate.py tell` prints the plain status; `tell --technical` adds the detail.
```

Shown (through the existing `_inject` helper) by `conclude`, by `graduate`, and wherever `ra_gate.py` prints an instruction to ask or consult the user (grep for those messages; the five-falsifications checkpoint and the graduation wait are two of them).

- [ ] **Step 1: Write the failing tests** in `tests/test_tell.py` (fixture: `mapped_lab` from `tests/test_needs.py`; two concluded hypotheses with plain summaries, one PROVEN serving N-02, one FALSIFIED serving N-01; one open):

```python
def test_tell_is_plain(tmp_path):
    ws = told_lab(tmp_path)
    code, out, err = gate(ws, "tell")
    assert code == 0, err
    for head in ("THE IDEA", "THE CORE", "WHAT WORKS NOW", "WHAT IS STILL MISSING", "WHAT JUST HAPPENED", "WHAT IS NEXT"):
        assert head in out
    assert "WHAT I NEED FROM YOU" not in out
    assert "she tells a new cup is a cup: not there yet" in out
    assert "It did not work." in out and "It worked." in out
    assert not re.search(r"\bN-\d+|\bH\d{3}|STAGE_|RA_SCORE|research/|\.md\b", out)
    assert max(len(l) for l in out.splitlines()) <= 88

def test_tell_technical_adds_ids(tmp_path):
    out = gate(told_lab(tmp_path), "tell", "--technical")[1]
    assert "[N-01" in out and "H001" in out

def test_tell_on_an_empty_lab(tmp_path): ...                 # no map, nothing concluded: headings + "Nothing yet.", exit 0
def test_tell_cp932_console(tmp_path): ...                   # PYTHONIOENCODING=cp932, need text with a non-cp932 char: exit 0
def test_tell_asks_for_sign_off_when_graduation_waits(tmp_path): ...
def test_plain_summary_is_required_at_conclude(tmp_path): ...  # placeholder -> refused, needle "Plain summary"
def test_old_report_without_the_line(tmp_path): ...           # tell skips it; conclude of the open one asks to add it
def test_user_update_is_shown(tmp_path): ...                  # conclude output contains "Before you tell the user"
```

Write every stubbed test in full.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_tell.py`. Expected: failures.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass (existing tests that conclude a hypothesis get a plain summary through their shared helper).
- [ ] **Step 5: Checkpoint.** No commit.

---

### Task 11: The skill text and the docs

**Files:**
- Modify: root `SKILL.md`, `README.md`, `skills/ra-brainstorm/SKILL.md`, `skills/ra-ask/SKILL.md`, `references/intake-and-library.md`
- Test: `tests/test_needs.py`

Root `SKILL.md`:
- Product Loop step 1 becomes "Map what the idea needs" (section 0, built from what the user already said, the core marked with their words), with "take stock" as its second half. Step 4 becomes "The core first": work the core need; support work only when the core cannot move without it now; the weakest-link rule applies inside the need being worked.
- Red flags gain: "two hypotheses in a row that did not serve the core"; "a ruler rebuilt while the thing it measures does not exist"; "a brick that does not run through the core".
- Autonomy Contract, "Ask the user only when" item (b): a wall round first (`ra_ideas.py open --need ... --wall`); the user is asked only when a wall round also ends with nothing surviving, and the build targets come with the question.
- A new short section after the Autonomy Contract, `## Talking to the User`, with the rules of spec §6 and the `tell` command. Under 120 words.
- Stage 0 "Take Stock" bullet names section 0; Stage 2 shows `new-hypothesis ... --serves N-01`.

`README.md`: the Product Loop section, the `ra_gate.py` CLI block (`--serves`, `--because`, `tell`), the `ra_ideas.py` block (`--need`, `--wall`, `--tried`), one changelog line under the unreleased entry.

`skills/ra-brainstorm/SKILL.md`: a "At the wall" part: when RA is about to park a core need, do a side job, or ask the user what to do, it opens a wall round; the command; under 80 words.

`skills/ra-ask/SKILL.md`: "where does my idea stand" routes to `ra_gate.py tell`.

`references/intake-and-library.md`: the INVENTORY part describes section 0 and where the core comes from.

- [ ] **Step 1: Write the failing test:**

```python
def test_docs_carry_the_map_compass_and_tell():
    root = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for needle in ("need map", "--serves", "## Talking to the User", "ra_gate.py tell", "--wall"):
        assert needle in root
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("--serves", "--because", " tell", "--need", "--wall"):
        assert needle in readme
    assert "--wall" in (ROOT / "skills" / "ra-brainstorm" / "SKILL.md").read_text(encoding="utf-8")
    assert "ra_gate.py tell" in (ROOT / "skills" / "ra-ask" / "SKILL.md").read_text(encoding="utf-8")
    assert "section 0" in (ROOT / "references" / "intake-and-library.md").read_text(encoding="utf-8").lower()
    for p in ("SKILL.md", "README.md"):
        assert b"\r\n" not in (ROOT / p).read_bytes()
```

- [ ] **Step 2: Run** it. Expected: fails.
- [ ] **Step 3: Write the docs.** Keep the main skill's voice; add, do not restructure.
- [ ] **Step 4: Run** `python -m pytest -q tests`. Expected: all pass; report the totals.
- [ ] **Step 5: Checkpoint.** No commit. Do not run `install.py`; the controller does that with the owner's word.

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402
from test_lock_holes import FILLED_INVENTORY, edit_state, fill_plain_summary  # noqa: E402
from test_permissions import GATE, env_for, make_ws  # noqa: E402
from test_permissions import run as run_script  # noqa: E402

HEAD = ("| ID | Need | Kind | Core | State | Where it is, or what is missing | From |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n")


def lab(tmp_path):
    """A full RA lab (ra_gate init) with directives U-001..U-003 and a one-line vision."""
    ws = make_ws(tmp_path, env_for(tmp_path))
    entries = "".join(f"\n## U-{i:03d}\n> directive number {i}\n- **Source**: chat\n" for i in range(1, 4))
    (ws / "research" / "DIRECTIVES.md").write_text(rc.DIRECTIVES_HEADER + "\n" + entries, encoding="utf-8")
    (ws / "research" / "VISION_AND_MISSION.md").write_text(
        "# Vision\nA reasoner that learns from single examples.\n", encoding="utf-8")
    return ws


def write_map(ws, rows, tail=None):
    """Put section 0 (rows of 7 cells) above the sections already in research/INVENTORY.md."""
    inv = ws / "research" / "INVENTORY.md"
    old = inv.read_text(encoding="utf-8")
    if "## 0." in old:  # the template's own section 0 makes way
        old = old[:old.index("## 0.")] + old[old.index("## 1."):]
    body = "".join("| " + " | ".join(r) + " |\n" for r in rows)
    sec = "## 0. What the Idea Needs (the need map)\n> intro\n\n" + HEAD + body + "\n"
    inv.write_text(old.replace("## 1.", sec + "## 1.", 1) if tail is None else tail, encoding="utf-8")


GOOD = [
    ("N-01", "she tells a new cup is a cup", "FUNCTION", "CORE", "MISSING", "no generalising step exists", "U-002"),
    ("N-02", "cells that hold one seen thing", "PART", "for N-01", "HAVE", "`sandbox/H015/her/`", "U-001"),
    ("N-03", "a set of cups that differ", "DATA", "-", "PARTLY", "3 of 10 drawn", '"learns from single examples"'),
]


def test_read_need_map(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, GOOD)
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
    (("N-1x", "x", "PART", "CORE", "HAVE", "here", "U-001"), "N-1x"),       # bad id
    (("N-01", "x", "PART", "maybe", "HAVE", "here", "U-001"), "maybe"),     # bad core cell
])
def test_need_map_refusals(tmp_path, row, needle):
    ws = lab(tmp_path)
    write_map(ws, [row])
    assert any(needle in p for p in rc.need_map_problems(ws))


def test_short_quote_is_not_enough(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [("N-01", "x", "PART", "CORE", "HAVE", "here", '"learns"')])
    assert any("N-01" in p for p in rc.need_map_problems(ws))


def test_vision_quote_ignores_case_and_line_breaks(tmp_path):
    ws = lab(tmp_path)
    (ws / "research" / "VISION_AND_MISSION.md").write_text("# V\nlearns from\nsingle   examples\n", encoding="utf-8")
    write_map(ws, [("N-01", "x", "PART", "CORE", "HAVE", "here", '"LEARNS FROM single examples"')])
    assert rc.need_map_problems(ws) == []


def test_support_row_must_point_at_a_core_row(tmp_path):
    ws = lab(tmp_path)
    rows = [GOOD[0], ("N-02", "x", "PART", "for N-03", "HAVE", "here", "U-001"),
            ("N-03", "y", "PART", "-", "HAVE", "here", "U-001")]
    write_map(ws, rows)
    problems = rc.need_map_problems(ws)
    assert len(problems) == 1 and "N-02" in problems[0] and "N-03" in problems[0]


def test_duplicate_ids(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [GOOD[0], GOOD[0]])
    assert any("N-01" in p and "unique" in p for p in rc.need_map_problems(ws))


def test_cells_with_backticks_bold_and_escaped_pipe(tmp_path):
    ws = lab(tmp_path)
    rows = [("**N-01**", "`a \\| b` goes in", "`function`", "**CORE**", "missing", "run `x | y` here", "U-001")]
    write_map(ws, rows)
    (r,) = rc.read_need_map(ws)
    assert r["id"] == "N-01" and r["need"] == "a | b goes in" and r["kind"] == "FUNCTION" and r["core"]
    assert r["state"] == "MISSING" and r["where"] == "run x | y here" and r["source"] == "U-001"
    assert rc.need_map_problems(ws) == []


def test_hand_made_checklist_is_not_a_map(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [], tail="## 0. What the idea needs\n- [ ] a cup reader\n- [x] cells\n\n## 1. Stock\n")
    assert rc.read_need_map(ws) == []
    assert any("no need-map table" in p for p in rc.need_map_problems(ws))


def test_table_stops_at_next_heading(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, GOOD)
    assert len(rc.read_need_map(ws)) == 3  # the section 1 table below is not read


def test_brick_through_core(tmp_path):
    ws = lab(tmp_path)
    inv = ws / "research" / "INVENTORY.md"
    assert rc.brick_through_core(ws) == ""  # template placeholder
    base = inv.read_text(encoding="utf-8")
    for line, want in (("YES: N-01", "YES"), ("NO: the data stops at N-03", "NO"), ("maybe", "")):
        inv.write_text(base.replace("<YES: N-01, ... / NO: why not yet>", line), encoding="utf-8")
        assert rc.brick_through_core(ws) == want
    inv.write_text(base.replace("- **Runs through the core**", "- **Other**"), encoding="utf-8")
    assert rc.brick_through_core(ws) == ""


def fill_rest(ws):
    """INVENTORY sections 1-3 filled in, no need map."""
    text = FILLED_INVENTORY.format(status="NOT BUILT")
    text = text[:text.index("## 0.")] + text[text.index("## 1."):]  # FILLED_INVENTORY carries a map; drop it
    (ws / "research" / "INVENTORY.md").write_text(text, encoding="utf-8")


def test_inventory_not_populated_without_a_map_on_a_lab(tmp_path):
    ws = lab(tmp_path)
    rdir = ws / "research"
    fill_rest(ws)
    assert rc.is_inventory_populated(rdir, "fix") and not rc.is_inventory_populated(rdir, "lab")
    write_map(ws, GOOD)
    assert rc.is_inventory_populated(rdir, "lab")


def stage1_advance(ws, tmp_path):
    """`advance` from Stage 1 with the workflow map and a context snapshot in place; (code, output)."""
    (ws / "research" / "WORKFLOW_MAP.md").write_text("# Map\nfilled\n", encoding="utf-8")
    snap = ws / "research" / "context_snapshots" / "SNAPSHOT_REGISTRY.json"
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(json.dumps({"snapshots": {"S": {"status": "ACTIVE", "tier": "WORKFLOW_SLICE"}}}), encoding="utf-8")
    edit_state(ws, lambda d: d.update({"current_stage": "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING"}))
    code, out, err = run_script(GATE, ["advance", "--workspace", str(ws)], env_for(tmp_path), tmp_path)
    return code, out + err


def test_gate_advance_names_section_0(tmp_path):
    ws = lab(tmp_path)
    fill_rest(ws)
    code, out = stage1_advance(ws, tmp_path)
    assert code != 0 and "section 0" in out, out
    write_map(ws, GOOD)
    code, out = stage1_advance(ws, tmp_path)
    assert "section 0" not in out and "no hypothesis" in out


def test_fix_workspace_needs_no_map(tmp_path):
    ws = lab(tmp_path)
    fill_rest(ws)
    rdir = ws / "research"
    assert rc.is_inventory_populated(rdir, "fix")
    state = {"workspace_kind": "fix"}
    assert rc.workspace_kind(ws, state) == "fix"
    assert rc.is_inventory_populated(rdir, rc.workspace_kind(ws, state))
    # an older state without the mark is still a lab once the inventory is filled, map or not
    assert rc.workspace_kind(ws, {}) == "lab"


def test_core_row_with_a_leftover_placeholder_is_a_problem(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [GOOD[0], ("N-02", "x", "FUNCTION", "CORE", "MISSING", "gap", "<U-012, or a quoted line>")])
    problems = rc.need_map_problems(ws)
    assert [r["id"] for r in rc.read_need_map(ws)] == ["N-01", "N-02"]
    assert any("N-02" in p and "From" in p and "placeholder" in p for p in problems)


def test_real_need_with_a_placeholder_where_cell(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [GOOD[0], ("N-02", "cells", "PART", "-", "HAVE", "<where>", "U-001")])
    assert any("N-02" in p and "Where" in p and "placeholder" in p for p in rc.need_map_problems(ws))


def test_untouched_template_row_alone_is_skipped(tmp_path):
    ws = lab(tmp_path)
    assert rc.read_need_map(ws) == []
    assert any("no rows" in p for p in rc.need_map_problems(ws))


def test_dash_where_is_not_a_placeholder(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [GOOD[0], ("N-02", "cells", "PART", "-", "MISSING", "-", "U-001")])
    assert rc.need_map_problems(ws) == []


# ---------------------------------------------------------------- Task 9: the compass and the wall

IDEAS = ROOT / "scripts" / "ra_ideas.py"
WHY = ("--because", "the core test cannot run until this exists")


def mapped_lab(tmp_path, rows=GOOD):
    """A lab with a valid need map (N-01 CORE, N-02 support, N-03 off core) and the brick built."""
    ws = lab(tmp_path)
    (ws / "research" / "INVENTORY.md").write_text(
        FILLED_INVENTORY.format(status="RUNS (2026-12-06, python run.py, replies)"), encoding="utf-8")
    write_map(ws, rows)
    return ws


def hyp(ws, hid, slug, *flags, summary=None):
    """new-hypothesis; its report gets a plain summary (`summary`, or a default) so it can be advanced or concluded."""
    result = run_script(GATE, ["new-hypothesis", "--workspace", str(ws), "--id", hid, "--slug", slug,
                               "--user-idea", "a real sentence from the user", *flags], env_for(ws.parent), ws.parent)
    fill_plain_summary(ws, f"{hid.upper()}_{slug.lower()}", **({"text": summary} if summary else {}))
    return result


def finish(ws, verdict="FALSIFIED"):
    return run_script(GATE, ["conclude", "--workspace", str(ws), "--verdict", verdict,
                             "--issue", "the spike scored under target", "--workflow", "raced one family on real data",
                             "--found", "this family cannot reach the target"], env_for(ws.parent), ws.parent)


def ideas(ws, *args):
    return run_script(IDEAS, [*args, "--workspace", str(ws)], env_for(ws.parent), ws.parent)


def open_need_round(ws, *extra):
    return ideas(ws, "open", "--slug", "s", "--mutators", "mut-a", "--critic", "crit-a", *extra)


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


def test_third_off_core_in_a_row_is_refused(tmp_path):  # the koia shape: bench, bench, bench
    ws = mapped_lab(tmp_path)
    for n, slug in ((1, "bench-v1"), (2, "bench-v2")):
        assert hyp(ws, f"H00{n}", slug, "--serves", "N-03", *WHY)[0] == 0
        assert finish(ws)[0] == 0
    code, out, err = hyp(ws, "H003", "bench-v3", "--serves", "N-03", *WHY)
    assert code != 0 and "N-01" in err and "MISSING" in err and "--wall" in err and "ra_ideas.py open" in err
    assert not (ws / "research" / "hypotheses" / "H003_bench-v3").exists()
    assert rc.read_state(ws).get("active_hypothesis") is None and rc.read_state(ws)["off_core_streak"] == 2
    assert hyp(ws, "H003", "the-core", "--serves", "N-01")[0] == 0
    assert rc.read_state(ws)["off_core_streak"] == 0


def test_user_words_waive_the_streak(tmp_path):
    ws = mapped_lab(tmp_path)
    for n in (1, 2):
        assert hyp(ws, f"H00{n}", f"b{n}", "--serves", "N-03", *WHY)[0] == 0
        assert finish(ws)[0] == 0
    code, out, err = hyp(ws, "H003", "b3", "--serves", "N-03", *WHY, "--user-approved", "yes go on with the bench")
    assert code == 0, err
    assert rc.read_state(ws)["off_core_streak"] == 3


def test_support_row_is_still_off_core(tmp_path):
    ws = mapped_lab(tmp_path)
    for n in (1, 2):
        assert hyp(ws, f"H00{n}", f"cells{n}", "--serves", "N-02", *WHY)[0] == 0
        assert finish(ws)[0] == 0
    assert rc.read_state(ws)["serves"]["H001_cells1"]["on_core"] is False
    assert hyp(ws, "H003", "cells3", "--serves", "N-02", *WHY)[0] != 0


def test_parked_hypotheses_count_in_the_streak(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "b1", "--serves", "N-03", *WHY)[0] == 0
    assert hyp(ws, "H002", "b2", "--serves", "N-03", *WHY, "--user-approved", "park it, start the next")[0] == 0
    assert rc.read_state(ws)["off_core_streak"] == 2
    assert hyp(ws, "H003", "b3", "--serves", "N-03", *WHY, "--user-approved", "park it, start the next")[0] == 0


def test_no_map_refuses_even_with_user_approved(tmp_path):
    ws = lab(tmp_path)
    (ws / "research" / "INVENTORY.md").write_text(
        FILLED_INVENTORY.format(status="RUNS (x)").replace("| N-01 |", "| <x> |"), encoding="utf-8")
    code, out, err = hyp(ws, "H001", "a", "--serves", "N-01", "--user-approved", "yes just start it please")
    assert code != 0 and "section 0" in err
    assert not (ws / "research" / "hypotheses" / "H001_a").exists()
    assert rc.read_state(ws).get("active_hypothesis") is None


def test_koia_shape_checkbox_section0_message(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [], tail="## 0. spec, marked\n- [ ] a cup reader\n- [x] cells\n\n## 1. Stock\n| a | b |\n")
    code, out, err = hyp(ws, "H001", "a", "--serves", "N-01")
    assert code != 0 and "Turn the existing section 0 into the table; keep its content." in err
    # a lab with no section 0 at all gets the problems but not that sentence
    write_map(ws, [], tail="## 1. Stock\n| a | b |\n")
    code, out, err = hyp(ws, "H001", "a", "--serves", "N-01")
    assert code != 0 and "need-map table" in err and "Turn the existing" not in err


def test_open_hypothesis_keeps_working_without_a_map(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "a", "--serves", "N-01")[0] == 0
    write_map(ws, [], tail="## 0. spec, marked\n- [ ] a cup reader\n\n## 1. Stock\n")
    code, out, err = hyp(ws, "H001", "a")  # a rerun of the open one
    assert code == 0, err
    assert rc.read_state(ws)["serves"]["H001_a"]["needs"] == ["N-01"]


def test_rerun_changes_nothing(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "b", "--serves", "N-03", *WHY)[0] == 0
    before = rc.read_state(ws)
    assert hyp(ws, "H001", "b", "--serves", "N-01")[0] == 0
    after = rc.read_state(ws)
    assert after["serves"] == before["serves"] and after["off_core_streak"] == 1


def test_round_need_is_inherited_by_ideas(tmp_path):
    ws = mapped_lab(tmp_path)
    code, out, err = open_need_round(ws, "--need", "N-01")
    assert code == 0, out + err
    rdir, meta = rc.load_round(ws, "R001")
    assert meta["need"] == "N-01" and meta["wall"] is False and meta["tried"] == ""
    meta.update({"status": "REGISTERED", "survivors": [{"family": "fam-a", "rank": 1, "predicts": "x"}]})
    rc.save_round(rdir, meta)
    run = lambda *extra: run_script(GATE, ["new-hypothesis", "--workspace", str(ws), "--id", "H001", "--slug", "a",
                                           "--ideas", "R001", *extra], env_for(tmp_path), tmp_path)
    code, out, err = run()
    assert code == 0, err
    assert rc.read_state(ws)["serves"]["H001_a"] == {"needs": ["N-01"], "on_core": True, "because": ""}
    fill_plain_summary(ws, "H001_a")
    assert finish(ws)[0] == 0
    # a round without a need still wants --serves; --serves beats the round's need
    meta.update({"need": ""})
    rc.save_round(rdir, meta)
    assert run()[0] != 0
    code, out, err = run("--serves", "N-03", *WHY)
    assert code == 0 and rc.read_state(ws)["serves"]["H001_a"]["needs"] == ["N-03"], err


def test_open_need_forms_the_question(tmp_path):
    ws = mapped_lab(tmp_path)
    code, out, err = open_need_round(ws, "--need", "N-01")
    assert code == 0, out + err
    assert rc.load_round(ws, "R001")[1]["question"] == 'how do we make "she tells a new cup is a cup" work'
    assert "## THE WALL" not in (rc.load_round(ws, "R001")[0] / "CONTEXT.md").read_text(encoding="utf-8")


def test_open_need_refusals(tmp_path):
    ws = mapped_lab(tmp_path)
    assert open_need_round(ws, "--need", "N-99")[0] != 0
    code, out, err = open_need_round(ws, "--need", "N-01", "--wall")
    assert code != 0 and "--tried" in err
    assert open_need_round(ws, "--need", "N-01", "--wall", "--tried", "too short")[0] != 0
    assert open_need_round(ws, "--wall", "--tried", "x" * 30)[0] != 0  # --wall without --need
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "README.md").write_text("# Cups\n", encoding="utf-8")
    code, out, err = open_need_round(plain, "--need", "N-01")
    assert code != 0 and "need map" in err
    assert not (ws / "research" / "ideas").exists() or not list((ws / "research" / "ideas").glob("R*"))


def test_wall_round_context(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "first-try", "--serves", "N-01")[0] == 0
    assert finish(ws)[0] == 0
    tried = "tried raw pixel distance; it stops at the second cup, every cup looks alike"
    code, out, err = open_need_round(ws, "--need", "N-01", "--wall", "--tried", tried)
    assert code == 0, out + err
    rdir, meta = rc.load_round(ws, "R001")
    assert meta["wall"] is True and meta["tried"] == tried and meta["need"] == "N-01"
    ctx = (rdir / "CONTEXT.md").read_text(encoding="utf-8")
    assert ctx.index("## QUESTION") < ctx.index("## THE WALL") < ctx.index("## SEED" if "## SEED" in ctx else "## THE USER SAID")
    wall = ctx[ctx.index("## THE WALL"):].split("\n## ")[0]
    assert tried in wall and "H001_first-try" in wall and "FALSIFIED" in wall


def test_old_rounds_still_load(tmp_path):
    ws = mapped_lab(tmp_path)
    assert open_need_round(ws, "--need", "N-01")[0] == 0
    rdir, meta = rc.load_round(ws, "R001")
    for k in ("need", "wall", "tried"):
        meta.pop(k)
    rc.save_round(rdir, meta)
    assert rc.load_round(ws, "R001")[1].get("need", "") == ""


def test_board_shows_core_lines(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "bench", "--serves", "N-03", *WHY)[0] == 0
    board = rc.render_board(ws)
    lines = board.splitlines()
    aim = next(i for i, ln in enumerate(lines) if ln.startswith("AIM"))
    assert lines[aim + 1].startswith("CORE N-01") and "MISSING | last worked: never" in lines[aim + 1]
    assert lines[aim + 2].startswith("OFF CORE x1") and "did not serve the core" in lines[aim + 2]
    assert "CORE N-01" in rc.render_board(ws, "summary") and "OFF CORE x1" in rc.render_board(ws, "summary")
    assert finish(ws)[0] == 0
    assert hyp(ws, "H002", "core", "--serves", "N-01")[0] == 0
    assert hyp(ws, "H002", "core")[0] == 0
    assert "last worked: H002_core, 0 hypotheses ago" in rc.render_board(ws)
    assert finish(ws)[0] == 0
    assert hyp(ws, "H003", "bench", "--serves", "N-03", *WHY)[0] == 0
    assert "last worked: H002_core, 1 hypothesis ago" in rc.render_board(ws)
    assert "OFF CORE" in rc.render_board(ws)


def test_core_status_counts_from_serves_order(tmp_path):
    ws = mapped_lab(tmp_path)
    state = {"serves": {"H001_a": {"needs": ["N-01"]}, "H002_b": {"needs": ["N-03"]}, "H003_c": {"needs": ["N-03"]}}}
    assert rc.core_status(ws, state) == [
        {"id": "N-01", "need": "she tells a new cup is a cup", "state": "MISSING", "last_hyp": "H001_a", "ago": 2}]
    assert rc.core_status(ws, {})[0]["last_hyp"] == "" and rc.core_status(ws, {})[0]["ago"] == 0


def test_board_map_mismatch_and_brick_line(tmp_path):
    rows = [GOOD[0], GOOD[1], ("N-03", "a set of cups that differ", "DATA", "-", "MISSING", "none drawn", "U-001")]
    ws = mapped_lab(tmp_path, rows)
    assert hyp(ws, "H001", "cups", "--serves", "N-03", *WHY)[0] == 0
    board = rc.render_board(ws)
    assert "MAP MISMATCH" not in board and "does not run through the core" not in board
    rc_state = rc.read_state(ws)
    rc_state["graduations"] = [{"hypothesis": "H001_cups"}]
    rc.write_state(ws, rc_state)
    inv = ws / "research" / "INVENTORY.md"
    inv.write_text(inv.read_text(encoding="utf-8") + "- **Runs through the core**: NO: the data stops at N-03\n",
                   encoding="utf-8")
    board = rc.render_board(ws)
    assert "MAP MISMATCH  : N-03 is MISSING but H001_cups, which served it, is PROVEN" in board
    assert "BRICK         : does not run through the core yet" in board
    assert "MAP MISMATCH" not in rc.render_board(ws, "summary")


def test_board_without_a_map_or_on_a_fix_workspace_has_no_compass(tmp_path):
    ws = lab(tmp_path)
    assert "CORE " not in rc.render_board(ws) and "OFF CORE" not in rc.render_board(ws)
    (tmp_path / "b").mkdir()
    ws2 = mapped_lab(tmp_path / "b")
    assert "CORE N-01" in rc.render_board(ws2)
    edit_state(ws2, lambda d: d.update({"workspace_kind": "fix"}))
    assert "CORE N-01" not in rc.render_board(ws2)


def test_conclude_prints_map_update_and_wall_command(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "core", "--serves", "N-01")[0] == 0
    code, out, err = finish(ws)
    assert code == 0, err
    assert "Update the need map (research/INVENTORY.md section 0): N-01 she tells a new cup is a cup" in out
    assert 'ra_ideas.py open --need N-01 --wall --tried "' in out
    assert hyp(ws, "H002", "bench", "--serves", "N-03", *WHY)[0] == 0
    code, out, err = finish(ws)
    assert "Update the need map" in out and "N-03" in out and "--wall" not in out


def test_resume_gaps(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "a", "--serves", "N-01")[0] == 0
    resume = lambda: run_script(GATE, ["resume", "--workspace", str(ws)], env_for(tmp_path), tmp_path)[1]
    assert "no need map" not in resume() and "serves no recorded need" not in resume()
    write_map(ws, [], tail="## 0. spec, marked\n- [ ] x\n\n## 1. Stock\n")
    edit_state(ws, lambda d: d.pop("serves"))
    out = resume()
    assert "no need map (INVENTORY.md section 0)" in out and "open hypothesis serves no recorded need" in out


def test_fix_workspace_untouched(tmp_path):
    ws = lab(tmp_path)
    edit_state(ws, lambda d: d.update({"workspace_kind": "fix"}))
    code, out, err = run_script(GATE, ["new-hypothesis", "--workspace", str(ws), "--id", "H001", "--slug", "a",
                                       "--serves", "N-99"], env_for(tmp_path), tmp_path)
    assert code == 0, err
    state = rc.read_state(ws)
    assert "serves" not in state and "off_core_streak" not in state
    assert "CORE" not in out and "Update the need map" not in finish(ws)[1]


def test_mixed_serves_is_on_core_and_resets_the_streak(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "bench", "--serves", "N-03", *WHY)[0] == 0
    assert finish(ws)[0] == 0
    assert rc.read_state(ws)["off_core_streak"] == 1
    assert hyp(ws, "H002", "both", "--serves", "N-01,N-03")[0] == 0
    state = rc.read_state(ws)
    assert state["serves"]["H002_both"]["on_core"] is True
    assert state["serves"]["H002_both"]["needs"] == ["N-01", "N-03"] and state["off_core_streak"] == 0


def test_reopened_id_moves_to_the_end_of_serves(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "a", "--serves", "N-01")[0] == 0
    assert finish(ws)[0] == 0
    assert hyp(ws, "H002", "b", "--serves", "N-03", *WHY)[0] == 0
    assert finish(ws)[0] == 0
    assert hyp(ws, "H001", "a", "--serves", "N-01")[0] == 0
    state = rc.read_state(ws)
    assert list(state["serves"]) == ["H002_b", "H001_a"]
    assert rc.core_status(ws, state)[0]["ago"] == 0


def test_docs_carry_the_map_compass_and_tell():
    root = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for needle in ("need map", "--serves", "## Talking to the User", "ra_gate.py tell", "--wall"):
        assert needle in root
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("--serves", "--because", " tell", "--need", "--wall"):
        assert needle in readme
    brain = (ROOT / "skills" / "ra-brainstorm" / "SKILL.md").read_text(encoding="utf-8")
    assert "--wall" in brain
    assert "ra_gate.py tell" in (ROOT / "skills" / "ra-ask" / "SKILL.md").read_text(encoding="utf-8")
    assert "section 0" in (ROOT / "references" / "intake-and-library.md").read_text(encoding="utf-8").lower()
    for p in ("SKILL.md", "README.md", "docs/REFERENCE.md"):
        assert b"\r\n" not in (ROOT / p).read_bytes()


def test_brainstorm_skill_body_stays_under_700_words():
    # tests/test_ideas.py has no skill-length helper to import, so the count is made here (body below the frontmatter)
    text = (ROOT / "skills" / "ra-brainstorm" / "SKILL.md").read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[1]
    assert len(body.split()) < 700

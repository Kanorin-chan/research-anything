"""Presentation: the `Plain summary` line, `ra_gate.py tell`, and the user-update reminder."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402
from test_lock_holes import edit_state  # noqa: E402
from test_needs import GOOD, WHY, finish, hyp, lab, mapped_lab, write_map  # noqa: E402
from test_permissions import GATE, env_for  # noqa: E402
from test_permissions import run as run_script  # noqa: E402

SUMMARY_1 = "I tried to teach her a new cup from one picture of a cup."
SUMMARY_2 = "I checked that her cells keep one seen thing apart from the next."
SUMMARY_3 = "I am trying a second way for her to guess what a new cup looks like."
UNFILLED = "- **Plain summary**: " + rc.PLAIN_SUMMARY_TEMPLATE
LEAK = r"\bN-\d+|\bH\d{3}|STAGE_|RA_SCORE|research/|\.md\b|\.py\b"


def gate(ws, *args, env=None):
    code, out, err = run_script(GATE, [args[0], "--workspace", str(ws), *args[1:]], env or env_for(ws.parent), ws.parent)
    return code, out.replace("\r\n", "\n"), err.replace("\r\n", "\n")


def report(ws, full_id):
    return ws / "research" / "hypotheses" / full_id / "REPORT.md"


def log_row(ws, full_id, verdict):
    with (ws / "research" / "LAB_LOG.md").open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| `2026-12-11T10:00:00` | `{full_id}` | `-` | `tester` | `{verdict}` | found it | `-` |\n")


def told_lab(tmp_path):
    """H001 FALSIFIED (served N-01), H002 PROVEN (served N-02), H003 open (serves N-01); all have a plain summary."""
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "cups", "--serves", "N-01", summary=SUMMARY_1)[0] == 0
    assert finish(ws)[0] == 0
    assert hyp(ws, "H002", "cells", "--serves", "N-02", *WHY, summary=SUMMARY_2)[0] == 0
    text = report(ws, "H002_cells").read_text(encoding="utf-8").replace("`PENDING`", "`PROVEN`")
    report(ws, "H002_cells").write_bytes(text.encode("utf-8"))
    log_row(ws, "H002_cells", "PROVEN")
    edit_state(ws, lambda d: d.update(active_hypothesis=None, current_stage="STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING"))
    assert hyp(ws, "H003", "guess", "--serves", "N-01", summary=SUMMARY_3)[0] == 0
    return ws


def test_tell_is_plain(tmp_path):
    ws = told_lab(tmp_path)
    code, out, err = gate(ws, "tell")
    assert code == 0, err
    for head in ("THE IDEA", "THE CORE", "WHAT WORKS NOW", "WHAT IS STILL MISSING", "WHAT JUST HAPPENED", "WHAT IS NEXT"):
        assert head in out
    assert "WHAT I NEED FROM YOU" not in out
    assert "she tells a new cup is a cup: not there yet" in out
    assert "cells that hold one seen thing" in out.split("WHAT WORKS NOW")[1].split("WHAT IS STILL")[0]
    assert "It did not work." in out and "It worked." in out
    assert SUMMARY_3 in out.split("WHAT IS NEXT")[1]
    assert not re.search(LEAK, out)
    assert max(len(ln) for ln in out.splitlines()) <= 88
    assert out.index(SUMMARY_2) < out.index(SUMMARY_1)  # newest first


def test_tell_technical_adds_ids(tmp_path):
    out = gate(told_lab(tmp_path), "tell", "--technical")[1]
    assert "[N-01" in out and "H001" in out
    assert "[N-01 MISSING]" in out and "[H001_cups FALSIFIED]" in out and "[H002_cells PROVEN]" in out
    assert "[research/VISION_AND_MISSION.md]" in out and "[N-02 HAVE, sandbox/H015/her/]" in out
    assert "[H003_guess STAGE_" in out
    assert max(len(ln) for ln in out.splitlines()) <= 88


def test_tell_shows_the_best_score_in_technical_mode(tmp_path):
    ws = told_lab(tmp_path)
    edit_state(ws, lambda d: d.update(scoreboard={"H001_cups": {"approaches": {"aa": {"rounds": [
        {"score": 0.41}, {"score": 0.3}]}}}}, stop_rules={"H001_cups": {"metric": "m", "target": 0.9}}))
    out = gate(ws, "tell", "--technical")[1]
    assert re.search(r"\[H001_cups FALSIFIED score 0\.[34]\d*\]", out), out


def test_tell_on_an_empty_lab(tmp_path):
    ws = lab(tmp_path)  # a lab with no map and nothing concluded
    code, out, err = gate(ws, "tell")
    assert code == 0 and "Traceback" not in err, err
    for head in ("THE IDEA", "THE CORE", "WHAT WORKS NOW", "WHAT IS STILL MISSING", "WHAT JUST HAPPENED", "WHAT IS NEXT"):
        assert head in out
    assert "A reasoner that learns from single examples." in out  # the aim is there
    assert out.count("Nothing yet.") >= 4
    assert "WHAT I NEED FROM YOU" not in out


def test_tell_on_a_bare_folder(tmp_path):
    bare = tmp_path / "bare"
    bare.mkdir()
    code, out, err = gate(bare, "tell")
    assert code == 0 and "Traceback" not in err, err
    assert out.count("Nothing yet.") == 6 and not (bare / "research").exists()


def test_tell_changes_nothing(tmp_path):
    ws = told_lab(tmp_path)
    before = {p: p.read_bytes() for p in ws.rglob("*") if p.is_file()}
    assert gate(ws, "tell")[0] == 0 and gate(ws, "tell", "--technical")[0] == 0
    after = {p: p.read_bytes() for p in ws.rglob("*") if p.is_file()}
    assert before == after


def test_tell_cp932_console(tmp_path):
    ws = lab(tmp_path)
    write_map(ws, [("N-01", "she tells a cup ☃ from a mug ŵ", "FUNCTION", "CORE", "MISSING", "gap", "U-002")])
    env = env_for(tmp_path, PYTHONIOENCODING="cp932", PYTHONUTF8="0")
    code, out, err = gate(ws, "tell", env=env)
    assert code == 0 and "Traceback" not in err, err
    assert "☃" in out and "not there yet" in out


def test_tell_strips_ids_from_copied_text_only_in_plain_mode(tmp_path):
    ws = mapped_lab(tmp_path)
    (ws / "research" / "ideas" / "R001").mkdir(parents=True)
    (ws / "research" / "ideas" / "R001" / "ROUND.json").write_text('{"id": "R001"}', encoding="utf-8")
    summary = "H001_cups, from round R001, tried N-01 and ended at STAGE_4_ADVERSARIAL (RA_SCORE=0.4) with a cup."
    assert hyp(ws, "H001", "cups", "--serves", "N-01", summary=summary)[0] == 0
    plain = gate(ws, "tell")[1]
    assert not re.search(LEAK, plain)
    assert "from round, tried and ended at with a cup." in plain.replace("\n  ", " ")
    tech = gate(ws, "tell", "--technical")[1].replace("\n  ", " ")
    assert "H001_cups, from round R001, tried N-01 and ended at STAGE_4_ADVERSARIAL (RA_SCORE=0.4) with a cup." in tech


def test_id_tokens_are_removed_and_spacing_tidied():
    known = ("H003_x_y", "H003", "N-01", "R002")
    assert rc._plain_ids("H003_x_y, a test of N-01 (R002) in STAGE_2_X (RA_SCORE=3).", known) == "a test of in."
    assert rc._plain_ids("It used H2O and R2D2 but not H12 .", known) == "It used H2O and R2D2 but not H12."


def test_long_unbroken_word_is_broken_at_88(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "cups", "--serves", "N-01", summary="x" * 200)[0] == 0
    for flags in ((), ("--technical",)):
        out = gate(ws, "tell", *flags)[1]
        assert max(len(ln) for ln in out.splitlines()) <= 88, flags


def test_tell_asks_for_sign_off_when_graduation_waits(tmp_path):
    ws = told_lab(tmp_path)
    edit_state(ws, lambda d: d.update(current_stage="STAGE_7_GRADUATION_REVIEW"))
    out = gate(ws, "tell")[1]
    assert "WHAT I NEED FROM YOU" in out
    need = out.split("WHAT I NEED FROM YOU")[1]
    assert "waits for your word" in need and SUMMARY_3 in need.replace("\n  ", " ")
    assert not re.search(LEAK, out)
    assert "[H003_guess graduation]" in gate(ws, "tell", "--technical")[1]


def test_tell_asks_for_a_direction_after_five_falsifications(tmp_path):
    ws = told_lab(tmp_path)
    edit_state(ws, lambda d: d.update(active_hypothesis=None, consecutive_falsifications=5))
    out = gate(ws, "tell")[1]
    assert "WHAT I NEED FROM YOU" in out and "5 tries in a row did not work" in out
    assert "keep going or change direction" in out.replace("\n  ", " ")


@pytest.mark.parametrize("value, status", [
    (rc.PLAIN_SUMMARY_TEMPLATE, "placeholder"),
    ("<anything else in angle brackets>", "placeholder"),
    ("", "placeholder"),
    ("too short", "short"),
    ("exactly twenty chars", "ok"),
    ("A real sentence a person outside the project can follow.", "ok"),
])
def test_plain_summary_check(value, status):
    assert rc.plain_summary_check(f"# R\n\n- **Plain summary**: {value}\n\n## 1. x\n")[0] == status


def test_plain_summary_check_no_line_and_continuation():
    assert rc.plain_summary_check("# R\n## 1. Provenance\n")[0] == "no_line"
    status, value = rc.plain_summary_check("# R\n\n- **Plain summary**: first part of it,\n  and the second part.\n- next\n")
    assert status == "ok" and value == "first part of it, and the second part."


def test_plain_summary_reads_live_and_graveyard_copies(tmp_path):
    ws = told_lab(tmp_path)
    assert rc.plain_summary(ws, "H001_cups") == SUMMARY_1  # FALSIFIED: copy in research/graveyard too
    live = report(ws, "H001_cups")
    live.write_bytes(live.read_bytes().replace(SUMMARY_1.encode(), rc.PLAIN_SUMMARY_TEMPLATE.encode()))
    assert rc.plain_summary(ws, "H001_cups") == SUMMARY_1  # the archived copy still has it
    assert rc.plain_summary(ws, "H404_nothing") == ""
    assert rc.plain_summary(ws, "../x") == ""


def test_new_report_carries_the_line_first(tmp_path):
    ws = mapped_lab(tmp_path)
    raw = run_script(GATE, ["new-hypothesis", "--workspace", str(ws), "--id", "H001", "--slug", "cups",
                            "--user-idea", "a real sentence from the user", "--serves", "N-01"], env_for(tmp_path), tmp_path)
    assert raw[0] == 0
    lines = report(ws, "H001_cups").read_text(encoding="utf-8").splitlines()
    assert lines[2] == UNFILLED and lines[0].startswith("# Hypothesis Lab Report")


def raw_hyp(ws, hid="H001", slug="cups"):
    code, out, err = run_script(GATE, ["new-hypothesis", "--workspace", str(ws), "--id", hid, "--slug", slug,
                                       "--user-idea", "a real sentence from the user", "--serves", "N-01"],
                                env_for(ws.parent), ws.parent)
    assert code == 0, err
    return report(ws, f"{hid}_{slug}")


def test_plain_summary_is_required_at_conclude(tmp_path):
    ws = mapped_lab(tmp_path)
    path = raw_hyp(ws)
    code, out, err = finish(ws)
    assert code != 0 and "Plain summary" in err and "H001_cups/REPORT.md" in err.replace("\\", "/")
    assert "what they" not in err and "outside the project can follow" in err
    assert rc.read_state(ws)["active_hypothesis"] == "H001_cups"  # nothing changed
    path.write_bytes(path.read_bytes().replace(rc.PLAIN_SUMMARY_TEMPLATE.encode(), b"too short"))
    code, out, err = finish(ws)
    assert code != 0 and "Plain summary" in err and "20 characters" in err
    path.write_bytes(path.read_bytes().replace(b"too short", SUMMARY_1.encode()))
    assert finish(ws)[0] == 0


def test_plain_summary_is_required_to_leave_stage_2(tmp_path):
    ws = mapped_lab(tmp_path)
    path = raw_hyp(ws)
    (ws / "research" / "WORKFLOW_MAP.md").write_text("# Map\nfilled\n", encoding="utf-8")
    from test_ideas import stage2_report_filled
    stage2_report_filled(ws, "H001_cups")
    edit_state(ws, lambda d: d.update(current_stage="STAGE_2_HYPOTHESIS_FORMULATION"))
    code, out, err = gate(ws, "advance")
    assert code != 0 and "Plain summary" in err and "advance out of Stage 2" in err, err
    path.write_bytes(path.read_bytes().replace(rc.PLAIN_SUMMARY_TEMPLATE.encode(), SUMMARY_1.encode()))
    code, out, err = gate(ws, "advance")
    assert "Plain summary" not in err  # it moved on to the next check (or passed)


def test_old_report_without_the_line(tmp_path):
    ws = told_lab(tmp_path)
    # H002 (concluded) and H003 (open) both predate the line
    for full in ("H002_cells", "H003_guess"):
        path = report(ws, full)
        path.write_bytes("\n".join(ln for ln in path.read_text(encoding="utf-8").splitlines()
                                   if "Plain summary" not in ln).encode("utf-8") + b"\n")
    out = gate(ws, "tell")[1]
    assert SUMMARY_2 not in out and SUMMARY_3 not in out and SUMMARY_1 in out  # tell skips older reports
    code, out, err = finish(ws)
    assert code != 0 and "Plain summary" in err
    assert rc.PLAIN_SUMMARY_LINE in err  # the exact line to paste
    assert rc.read_state(ws)["active_hypothesis"] == "H003_guess"


def test_user_update_is_shown(tmp_path):
    ws = mapped_lab(tmp_path)
    assert hyp(ws, "H001", "cups", "--serves", "N-01")[0] == 0
    code, out, err = finish(ws)
    assert code == 0, err
    assert "Before you tell the user" in out and "ra_gate.py tell" in out
    assert out.count("Before you tell the user") == 1


def test_user_update_is_not_shown_by_tell_or_a_plain_refusal(tmp_path):
    ws = mapped_lab(tmp_path)
    raw_hyp(ws)
    code, out, err = finish(ws)  # refused for the plain summary: nothing is said to the user
    assert code != 0 and "Before you tell the user" not in out + err
    assert "Before you tell the user" not in gate(ws, "tell")[1]


def test_user_update_comes_once_with_the_graduation_wait(tmp_path):
    ws = told_lab(tmp_path)
    edit_state(ws, lambda d: d.update(current_stage="STAGE_7_GRADUATION_REVIEW"))
    code, out, err = gate(ws, "graduate")
    assert code != 0 and "sign-off" in err
    assert (out + err).count("Before you tell the user") == 1, out + err


def test_user_update_comes_with_the_five_falsification_checkpoint(tmp_path):
    ws = mapped_lab(tmp_path)
    edit_state(ws, lambda d: d.update(consecutive_falsifications=5))
    code, out, err = hyp(ws, "H001", "cups", "--serves", "N-01")
    assert code != 0 and "5 consecutive" in err
    assert out.count("Before you tell the user") == 1


ORDINARY = "the H264 codec, an H100 card, an R2 unit, R2-D2, N-95 masks, N-gram models and H2O"


def test_ordinary_words_survive_and_real_ids_go(tmp_path):
    ws = mapped_lab(tmp_path)
    (ws / "research" / "ideas" / "R001").mkdir(parents=True)
    (ws / "research" / "ideas" / "R001" / "ROUND.json").write_text('{"id": "R001"}', encoding="utf-8")
    summary = f"Look at {ORDINARY}; also H001 and H001_cups and N-01 and R001 here."
    assert hyp(ws, "H001", "cups", "--serves", "N-01", summary=summary)[0] == 0
    plain = gate(ws, "tell")[1].replace("\n  ", " ")
    assert f"Look at {ORDINARY}; also and and and here." in plain


def test_unknown_ids_survive_on_a_bare_folder(tmp_path):
    ws = lab(tmp_path)
    assert rc.tell_text(ws).count("Nothing yet.") >= 1
    assert rc._plain_ids("H001 and N-01", ()) == "H001 and N-01"


def test_filler_summary_is_refused_and_a_sentence_accepted(tmp_path):
    ws = mapped_lab(tmp_path)
    path = raw_hyp(ws)
    for filler in ("a" * 20, "ab ab ab ab ab ab ab"):
        path.write_bytes(path.read_bytes().replace(rc.PLAIN_SUMMARY_TEMPLATE.encode(), filler.encode()))
        code, out, err = finish(ws)
        assert code != 0 and "Plain summary" in err and "REPORT.md" in err, err
        path.write_bytes(path.read_bytes().replace(filler.encode(), rc.PLAIN_SUMMARY_TEMPLATE.encode()))
    path.write_bytes(path.read_bytes().replace(rc.PLAIN_SUMMARY_TEMPLATE.encode(), SUMMARY_1.encode()))
    assert finish(ws)[0] == 0


def test_tell_survives_corrupt_values(tmp_path):
    ws = told_lab(tmp_path)
    edit_state(ws, lambda d: d.update(consecutive_falsifications="lots", current_stage=7))
    write_map(ws, [("N-01", "a thing", "FUNCTION", "CORE", "SOMEDAY", "gap", "U-002")])
    code, out, err = gate(ws, "tell")
    assert code == 0 and "Traceback" not in err, err
    assert "a thing" in out


def test_next_step_text_has_no_stage_numbers(tmp_path):
    assert rc._plain_next("Stage 3") == "The next step has not been chosen yet."
    assert rc._plain_next("finish stage 2 notes (ra_gate.py advance)") == "Finish notes."
    assert rc._plain_next("open the next hypothesis (ra_gate.py new-hypothesis)") == "Open the next hypothesis."
    assert rc._plain_next("research/INVENTORY.md section 3") == "The next step has not been chosen yet."
    assert rc._plain_next("   ") == "The next step has not been chosen yet."

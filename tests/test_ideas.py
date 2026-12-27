import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402
import ra_ideas as ri  # noqa: E402
import ra_ideas_format as rf  # noqa: E402
from test_lock_holes import FILLED_INVENTORY, WAIVERS, edit_state, fill_plain_summary  # noqa: E402
from test_permissions import GATE, env_for, make_ws  # noqa: E402
from test_permissions import run as run_script  # noqa: E402

IDEAS = ROOT / "scripts" / "ra_ideas.py"


def run(ws, *args, env=None):
    env = env or {**os.environ, "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, str(IDEAS), *args, "--workspace", str(ws)], capture_output=True, env=env,
                       timeout=120)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8")  # strict: every byte printed must be UTF-8


def lab(tmp_path):
    """A full RA lab (ra_gate init) whose DIRECTIVES.md holds 70 user directives, U-001 oldest."""
    ws = make_ws(tmp_path, env_for(tmp_path))
    entries = "".join(f"\n## U-{i:03d}\n> directive number {i}\n- **Source**: chat\n" for i in range(1, 71))
    (ws / "research" / "DIRECTIVES.md").write_text(rc.DIRECTIVES_HEADER + "\n" + entries, encoding="utf-8")
    return ws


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
    assert rc.check_answers("1. checked the shelf online\n2. nearest thing differs in the gate\n3. mutant two is closest, it differs by cost\n", "idea-handover") == []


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


def test_standalone_idea_points_at_project_docs(tmp_path):
    ws = tmp_path / "plain"
    ws.mkdir()
    (ws / "README.md").write_text("# Curtain shop\n", encoding="utf-8")
    run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")
    ctx = (ws / "research" / "ideas" / "R001_s" / "CONTEXT.md").read_text(encoding="utf-8")
    idea = ctx[ctx.index("## THE IDEA"):ctx.index("## QUESTION")]
    assert FIXED in idea and "PROJECT DOCS" in idea


FIXED = "This is fixed. You are looking for a way to make it work, not for something to do instead."


def test_board_aim_ignores_untouched_vision_template(tmp_path):
    (tmp_path / "research").mkdir()
    vision = (ROOT / "resources" / "templates" / "VISION_AND_MISSION.md").read_text(encoding="utf-8")
    (tmp_path / "research" / "VISION_AND_MISSION.md").write_text(vision, encoding="utf-8")
    assert rc.board_aim(tmp_path) == ""
    filled = vision.replace("<Describe what is being invented/researched and why standard approaches fail>",
                            "A robot that learns what a cup is from two cups")
    (tmp_path / "research" / "VISION_AND_MISSION.md").write_text(filled, encoding="utf-8")
    assert rc.board_aim(tmp_path) == "A robot that learns what a cup is from two cups"


def test_context_sections_in_order_and_seed_only_when_given(tmp_path):
    ws = lab(tmp_path)
    run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")
    ctx = (rc.load_round(ws, "R001")[0] / "CONTEXT.md").read_text(encoding="utf-8")
    heads = ["## THE IDEA", "## QUESTION", "## INVARIANTS", "## WHAT EXISTS", "## THE USER SAID", "## DEAD ENDS",
             "## LESSONS"]
    assert [ctx.index(h) for h in heads] == sorted(ctx.index(h) for h in heads)
    assert "## SEED" not in ctx and "INV-001" in ctx
    idea = ctx[ctx.index("## THE IDEA"):ctx.index("## QUESTION")]
    assert FIXED in idea and "not written yet" in idea
    assert "<Describe what is being invented" not in ctx                     # the untouched VISION template
    run(ws, "close", "--round", "R001", "--reason", "next test")
    vision = ws / "research" / "VISION_AND_MISSION.md"
    vision.write_text(vision.read_text(encoding="utf-8").replace(
        "<Describe what is being invented/researched and why standard approaches fail>",
        "A robot that learns what a cup is from two cups"), encoding="utf-8")
    run(ws, "open", "--slug", "t", "--question", "q?", "--seed", "a cup is what holds tea",
        "--mutators", "a", "--critic", "b")
    ctx = (rc.load_round(ws, "R002")[0] / "CONTEXT.md").read_text(encoding="utf-8")
    assert ctx.index("## QUESTION") < ctx.index("## SEED") < ctx.index("## INVARIANTS")
    assert "a cup is what holds tea" in ctx
    assert "A robot that learns what a cup is from two cups" in ctx[:ctx.index("## QUESTION")]


def test_briefs_carry_rules_format_paths_and_handover(tmp_path):
    ws = lab(tmp_path)
    run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "m1", "m2", "m3", "--critic", "c")
    rdir = rc.load_round(ws, "R001")[0]
    mut = (rdir / "MUTATOR_BRIEF_m1.md").read_text(encoding="utf-8")
    for needle in ("FLIP", "MERGE", "REMOVE", "STEAL", "EXTREME", "12", "3 different fields", "6 mutants",
                   "## SHELF", "## OBVIOUS", "### M1:", "# IDEAS - R001 - m1",
                   "research/ideas/R001_s/IDEAS_m1.md", "research/ideas/R001_s/CONTEXT.md",
                   "Mutator m1, before you hand round R001 back", "## Handover answers",
                   "| WORLD |", "| PROJECT |", "| USER |", "| WALL |", "FITS THE IDEA:", "SWAP",
                   "you do not have nothing", "The idea is fixed"):
        assert needle in mut, needle
    assert "Lead with `FLIP` and `REMOVE`" in mut
    assert "Lead with `MERGE` and `STEAL`" in (rdir / "MUTATOR_BRIEF_m2.md").read_text(encoding="utf-8")
    assert "Lead with `EXTREME` and `STEAL`" in (rdir / "MUTATOR_BRIEF_m3.md").read_text(encoding="utf-8")
    crit = (rdir / "CRITIC_BRIEF.md").read_text(encoding="utf-8")
    for needle in ("SURVIVES", "NEEDS-TEST", "DEAD", "KILLED BY", "RENAMED", "# CRITIQUE - R001 - c",
                   "## RANKING", "## HYBRIDS", "research/ideas/R001_s/CRITIQUE.md",
                   "research/ideas/R001_s/IDEAS_m1.md", "research/ideas/R001_s/IDEAS_m3.md",
                   "SWAP", "- NEEDS:", "## BUILD TARGETS", "The idea is fixed", "FITS THE IDEA"):
        assert needle in crit, needle
    for f in rdir.iterdir():
        raw = f.read_bytes()
        assert b"\r\n" not in raw and b"{{" not in raw and b"{unknown" not in raw, f.name
    run(ws, "close", "--round", "R001", "--reason", "next test")
    run(ws, "open", "--slug", "t", "--question", "q?", "--mutators", "solo", "--critic", "c")
    assert "Lead with" not in (rc.load_round(ws, "R002")[0] / "MUTATOR_BRIEF_solo.md").read_text(encoding="utf-8")


def test_open_refuses_bad_names(tmp_path):
    ws = lab(tmp_path)
    code, out = run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a/b", "--critic", "c")
    assert code != 0 and "[RA IDEAS] REFUSED" in out and "a/b" in out
    assert run(ws, "open", "--slug", "bad slug", "--question", "q?", "--mutators", "a", "--critic", "c")[0] != 0
    assert run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "a", "--critic", "c")[0] != 0
    assert run(ws, "open", "--slug", "s", "--question", " ", "--mutators", "a", "--critic", "c")[0] != 0
    assert rc.list_rounds(ws) == []


def test_open_again_second_pass(tmp_path):
    ws = lab(tmp_path)
    run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "b", "--critic", "c")
    rdir, meta = rc.load_round(ws, "R001")
    assert (meta["build_targets"], meta["opened_at_p2"]) == ([], "")
    again = ["open", "--round", "R001", "--again"]
    code, out = run(ws, *again, "--mutators", "d", "--critic", "e")
    assert code != 0 and "CRITIQUE.md" in out                                   # first pass not critiqued yet
    (rdir / "CRITIQUE.md").write_text("# CRITIQUE - R001 - c\n", encoding="utf-8")
    for mutators, critic in ((["c"], "e"), (["d"], "a"),                      # cross-role reuse
                             (["a", "d"], "e"), (["d"], "C")):                 # same-role reuse, any case
        code, out = run(ws, *again, "--mutators", *mutators, "--critic", critic)
        assert code != 0 and "pass 1" in out, (mutators, critic, out)
    code, out = run(ws, *again, "--mutators", "d", "f", "--critic", "e")
    assert code == 0, out
    meta = rc.load_round(ws, "R001")[1]
    assert (meta["pass"], meta["mutators_p2"], meta["critic_p2"]) == (2, ["d", "f"], "e")
    assert meta["opened_at_p2"] >= meta["opened_at"]
    brief = (rdir / "MUTATOR_BRIEF_d_p2.md").read_text(encoding="utf-8")
    for needle in ("research/ideas/R001_s/IDEAS_d_p2.md", "AROUND", "research/ideas/R001_s/CRITIQUE.md",
                   "research/ideas/R001_s/IDEAS_b.md", "3 mutants", "BUILD TARGETS"):
        assert needle in brief, needle
    crit = (rdir / "CRITIC_BRIEF_p2.md").read_text(encoding="utf-8")
    assert "research/ideas/R001_s/CRITIQUE_p2.md" in crit and "research/ideas/R001_s/IDEAS_d_p2.md" in crit
    code, out = run(ws, *again, "--mutators", "f", "--critic", "g")
    assert code != 0 and "2 passes" in out                                      # no third pass


def test_show_lists_rounds(tmp_path):
    ws = lab(tmp_path)
    run(ws, "open", "--slug", "s", "--question", "which cup?", "--mutators", "a", "--critic", "b")
    code, out = run(ws, "show")
    assert code == 0 and "R001" in out and "OPEN" in out and "which cup?" in out
    code, out = run(ws, "show", "--round", "R009")
    assert code != 0 and "R009" in out


def test_cp932_console_prints_non_ascii(tmp_path):
    ws = lab(tmp_path)
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    env["PYTHONIOENCODING"] = "cp932"  # strict cp932, as a Japanese Windows console
    q = "カップBもカップ? \U0001F375 \u2014 how?"
    code, out = run(ws, "open", "--slug", "s", "--question", q, "--mutators", "a", "--critic", "b", env=env)
    assert code == 0 and q in out, out
    code, out = run(ws, "show", env=env)
    assert code == 0 and q in out, out



# ---------------------------------------------------------------------------
# register
# ---------------------------------------------------------------------------

FIELDS = ("signal processing", "biology", "logistics")
FAMILIES = ("echo-gate", "shape-vote", "ant-trail", "mirror-test", "edge-ledger", "tea-weight")
OPERATORS = ("FLIP", "MERGE", "STEAL", "FLIP", "MERGE", "STEAL")
OBVIOUS = ["Template matching: compare the new cup's outline with one stored outline.",
           "It is what a vision course teaches first."]
FITS = "FITS THE IDEA: YES - it uses no learned model, so the idea allows it"
LAB_KILL = "DIRECTIVE: U-070"
LAW_KILL = "LAW: no free lunch theorem (Wolpert and Macready)"
HANDOVER = ["1. Entry 1 and Entry 2 checked against their papers; every other name is memory only.",
            "2. echo-gate is nearest to template matching; it keeps a decaying trace instead of one outline.",
            "3. mirror-test is closest to OBVIOUS; it compares the outline with itself, not a stored one."]


def put(path, text):
    path.write_bytes(text.encode("utf-8"))  # LF as written; write_text would give CRLF on Windows


def shelf_line(i, field=None, source="WORLD"):
    note = "U-070: directive number 70" if source == "USER" else "touches the question"
    return f"- Entry {i} | {field or FIELDS[i % 3]} | {source} | [MEMORY] | {note}"


def ideas_md(worker, shelf, obvious, mutants, handover=True, rid="R001"):
    out = [f"# IDEAS - {rid} - {worker}", "", "## SHELF", *shelf, "", "## OBVIOUS", *obvious, "", "## MUTANTS", ""]
    for i, m in enumerate(mutants, 1):
        out += [f"### M{i}: {m['family']}", f"- PARENT: {'; '.join(m['parent'])}", f"- OPERATOR: {m['operator']}",
                f"- CHANGE: bends {m['parent'][0]} on purpose",
                f"- MECHANISM: {m['family']} keeps a trace of each cup and compares traces",
                "- PREDICTS: tells cups apart from one example; costs one pass over the trace"]
        if m.get("around"):
            out.append(f"- AROUND: {m['around']}")
        out.append("")
    if handover:
        out += ["## Handover answers", *HANDOVER]
    return "\n".join(out) + "\n"


def critique_md(critic, entries, ranking, targets=(), rid="R001"):
    out = [f"# CRITIQUE - {rid} - {critic}", ""]
    for e in entries:
        out += [f"## M: {e['family']}", "- ASSUMES: a cup's outline is stable under light changes",
                "- KILLS: two different cups with the same outline"]
        if e.get("test"):
            out.append(f"- TEST: {e['test']}")
        out += [f"- TWIN: {e['twin']}", f"- BREAKS: {e.get('breaks', 'none')}", f"- VERDICT: {e['verdict']}"]
        if e.get("killed_by"):
            out.append(f"- KILLED BY: {e['killed_by']}")
        if e.get("needs"):
            out.append(f"- NEEDS: {e['needs']}")
        out.append("")
    out += ["## RANKING", *[f"{i}. {f}" for i, f in enumerate(ranking, 1)], "", "## HYBRIDS", "",
            "## BUILD TARGETS", *[f"{i}. {t}" for i, t in enumerate(targets, 1)]]
    return "\n".join(out) + "\n"


class RoundFixture:
    """An OPEN round R001 with valid worker files; each method breaks one thing and rewrites the files."""

    def __init__(self, tmp_path, mutators=("mut-a",), critic="crit-a", survivors=4, finished=None,
                 standalone=False, question="how does she tell cup B is a cup?"):
        if standalone:
            self.ws = tmp_path / "plain"
            self.ws.mkdir()
            put(self.ws / "README.md", "# Cup sorter\nTells cups apart.\n")
        else:
            self.ws = lab(tmp_path)
        self.mutators, self.title, self.kill = list(mutators), critic, LAW_KILL if standalone else LAB_KILL
        code, out = run(self.ws, "open", "--slug", "same-kind", "--question", question,
                        "--mutators", *mutators, "--critic", critic)
        assert code == 0, out
        self.rdir = rc.load_round(self.ws, "R001")[0]
        self.ideas = {}
        for k, w in enumerate(mutators):
            sources = ["WORLD"] * 12 if standalone else ["USER"] + ["WORLD"] * 11
            muts = [{"family": f if k == 0 else f"{f}-{k}", "operator": op,
                     "parent": [f"Entry {i}", f"Entry {i + 1}"] if op in ("MERGE", "STEAL") else [f"Entry {i}"]}
                    for i, (f, op) in enumerate(zip(FAMILIES, OPERATORS))]
            self.ideas[w] = {"shelf": [shelf_line(i, source=s) for i, s in enumerate(sources)],
                             "obvious": OBVIOUS + [FITS], "mutants": muts, "handover": True}
        self.set_survivors(survivors)
        for w in (finished if finished is not None else [*mutators, critic]):
            rc.mark_worker_finished(self.ws, w, "test")

    # -- rendering
    def first(self):
        return self.ideas[self.mutators[0]]

    def families(self):
        return [m["family"] for w in self.mutators for m in self.ideas[w]["mutants"]]

    def set_survivors(self, k):
        self.k = k
        self.entries = []
        for i, f in enumerate(self.families()):
            if i < k:
                self.entries.append({"family": f, "verdict": "NEEDS-TEST" if i == 1 else "SURVIVES",
                                     "test": "run it on 20 real cup photos",
                                     "twin": "Template matching - keeps a decaying trace, not one outline"})
            else:
                self.entries.append({"family": f, "verdict": "DEAD", "test": "run it on 20 real cup photos",
                                     "twin": "Template matching - votes over shapes", "killed_by": self.kill,
                                     "needs": "a store that keeps one trace per cup"})
        self.ranking = self.families()[:k]
        self.targets = [f"{f}: a store that keeps one trace per cup" for f in self.families()[k:]] if k < 3 else []
        self.write()

    def write(self):
        for w, d in self.ideas.items():
            put(self.rdir / f"IDEAS_{w}.md", ideas_md(w, **d))
        put(self.rdir / "CRITIQUE.md", critique_md(self.title, self.entries, self.ranking, self.targets))

    def entry(self, verdict):
        return next(e for e in self.entries if (e["verdict"] == "DEAD") == (verdict == "DEAD"))

    # -- breakers
    def shelf_drop_to(self, n):
        self.first()["shelf"] = self.first()["shelf"][:n]
        self.write()

    def shelf_single_field(self):
        self.first()["shelf"] = [ln.replace(f"| {f} |", "| biology |") for ln in self.first()["shelf"] for f in FIELDS
                                 if f"| {f} |" in ln]
        self.write()

    def shelf_all_world(self):
        self.first()["shelf"] = [ln.replace("| USER |", "| WORLD |") for ln in self.first()["shelf"]]
        self.write()

    def user_entry_cites(self, uid):
        self.first()["shelf"][0] = self.first()["shelf"][0].replace("U-070", uid)
        self.write()

    def mutants_drop_to(self, n):
        self.first()["mutants"] = self.first()["mutants"][:n]
        self.set_survivors(self.k)

    def operators_all(self, op):
        for m in self.first()["mutants"]:
            m["operator"] = op
        self.write()

    def parent_of(self, label, name):
        self.first()["mutants"][int(label[1:]) - 1]["parent"] = [name]
        self.write()

    def mutant_name(self, label, name):
        self.first()["mutants"][int(label[1:]) - 1]["family"] = name
        self.set_survivors(self.k)

    def mutant_named_like_obvious(self):
        self.mutant_name("M4", "template-matching")

    def drop_handover(self):
        self.first()["handover"] = False
        self.write()

    def drop_fits(self):
        self.first()["obvious"] = list(OBVIOUS)
        self.write()

    def fits(self, answer):
        self.first()["obvious"] = OBVIOUS + [f"FITS THE IDEA: {answer}"]
        self.write()

    def critique_drop(self, label):
        fam = self.first()["mutants"][int(label[1:]) - 1]["family"]
        self.entries = [e for e in self.entries if e["family"] != fam]
        self.ranking = [f for f in self.ranking if f != fam]
        self.write()

    def dead_without_killed_by(self):
        self.entry("DEAD")["killed_by"] = None
        self.write()

    def dead_without_needs(self):
        self.entry("DEAD")["needs"] = None
        self.write()

    def killed_by(self, text):
        self.entry("DEAD")["killed_by"] = text
        self.write()

    def survivor_breaks(self, text):
        self.entry("SURVIVES")["breaks"] = text
        self.write()

    def context_section(self, head, body):
        path = self.rdir / "CONTEXT.md"
        text = path.read_bytes().decode("utf-8")
        put(path, re.sub(rf"(## {head}\n).*?(\n## )", lambda m: m.group(1) + body + "\n" + m.group(2), text,
                         count=1, flags=re.S))

    def survivor_without_test(self):
        self.entry("SURVIVES")["test"] = None
        self.write()

    def twin_no_difference_but_survives(self):
        self.entry("SURVIVES")["twin"] = "Template matching - NO DIFFERENCE"
        self.write()

    def critic_is(self, name):
        self.title = name
        self.write()

    def drop_build_targets(self):
        self.targets = []
        self.write()

    def rewrite_ideas(self, fn):
        path = self.rdir / f"IDEAS_{self.mutators[0]}.md"
        put(path, fn(path.read_bytes().decode("utf-8")))

    def same_family_in_both(self, name):
        for w in self.mutators:
            self.ideas[w]["mutants"][0]["family"] = name
        self.set_survivors(self.k)

    def write_pass2(self, mutants=3, survivors=2, around=True, parent=None):
        meta = rc.load_round(self.ws, "R001")[1]
        worker, critic = meta["mutators_p2"][0], meta["critic_p2"]
        dead = [e for e in self.entries if e["verdict"] == "DEAD"]
        muts = [{"family": f"{d['family']}-around", "operator": OPERATORS[i], "parent": [parent or d["family"]],
                 "around": around if isinstance(around, str) else d["killed_by"] if around else None}
                for i, d in enumerate(dead[:mutants])]
        shelf = ["- Directive 70 wall | product | WALL | [CHECKED: CONTEXT.md] | U-070 killed four routes"]
        put(self.rdir / f"IDEAS_{worker}_p2.md", ideas_md(worker, shelf, OBVIOUS + [FITS], muts))
        entries = [dict(self.entry("SURVIVES" if i < survivors else "DEAD"), family=m["family"])
                   for i, m in enumerate(muts)]
        live = self.ranking + [m["family"] for m in muts[:survivors]]
        targets = ["edge-ledger: a store that keeps one trace per cup"] if len(live) < 3 else []
        put(self.rdir / "CRITIQUE_p2.md", critique_md(critic, entries, live, targets))
        for w in (worker, critic):
            rc.mark_worker_finished(self.ws, w, "test")


def good_round(tmp_path):
    return RoundFixture(tmp_path).ws


def test_register_good_round(tmp_path):
    ws = good_round(tmp_path)
    code, out = run(ws, "register", "--round", "R001")
    assert code == 0, out
    meta = rc.load_round(ws, "R001")[1]
    assert meta["status"] == "REGISTERED" and [s["rank"] for s in meta["survivors"]] == [1, 2, 3, 4]
    assert len(meta["dead"]) == 2 and meta["shortfall"] == 0
    assert rc.review_pending(ws) == []
    dec = (ws / "research" / "DECISIONS.md").read_bytes()
    assert b"R001" in dec and b"echo-gate" in dec and b"\r\n" not in dec


@pytest.mark.parametrize("break_it, needle", [
    (lambda f: f.shelf_drop_to(11), "at least 12"),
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
    (lambda f: f.survivor_without_test(), "no `- TEST:` line"),
    (lambda f: f.twin_no_difference_but_survives(), "RENAMED"),
    (lambda f: f.critic_is("mut-a"), "critic"),
    # spec section 12 (Amendment A)
    (lambda f: f.drop_fits(), "FITS THE IDEA"),
    (lambda f: f.fits("MAYBE - not sure"), "FITS THE IDEA"),
    (lambda f: f.killed_by("SWAP: a classifier"), "at least 15 characters"),
    (lambda f: f.killed_by("LAW: gravity"), "at least 15 characters"),
    (lambda f: f.killed_by('DEAD-END: "a phrase found nowhere"'), "a phrase found nowhere"),
    (lambda f: f.dead_without_needs(), "NEEDS"),
    (lambda f: f.shelf_all_world(), "PROJECT"),
    (lambda f: f.user_entry_cites("U-999"), "U-999"),
    # fix round 1: a citation is looked up in the section its kind names; strangeness kills nothing
    (lambda f: f.killed_by('INVARIANT: "none written (research/INVENTORY.md section 3)"'), "## INVARIANTS"),
    (lambda f: f.killed_by('DEAD-END: "This is fixed. You are looking"'), "## DEAD ENDS"),
    (lambda f: f.killed_by('DIRECTIVE: "how does she tell cup B"'), "## THE USER SAID"),
    (lambda f: f.killed_by("LAW: it is far too strange to work in practice"), "strangeness kills nothing"),
    (lambda f: f.killed_by("SWAP: something weird and unconventional here"), "strangeness kills nothing"),
    (lambda f: f.survivor_breaks("U-070: it uses a learned model"), "yet is SURVIVES"),
])
def test_register_refuses(tmp_path, break_it, needle):
    fx = RoundFixture(tmp_path)          # wraps good_round and exposes the mutators above
    break_it(fx)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and needle in out, out
    assert "[RA IDEAS] REFUSED:" in out and "Traceback" not in out
    assert rc.load_round(fx.ws, "R001")[1]["status"] == "OPEN"


def test_refusal_names_file_and_line(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.parent_of("M1", "Not On The Shelf")
    out = run(fx.ws, "register", "--round", "R001")[1]
    line = next(ln for ln in out.splitlines() if "Not On The Shelf" in ln)
    text = (fx.rdir / "IDEAS_mut-a.md").read_text(encoding="utf-8").split("\n")
    assert f"IDEAS_mut-a.md line {text.index('- PARENT: Not On The Shelf') + 1}:" in line


def test_register_loose_keys_bom_crlf(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.rewrite_ideas(lambda t: "\ufeff" + t.replace("- PARENT:", "**Parent** :").replace("\n", "\r\n"))
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


def test_register_more_loose_keys(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.rewrite_ideas(lambda t: t.replace("- OPERATOR:", "**OPERATOR:**").replace("- CHANGE:", "- change :")
                     .replace("## OBVIOUS", "## Obvious"))
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


def test_register_duplicate_family_names_both_files(tmp_path):
    fx = RoundFixture(tmp_path, mutators=("mut-a", "mut-b"))
    fx.same_family_in_both("echo-gate")
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "IDEAS_mut-a.md" in out and "IDEAS_mut-b.md" in out


def test_register_needs_worker_evidence(tmp_path):
    fx = RoundFixture(tmp_path, finished=())
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "mut-a" in out and "crit-a" in out


def test_register_refuses_stale_worker_evidence(tmp_path):
    fx = RoundFixture(tmp_path)
    sp = rc.state_file(fx.ws)
    state = json.loads(sp.read_text(encoding="utf-8"))
    for entry in state["lab"]["pending_reviews"].values():   # finished before the round opened, in the Z form
        entry["since"] = entry["last"] = "2020-01-01T00:00:00Z"
        for ev in entry["events"]:
            ev["t"] = "2020-01-01T00:00:00Z"
    sp.write_text(json.dumps(state), encoding="utf-8")
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "mut-a" in out and "crit-a" in out and "older" in out, out


def test_register_counts_a_returned_baton(tmp_path):
    fx = RoundFixture(tmp_path, finished=("mut-a",))
    reg_path = fx.ws / "research" / "context_snapshots" / "SNAPSHOT_REGISTRY.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))

    def reports(*rows):
        reg["subagent_reports"] = [{"subagent": "crit-a", "status": s, "returned_at": t} for s, t in rows]
        reg_path.write_text(json.dumps(reg), encoding="utf-8")

    now_utc = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")   # UTC form, the round's is local
    reports(("COMPLETED", "2020-01-01T00:00:00+00:00"), ("FAILED", now_utc))
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "crit-a" in out and "mut-a" not in out.split("REFUSED", 1)[1], out
    reports(("COMPLETED", now_utc))
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


def test_register_standalone_skips_records(tmp_path):
    fx = RoundFixture(tmp_path, standalone=True, finished=())
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out
    assert sum("standalone" in ln.lower() for ln in out.splitlines()) == 1
    assert not (fx.ws / "research" / "DECISIONS.md").exists()
    assert rc.load_round(fx.ws, "R001")[1]["status"] == "REGISTERED"


def test_register_records_obvious_dead_and_build_targets(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    fx.fits("NO - it needs a trained model, which the idea refuses")
    code, out = run(fx.ws, "register", "--round", "R001", "--accept-shortfall")
    assert code == 0, out
    meta = rc.load_round(fx.ws, "R001")[1]
    assert meta["obvious"] == [{"worker": "mut-a", "text": " ".join(OBVIOUS), "fits": False, "pass": 1}]
    assert meta["shortfall"] == 1 and len(meta["build_targets"]) == 4
    assert meta["dead"][0] == {"family": "ant-trail", "worker": "mut-a", "killed_by": "DIRECTIVE: U-070",
                               "needs": "a store that keeps one trace per cup", "pass": 1}
    assert meta["survivors"][1] == {"family": "shape-vote", "worker": "mut-a", "verdict": "NEEDS-TEST", "rank": 2,
                                    "pass": 1, "test": "run it on 20 real cup photos",
                                    "predicts": "tells cups apart from one example; costs one pass over the trace"}


def test_register_needs_build_targets_when_short(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    fx.drop_build_targets()
    code, out = run(fx.ws, "register", "--round", "R001", "--accept-shortfall")
    assert code != 0 and "BUILD TARGETS" in out, out


def test_second_pass(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "--again" in out
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-c", "--critic", "crit-b")[0] == 0
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-d", "--critic", "mut-a")[0] != 0
    fx.write_pass2(mutants=3, survivors=2, around=True)      # parents are dead mutants, each has AROUND
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out
    meta = rc.load_round(fx.ws, "R001")[1]
    assert len(meta["survivors"]) == 4 and {s["pass"] for s in meta["survivors"]} == {1, 2}
    assert rc.review_pending(fx.ws) == []


@pytest.mark.parametrize("kwargs, needle", [
    ({"around": False}, "AROUND"),
    ({"mutants": 2}, "3 mutants"),
    ({"parent": "Not A Dead One"}, "Not A Dead One"),
])
def test_second_pass_refusals(tmp_path, kwargs, needle):
    fx = RoundFixture(tmp_path, survivors=2)
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-c", "--critic", "crit-b")[0] == 0
    fx.write_pass2(**kwargs)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and needle in out, out


def test_all_dead_round_registers_with_shortfall(tmp_path):
    fx = RoundFixture(tmp_path, survivors=0)
    assert run(fx.ws, "register", "--round", "R001", "--accept-shortfall")[0] == 0
    meta = rc.load_round(fx.ws, "R001")[1]
    assert meta["survivors"] == [] and meta["shortfall"] == 3


def test_register_cp932_console_non_ascii(tmp_path):
    fx = RoundFixture(tmp_path)
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    env["PYTHONIOENCODING"] = "cp932"
    name = "茶碗の形 \U0001F375"
    fx.parent_of("M1", name)
    code, out = run(fx.ws, "register", "--round", "R001", env=env)
    assert code == 1 and name in out and "Traceback" not in out, out
    fx.first()["shelf"].append(f"- {name} | ceramics | WORLD | [MEMORY] | 形で見分ける")
    fx.write()
    code, out = run(fx.ws, "register", "--round", "R001", env=env)
    assert code == 0, out


def test_context_offers_project_and_user(tmp_path):
    ws = lab(tmp_path)
    assert rf.context_offers(ri.build_context(ws, "q?", "")) == (False, True)
    put(ws / "research" / "DIRECTIVES.md", rc.DIRECTIVES_HEADER + "\n")
    assert rf.context_offers(ri.build_context(ws, "q?", "")) == (False, False)
    inv = ws / "research" / "INVENTORY.md"
    put(inv, inv.read_text(encoding="utf-8").replace("<NOT BUILT / RUNS (date, command, result)>",
                                                     "RUNS (2026-12-01, run.py, 0.4)"))
    ctx = ri.build_context(ws, "q?", "")
    assert "- End-to-end path: not written" in ctx and rf.context_offers(ctx) == (True, False)
    plain = tmp_path / "plain"
    plain.mkdir()
    assert rf.context_offers(ri.build_context(plain, "q?", "")) == (False, False)


def test_kill_and_user_ids_are_looked_up_in_their_section(tmp_path):
    fx = RoundFixture(tmp_path, question="how does she tell cup B is a cup (see H042 and U-777)?")
    fx.killed_by("DEAD-END: H042")                              # H042 is only in the QUESTION
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "H042" in out and "## DEAD ENDS" in out, out
    fx.killed_by(LAB_KILL)
    fx.user_entry_cites("U-777")                                # U-777 is only in the QUESTION
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "U-777" in out and "## THE USER SAID" in out, out


@pytest.mark.parametrize("kill", ['INVARIANT: "No hardcoded domain data"', "INVARIANT: INV-001",
                                  'DIRECTIVE: "directive number 70"'])
def test_kill_citation_found_in_its_section(tmp_path, kill):
    fx = RoundFixture(tmp_path)
    fx.killed_by(kill)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


def test_empty_section_offers_nothing_to_cite(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.context_section("INVARIANTS", "none written (research/INVARIANTS.md)")
    for kill in ('INVARIANT: "none written (research/INVARIANTS.md)"', "INVARIANT: INV-001"):
        fx.killed_by(kill)
        code, out = run(fx.ws, "register", "--round", "R001")
        assert code != 0 and "nothing to cite" in out, out


def test_breaks_none_with_an_explanation_survives(tmp_path):
    fx = RoundFixture(tmp_path)
    fx.survivor_breaks("none - keeps INV-001")
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


def test_second_pass_around_names_a_dead_mutant_as_a_whole_word(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    fx.mutant_name("M6", "tea")                                 # a dead mutant
    assert run(fx.ws, "open", "--round", "R001", "--again", "--mutators", "mut-c", "--critic", "crit-b")[0] == 0
    fx.write_pass2(around="we steam instead")                   # "tea" only inside "steam"
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code != 0 and "AROUND" in out, out
    fx.write_pass2(around="gets past the kill of tea by keeping one trace per cup")
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out


# ---------------------------------------------------------------------------
# the gate: a hypothesis starts from a survivor or from the user's words
# ---------------------------------------------------------------------------

USER_IDEA = "things first with words; keep, split, merge"
SURVIVORS = FAMILIES[:4]                       # good_round: the first 4 mutants survive, in rank order


def gate(ws, *args):
    """ra_gate.py <command> --workspace ws <args>: (code, stdout, stderr). A new hypothesis serves N-01 (the core)."""
    if args[0] == "new-hypothesis" and "--serves" not in args:
        args = (*args, "--serves", "N-01")
    result = run_script(GATE, [args[0], "--workspace", str(ws), *args[1:]], env_for(ws.parent), ws.parent)
    if args[0] == "new-hypothesis" and "--id" in args and "--slug" in args:  # a report that can be advanced or concluded
        fill_plain_summary(ws, f"{args[args.index('--id') + 1].upper()}_{args[args.index('--slug') + 1].lower()}")
    return result


def fill_inventory(ws):
    put(ws / "research" / "INVENTORY.md", FILLED_INVENTORY.format(status="RUNS (2026-12-06, python run.py, replies)"))


def lab_brick_built(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    ws = lab(tmp_path)
    fill_inventory(ws)
    return ws


def registered_round(tmp_path, fits=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    fx = RoundFixture(tmp_path)
    if fits:
        fx.fits(fits)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out
    fill_inventory(fx.ws)
    return fx.ws


def open_round_only(ws):
    code, out = run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")
    assert code == 0, out


def mark_all_survivors_raced(ws):
    fams = [s["family"] for s in rc.load_round(ws, "R001")[1]["survivors"]]
    edit_state(ws, lambda d: d.setdefault("scoreboard", {}).update({"H000_old": {
        "approaches": {f: {"rounds": [{"score": 0.2}], "status": "PLATEAUED"} for f in fams},
        "lock": None, "cold_reviews": [], "grace": {}}}))


def report(ws, hyp="H001_x"):
    return (ws / "research" / "hypotheses" / hyp / "REPORT.md").read_text(encoding="utf-8")


def test_new_hypothesis_needs_a_source_on_a_lab(tmp_path):
    ws = lab_brick_built(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x")
    assert code != 0 and "--ideas" in err and "--user-idea" in err and "ra_ideas.py open" in err


def test_user_idea_is_a_door(tmp_path):
    ws = lab_brick_built(tmp_path)
    both = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA, "--ideas", "R001")
    assert both[0] != 0                                                   # one source, never both
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA)
    assert code == 0, err
    assert rc.read_state(ws)["idea_source"]["H001_x"]["user_idea"] == USER_IDEA
    assert USER_IDEA in (ws / "research" / "LAB_LOG.md").read_text(encoding="utf-8")
    assert gate(ws, "conclude", "--verdict", "FALSIFIED", "--issue", "the spike scored under the target",
                "--workflow", "raced one family on the real set", "--found", "this family cannot reach it")[0] == 0
    code, out, err = gate(ws, "new-hypothesis", "--id", "H002", "--slug", "y", "--user-idea", "ok")  # too short
    assert code != 0 and "--user-idea" in err
    assert not list((ws / "research" / "hypotheses").glob("H002_*"))


def test_ideas_prefills_the_sweep(tmp_path):
    ws = registered_round(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code == 0, err
    rep = report(ws)
    assert "<approach family A>" not in rep and "<approach family C>" not in rep and "**Idea round**: R001" in rep
    for label, fam in zip("ABCD", SURVIVORS):
        assert f"| {label} | {fam} | tells cups apart from one example" in rep, fam
    assert rep.count("| YES |") == 3 and rep.count("| LATER |") == 1
    assert "| base | OBVIOUS: Template matching: compare the new cup's outline" in rep and "| baseline |" in rep
    assert "Not doing" not in rep
    assert rc.read_state(ws)["idea_source"]["H001_x"] == {"round": "R001"}


def test_ideas_prefill_writes_not_doing_for_an_obvious_that_does_not_fit(tmp_path):
    ws = registered_round(tmp_path, fits="NO - it needs a trained model, which the idea refuses")
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code == 0, err
    rep = report(ws)
    assert "- **Not doing**: Template matching: compare the new cup's outline" in rep
    assert "| base |" not in rep and "OBVIOUS:" not in rep


def test_ideas_refused_when_open_or_used_up(tmp_path):
    ws = lab_brick_built(tmp_path)
    open_round_only(ws)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code != 0 and "OPEN" in err and "register" in err
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R009")[0] != 0  # no such round
    ws2 = registered_round(tmp_path / "b")
    mark_all_survivors_raced(ws2)
    code, out, err = gate(ws2, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code != 0 and "new round" in err
    assert not list((ws2 / "research" / "hypotheses").glob("H001_*"))


def test_fix_workspace_is_exempt(tmp_path):
    ws = tmp_path / "fixws"
    ws.mkdir()
    put(ws / "a.py", "x = 1\n")
    code, out, err = gate(ws, "map-context", "--files", "a.py")          # the /ra-workflow-map auto-init
    assert code == 0, err
    assert rc.read_state(ws)["workspace_kind"] == "fix"
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "bug")
    assert code == 0 and "--user-idea" not in err, err


def test_init_turns_a_fix_workspace_into_a_lab(tmp_path):
    ws = tmp_path / "fixws"
    ws.mkdir()
    put(ws / "a.py", "x = 1\n")
    assert gate(ws, "map-context", "--files", "a.py")[0] == 0
    assert gate(ws, "init")[0] == 0
    assert rc.read_state(ws)["workspace_kind"] == "lab"
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x")
    assert code != 0 and "--user-idea" in err
    assert gate(ws, "map-context", "--files", "a.py")[0] == 0           # nothing turns a lab back
    assert rc.read_state(ws)["workspace_kind"] == "lab"


def test_unmarked_workspace_with_filled_inventory_is_a_lab(tmp_path):
    (tmp_path / "blank").mkdir()
    blank = lab(tmp_path / "blank")
    filled = lab_brick_built(tmp_path / "filled")
    for ws in (blank, filled):
        edit_state(ws, lambda d: d.pop("workspace_kind", None))         # a state from before the mark
    assert gate(blank, "new-hypothesis", "--id", "H001", "--slug", "x")[0] == 0
    code, out, err = gate(filled, "new-hypothesis", "--id", "H001", "--slug", "x")
    assert code != 0 and "--user-idea" in err


def stage2_report_filled(ws, hyp="H001_x"):
    path = ws / "research" / "hypotheses" / hyp / "REPORT.md"
    text = re.sub(r"<(Empirical proof|Which part|The simplest|number that means|minimum gain|Exact equations)[^>]*>",
                  "written by the test", path.read_text(encoding="utf-8"))
    put(path, text)
    return path


def test_advance_refuses_when_a_survivor_row_was_deleted(tmp_path):
    ws = registered_round(tmp_path)
    put(ws / "research" / "WORKFLOW_MAP.md", "# Map\nfilled\n")
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] == 0
    assert rc.read_state(ws)["current_stage"] == "STAGE_2_HYPOTHESIS_FORMULATION"
    path = stage2_report_filled(ws)
    full = path.read_text(encoding="utf-8")
    put(path, "\n".join(ln for ln in full.split("\n") if "| ant-trail |" not in ln))
    code, out, err = gate(ws, "advance")
    assert code != 0 and "ant-trail" in err and "R001" in err, err
    put(path, full)
    code, out, err = gate(ws, "advance")                                # past the round check, on to the stop rule
    assert code != 0 and "ant-trail" not in err and "stop rule" in err, err


def test_stop_rule_defaults_if_never_works_to_next_survivor(tmp_path):
    ws = registered_round(tmp_path)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] == 0
    base = ["stop-rule", "--component", "c1", "--purpose", "tell a new cup from one example",
            "--success-criteria", "right on 18 of 20 real cup photos"]
    code, out, err = gate(ws, *base)
    assert code == 0, err
    assert rc.read_state(ws)["stop_rules"]["c1"]["if_never_works"] == "next survivor: shape-vote"
    plain = lab_brick_built(tmp_path / "plain")                          # not round-backed: still required
    assert gate(plain, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA)[0] == 0
    code, out, err = gate(plain, *base)
    assert code != 0 and "--if-never-works" in err


COLD_REVIEW = ("# Cold review of H001_x\n\nI read `ra_gate.py status --scoreboard`. echo-gate has three rounds and its "
               "best is 0.31; the last two rounds sit at 0.31 and 0.3, under the min-gain, so the FLAT lock is fair. "
               "The trace store it builds on decays too fast for cups seen once, and no change to the decay rate "
               "fixes that without the store remembering every cup, which is the thing the idea refuses to do. "
               "The next family on the sweep does not lean on a decaying trace, so it is the right next race. "
               "Nothing in the runs suggests a bench problem.\n\nVERDICT: SWITCH\n")


def plateau(ws, hyp="H001_x", **others):
    """echo-gate locked FLAT after three rounds on hyp's board; `others` are more approaches on that board."""
    def fn(d):
        d["current_stage"] = "STAGE_4_ADVERSARIAL_BREAK_TEST"
        d.setdefault("scoreboard", {})[hyp] = {
            "approaches": {"echo-gate": {"rounds": [{"score": 0.29}, {"score": 0.31}, {"score": 0.3}],
                                         "status": "PLATEAUED"}, **others},
            "lock": {"approach": "echo-gate", "rule": "FLAT", "reason": "FLAT: best of the last 3 under min-gain",
                     "since": "2020-01-01T00:00:00+00:00"},
            "cold_reviews": [], "grace": {}}
    edit_state(ws, fn)


def cold_review(ws, verdict="SWITCH", hyp="H001_x"):
    put(ws / "research" / "hypotheses" / hyp / "COLD_REVIEW_1.md", COLD_REVIEW.replace("SWITCH", verdict))
    return gate(ws, "cold-review", "--file", f"research/hypotheses/{hyp}/COLD_REVIEW_1.md", "--reviewer", "fresh-critic")


def test_cold_review_switch_defaults_to_next_survivor(tmp_path):
    ws = registered_round(tmp_path)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] == 0
    plateau(ws)
    code, out, err = cold_review(ws)
    assert code == 0, err
    sb = rc.read_state(ws)["scoreboard"]["H001_x"]
    assert sb["cold_reviews"][-1]["next_approach"] == "shape-vote" and "shape-vote" in out
    assert sb["approaches"]["echo-gate"]["status"] == "SWITCHED"


def test_next_survivor_is_one_rule_for_stop_rule_and_switch(tmp_path):
    ws = registered_round(tmp_path)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] == 0
    # shape-vote is on the board too (its ceiling is in, no round yet): it is being built, so the next is ant-trail.
    plateau(ws, **{"shape-vote": {"rounds": [], "status": "RACING",
                                  "ceiling": {"estimate": 0.9, "basis": "simulation on 20 photos"}}})
    assert gate(ws, "stop-rule", "--component", "c1", "--purpose", "tell a new cup from one example",
                "--success-criteria", "right on 18 of 20 real cup photos")[0] == 0
    assert rc.read_state(ws)["stop_rules"]["c1"]["if_never_works"] == "next survivor: ant-trail"
    code, out, err = cold_review(ws)
    assert code == 0, err
    assert rc.read_state(ws)["scoreboard"]["H001_x"]["cold_reviews"][-1]["next_approach"] == "ant-trail"


def test_switch_default_names_a_bad_survivor_family(tmp_path):
    ws = registered_round(tmp_path)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")[0] == 0
    rdir, meta = rc.load_round(ws, "R001")
    meta["survivors"][1]["family"] = "shape vote!"                          # hand-edited ROUND.json
    rc.save_round(rdir, meta)
    plateau(ws)
    code, out, err = cold_review(ws)
    assert code != 0 and "shape vote!" in err and "R001" in err and "None" not in err, err


# ---------------------------------------------------------------------------
# fix round 1: side doors around the rule
# ---------------------------------------------------------------------------

def test_hint_placeholder_is_not_the_users_words(tmp_path):
    ws = lab_brick_built(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", "<the user's exact words>")
    assert code != 0 and "placeholder" in err and "<the user's exact words>" in err, err
    assert not list((ws / "research" / "hypotheses").glob("H001_*"))
    what, why = WAIVERS["D-003"]                                         # the same hole in the --user-approved hints
    code, out, err = gate(ws, "decide", "--what", what, "--why", why, "--user-approved", "<what they said>")
    assert code != 0 and "placeholder" in err, err
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA)[0] == 0
    code, out, err = gate(ws, "new-hypothesis", "--id", "H002", "--slug", "y", "--user-idea", USER_IDEA,
                          "--user-approved", "<what they said>")              # parking needs real words
    assert code != 0 and rc.read_state(ws)["active_hypothesis"] == "H001_x"


@pytest.mark.parametrize("words, ok", [
    ("store it as Vec<u32> so it packs", True),
    ("wrap it in a <div> like the old page", True),
    ("<the user's exact words>", False),
    ("<what they said>", False),
    ("ok <the user's exact words> fine", False),
])
def test_user_words_keep_angle_brackets_but_not_hint_placeholders(tmp_path, words, ok):
    ws = lab_brick_built(tmp_path)
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", words)
    assert (code == 0) == ok, err
    assert ok or "placeholder" in err


# A user-words flag followed by a quoted `<...>` placeholder, as the scripts print it in hints.
_HINT_RE = re.compile(r'(?:--user-approved|--user-idea|--quote|manager-edit [^\n]*?--reason) \\?"(<[^<>"\\\n]+>)')


def test_every_user_words_hint_placeholder_is_refused_as_printed():
    import ra_gate as rg
    printed = {m for f in (ROOT / "scripts").glob("*.py") for m in _HINT_RE.findall(f.read_text(encoding="utf-8"))}
    assert printed and printed <= set(rc.USER_WORDS_HINTS), printed - set(rc.USER_WORDS_HINTS)
    for hint in rc.USER_WORDS_HINTS:
        assert rg.user_words_problem(hint, "--user-approved"), hint
        assert rg.user_words_problem(f"the user said {hint} yesterday", "--user-approved"), hint


def test_rerun_cannot_swap_the_round(tmp_path):
    ws = registered_round(tmp_path)
    nh = ["new-hypothesis", "--id", "H001", "--slug", "x"]
    assert gate(ws, *nh, "--ideas", "R001")[0] == 0
    code, out, err = gate(ws, *nh, "--user-idea", USER_IDEA)
    assert code != 0 and "R001" in err, err
    assert gate(ws, *nh, "--ideas", "R001")[0] == 0                          # the same source again changes nothing
    assert rc.read_state(ws)["idea_source"]["H001_x"] == {"round": "R001"}


def test_rerun_records_a_source_only_when_none_is_stored(tmp_path):
    ws = registered_round(tmp_path)
    edit_state(ws, lambda d: d.update(active_hypothesis="H001_old"))         # opened before rounds existed
    nh = ["new-hypothesis", "--id", "H001", "--slug", "old"]
    assert gate(ws, *nh, "--user-idea", USER_IDEA)[0] == 0
    stored = rc.read_state(ws)["idea_source"]["H001_old"]
    code, out, err = gate(ws, *nh, "--user-idea", "a different sentence the user never said")
    assert code != 0 and rc.read_state(ws)["idea_source"]["H001_old"] == stored
    assert gate(ws, *nh, "--ideas", "R001")[0] != 0


def test_rerun_without_a_source_flag_stays_allowed(tmp_path):
    ws = registered_round(tmp_path)
    nh = ["new-hypothesis", "--id", "H001", "--slug", "x"]
    assert gate(ws, *nh, "--ideas", "R001")[0] == 0
    before, rep = rc.read_state(ws), report(ws)
    code, out, err = gate(ws, *nh)
    assert code == 0, err
    after = rc.read_state(ws)
    assert (after["idea_source"], after["current_stage"], after["active_hypothesis"]) == (
        before["idea_source"], before["current_stage"], before["active_hypothesis"])
    assert report(ws) == rep


def test_ideas_refused_on_abandoned_or_all_dead_round(tmp_path):
    ws = lab_brick_built(tmp_path / "a")
    open_round_only(ws)
    assert run(ws, "close", "--round", "R001", "--reason", "question was wrong")[0] == 0
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code != 0 and "ABANDONED" in err and "new round" in err and "kill reasons" in err, err
    (tmp_path / "b").mkdir()
    fx = RoundFixture(tmp_path / "b", survivors=0)
    assert run(fx.ws, "register", "--round", "R001", "--accept-shortfall")[0] == 0
    fill_inventory(fx.ws)
    code, out, err = gate(fx.ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--ideas", "R001")
    assert code != 0 and "new round" in err and "kill reasons" in err, err
    assert not list((fx.ws / "research" / "hypotheses").glob("H001_*"))


def test_hints_show_a_source_on_a_lab(tmp_path):
    ws = lab_brick_built(tmp_path)
    put(ws / "research" / "WORKFLOW_MAP.md", "# Map\nfilled\n")
    edit_state(ws, lambda d: d.update(current_stage="STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING"))
    code, out, err = gate(ws, "advance")                                     # Stage 1 passes, no hypothesis yet
    assert code == 0 and "NEXT STEP" in out and "--ideas <R00n>" in out, out + err
    nxt = next(ln for ln in gate(ws, "board")[1].splitlines() if ln.startswith("NEXT DECISION"))
    assert "--ideas <R00n>" in nxt and "--user-idea" in nxt, nxt
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA)[0] == 0
    plateau(ws)
    code, out, err = cold_review(ws, "BRICK-FIRST")
    assert code == 0 and "--ideas <R00n>" in out, out + err
    fix = tmp_path / "fixws"                                                 # a fix workspace: no source shown
    fix.mkdir()
    put(fix / "a.py", "x = 1\n")
    assert gate(fix, "map-context", "--files", "a.py")[0] == 0
    nxt = next(ln for ln in gate(fix, "board")[1].splitlines() if ln.startswith("NEXT DECISION"))
    assert "new-hypothesis" in nxt and "--ideas" not in nxt, nxt


def test_board_notes_a_user_idea_hypothesis(tmp_path):
    ws = lab_brick_built(tmp_path)
    assert gate(ws, "new-hypothesis", "--id", "H001", "--slug", "x", "--user-idea", USER_IDEA)[0] == 0
    out = gate(ws, "board")[1]
    assert "H001_x came from the user's words; no idea round ran" in out, out


def test_board_caps_round_lines_newest_first(tmp_path):
    ws = lab_brick_built(tmp_path)
    for i in range(1, 8):
        d = rc.ideas_root(ws) / f"R{i:03d}_r{i}"
        d.mkdir(parents=True)
        rc.save_round(d, {"id": f"R{i:03d}", "status": "REGISTERED", "question": f"question {i}?", "shortfall": 0,
                          "survivors": [{"family": f"fam-{i}", "rank": 1}]})
    out = gate(ws, "board")[1]
    assert re.findall(r"^IDEAS (R\d{3}) :", out, re.M) == ["R007", "R006", "R005", "R004", "R003"], out
    assert "... and 2 more (ra_ideas.py show)" in out


def test_board_and_resume_show_rounds(tmp_path):
    ws = registered_round(tmp_path)
    edit_state(ws, lambda d: d.update(active_hypothesis="H001_old",                 # opened before rounds existed
                                      current_stage="STAGE_2_HYPOTHESIS_FORMULATION"))
    code, out, err = gate(ws, "resume")
    assert code == 0, err
    assert 'IDEAS R001 : "how does she tell cup B is a cup?" | 0 used, 4 left' in out
    assert "no idea round (ra_ideas.py open" in out
    code, out, err = gate(ws, "board", "--summary")
    assert code == 0 and "H001_old has no idea round" in out, out
    mark_all_survivors_raced(ws)
    open_round_only(ws)                                                         # R002, OPEN
    out = gate(ws, "board")[1]
    assert "IDEAS R001" not in out and "IDEAS R002" in out and "OPEN since" in out
    assert "R002 OPEN" in gate(ws, "board", "--summary")[1]


def test_board_shows_a_short_round(tmp_path):
    fx = RoundFixture(tmp_path, survivors=2)
    assert run(fx.ws, "register", "--round", "R001", "--accept-shortfall")[0] == 0
    assert "2 left | SHORT by 1" in gate(fx.ws, "board")[1]


def test_delete_door_refuses_ideas_folder(tmp_path):
    ws = registered_round(tmp_path)
    rdir = rc.load_round(ws, "R001")[0]
    rel = rdir.relative_to(ws).as_posix()
    ans = ws / "research" / "answers" / "before-delete_1.md"
    ans.parent.mkdir(parents=True, exist_ok=True)
    put(ans, "".join(f"{n}. Checked with ls: {rel} is the round I mean to drop, nothing reads it now.\n"
                     for n in range(1, 5)))
    code, out, err = gate(ws, "remove", "--path", rel, "--answers", str(ans))
    assert code != 0 and "protected record" in err, err
    assert (rdir / "ROUND.json").is_file()


def test_koia_shape_blank_sweep_cannot_be_opened(tmp_path):
    # koia-lab: a state from before the mark, INVENTORY filled, and H-reports opened with the blank sweep row.
    ws = lab_brick_built(tmp_path)
    edit_state(ws, lambda d: d.pop("workspace_kind", None))
    code, out, err = gate(ws, "new-hypothesis", "--id", "H001", "--slug", "same-kind")
    assert code != 0 and "--ideas" in err and "--user-idea" in err
    assert not list((ws / "research" / "hypotheses").glob("H001_*"))
    assert not list((ws / "research" / "sandbox").glob("H001_*"))
    assert rc.read_state(ws).get("active_hypothesis") is None


# ---------------------------------------------------------------------------
# Task 5: round workers pass the review-pending block (hook and fork), fork --ideas, return-baton
# ---------------------------------------------------------------------------

import ra_hooks  # noqa: E402

HOOKS = ROOT / "scripts" / "ra_hooks.py"
HARNESS = ROOT / "scripts" / "ra_context_harness.py"


def lab_with_open_round(tmp_path, mutators=("mut-a",), critic="crit-a"):
    ws = lab(tmp_path)
    code, out = run(ws, "open", "--slug", "same-kind", "--question", "how does she tell cup B is a cup?",
                    "--mutators", *mutators, "--critic", critic)
    assert code == 0, out
    return ws


def pre_tool_agent(ws, description):
    """The hook's PreToolUse exit code for a native Agent dispatch from the manager seat (2 = blocked)."""
    payload = {"cwd": str(ws), "tool_name": "Agent", "session_id": "s1",
               "tool_input": {"description": description, "prompt": "Read the brief and do what it says."}}
    env = {k: v for k, v in env_for(ws.parent).items() if k != "CLAUDE_PROJECT_DIR"}
    p = subprocess.run([sys.executable, "-I", str(HOOKS), "pre-tool"], input=json.dumps(payload).encode(),
                       capture_output=True, env=env, cwd=str(ws), timeout=120)
    return p.returncode


def harness(ws, *args):
    """ra_context_harness.py <command> <args> --workspace ws: (code, stdout, stderr)."""
    return run_script(HARNESS, [*args, "--workspace", str(ws)], env_for(ws.parent), ws.parent)


def registry(ws):
    return json.loads((ws / "research" / "context_snapshots" / "SNAPSHOT_REGISTRY.json").read_text(encoding="utf-8"))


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


def test_hook_survives_a_broken_round_record(tmp_path):
    ws = lab_with_open_round(tmp_path)
    rc.mark_worker_finished(ws, "mut-a", "test")
    put(rc.load_round(ws, "R001")[0] / "ROUND.json", "{not json")
    assert pre_tool_agent(ws, description="mut-b") == 2          # no round can be read: the normal rule
    assert "mut-a" in ra_hooks.pending_line(ws)


def test_status_line_names_the_round_not_a_review(tmp_path):
    ws = lab_with_open_round(tmp_path)
    rc.mark_worker_finished(ws, "mut-a", "test")
    line = ra_hooks.pending_line(ws)
    assert "R001" in line and "ra_ideas.py register" in line and "mut-a" in line, line
    assert "review before anything else" not in line, line
    rc.mark_worker_finished(ws, "someone-else", "test")
    line = ra_hooks.pending_line(ws)
    review = next(ln for ln in line.splitlines() if "review before anything else" in ln)
    assert "someone-else" in review and "mut-a" not in review, line
    run(ws, "close", "--round", "R001", "--reason", "wrong question")
    line = ra_hooks.pending_line(ws)
    assert "R001" not in line and "mut-a" in line and "someone-else" in line, line


def test_fork_ideas_needs_no_snapshot_and_checks_the_name(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a",), critic="crit-a")
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "mut-a", "--task", "mutate")
    assert code == 0, err
    assert "MUTATOR_BRIEF_mut-a.md" in out and "CONTEXT.md" in out
    assert harness(ws, "fork", "--ideas", "R001", "--subagent", "stranger", "--task", "x")[0] != 0
    # what the worker gets: its brief and CONTEXT.md by path; no snapshot, no manager notes, no --task text
    packet = (ws / "research" / "context_snapshots" / "forks" / "FORK_mut-a.md").read_text(encoding="utf-8")
    rdir = rc.load_round(ws, "R001")[0].relative_to(ws).as_posix()
    assert f"{rdir}/MUTATOR_BRIEF_mut-a.md" in packet and f"{rdir}/CONTEXT.md" in packet
    assert f"{rdir}/IDEAS_mut-a.md" in packet
    for absent in ("shared context", "Lab Context", "Worker handover", "mutate"):
        assert absent not in packet, absent
    fork = registry(ws)["outstanding_forks"]["mut-a"]
    assert fork["snapshots"] == [] and fork["ideas"]["round"] == "R001" and fork["ideas"]["role"] == "mutator"


def test_fork_ideas_refusals(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a",), critic="crit-a")
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "stranger")
    assert code == 1 and "stranger" in err and "mut-a" in err and "crit-a" in err, err
    code, out, err = harness(ws, "fork", "--ideas", "R009", "--subagent", "mut-a")
    assert code == 1 and "R009" in err, err
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "mut-a", "--snapshots", "base")
    assert code == 1 and "--snapshots" in err, err
    code, out, err = harness(ws, "fork", "--subagent", "Subagent_A", "--task", "x")    # plain fork: snapshot still needed
    assert code == 2 and "--snapshots" in err, err
    assert registry(ws)["outstanding_forks"] == {}
    run(ws, "close", "--round", "R001", "--reason", "wrong question")
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "mut-a")
    assert code == 1 and "ABANDONED" in err, err


def test_fork_review_block_exempts_round_workers_only(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a", "mut-b"), critic="crit-a")
    rc.mark_worker_finished(ws, "mut-a", "test")
    assert harness(ws, "fork", "--ideas", "R001", "--subagent", "mut-b")[0] == 0
    assert harness(ws, "return-baton", "--subagent", "mut-b", "--status", "FAILED", "--summary", "stopped early")[0] == 0
    rc.mark_worker_finished(ws, "someone-else", "test")
    code, out, err = harness(ws, "fork", "--ideas", "R001", "--subagent", "crit-a")
    assert code == 2 and "someone-else" in err and "mut-a" not in err, err


def test_open_prints_a_dispatch_line_that_runs(tmp_path):
    ws = lab(tmp_path)
    code, out = run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "mut-a", "--critic", "crit-a")
    line = re.search(r"ra_context_harness\.py (fork [^\n]*--subagent mut-a)", out).group(1)
    code, out, err = run_script(HARNESS, line.split(), env_for(tmp_path), ws)      # as printed, from the workspace
    assert code == 0, out + err


def test_return_baton_checks_idea_handover(tmp_path):
    fx = RoundFixture(tmp_path, finished=())
    fx.drop_handover()                                            # mut-a's IDEAS file has no `## Handover answers`
    assert harness(fx.ws, "fork", "--ideas", "R001", "--subagent", "mut-a")[0] == 0
    back = ("return-baton", "--subagent", "mut-a", "--status", "COMPLETED")
    code, out, err = harness(fx.ws, *back)
    assert code == 1 and "Handover answers" in err and "Idea handover" in err and "Worker handover" not in err, err
    assert "IDEAS_mut-a.md" in err and "mut-a" in registry(fx.ws)["outstanding_forks"]
    code, out, err = harness(fx.ws, *back, "--report-file", "research/context_snapshots/reports/REPORT_mut-a.md")
    assert code == 1 and "IDEAS_mut-a.md" in err, err             # the report is the IDEAS file, nothing else
    fx.first()["handover"] = True
    fx.write()
    code, out, err = harness(fx.ws, *back)
    assert code == 0, out + err
    assert "REVIEW MEETING" not in out and "ra_ideas.py register" in out
    # the critic: its critique file must exist, nothing more (CRITIQUE.md has no handover section)
    assert harness(fx.ws, "fork", "--ideas", "R001", "--subagent", "crit-a")[0] == 0
    (fx.rdir / "CRITIQUE.md").unlink()
    code, out, err = harness(fx.ws, "return-baton", "--subagent", "crit-a", "--summary", "all six attacked")
    assert code == 1 and "CRITIQUE.md" in err, err               # a summary does not stand in for the file
    fx.write()
    code, out, err = harness(fx.ws, "return-baton", "--subagent", "crit-a")
    assert code == 0, out + err


def test_round_through_fork_and_baton_registers_without_hooks(tmp_path):
    fx = RoundFixture(tmp_path, mutators=("mut-a", "mut-b"), finished=())
    names = {"mut-a": "IDEAS_mut-a.md", "mut-b": "IDEAS_mut-b.md", "crit-a": "CRITIQUE.md"}
    written = {w: (fx.rdir / f).read_bytes() for w, f in names.items()}
    for f in names.values():
        (fx.rdir / f).unlink()                                    # nothing is written before its worker runs
    for w, f in names.items():
        task = ("--task", "attack every mutant") if w == "crit-a" else ()   # mutators: the line open prints
        code, out, err = harness(fx.ws, "fork", "--ideas", "R001", "--subagent", w, *task)
        assert code == 0, out + err
        (fx.rdir / f).write_bytes(written[w])                     # the worker writes its file
        rel = (fx.rdir / f).relative_to(fx.ws).as_posix()
        code, out, err = harness(fx.ws, "return-baton", "--subagent", w, "--status", "COMPLETED", "--report-file", rel)
        assert code == 0, out + err
    assert sorted(rc.review_pending(fx.ws)) == sorted(names)
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out
    assert rc.load_round(fx.ws, "R001")[1]["status"] == "REGISTERED" and rc.review_pending(fx.ws) == []
    reg = registry(fx.ws)
    assert reg["active_baton"] == "MAIN_ORCHESTRATOR" and reg["outstanding_forks"] == {}


# ---------------------------------------------------------------------------
# Task 5 concern fix: a finished round worker owes no review meeting; `review` keeps its entry for `register`
# ---------------------------------------------------------------------------

from test_moments import REVIEW_ANSWERS, REVIEW_BODY  # noqa: E402
from test_moments import board as score_board  # noqa: E402


def hook_event(ws, event, payload):
    """additionalContext a hook event emits from the manager seat ("" when it emits nothing)."""
    env = {k: v for k, v in env_for(ws.parent).items() if k != "CLAUDE_PROJECT_DIR"}
    p = subprocess.run([sys.executable, "-I", str(HOOKS), event], input=json.dumps({"cwd": str(ws), "session_id": "s1",
                       **payload}).encode(), capture_output=True, env=env, cwd=str(ws), timeout=120)
    assert p.returncode == 0, p.stderr
    out = p.stdout.decode("utf-8").strip()
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def agent_finished(ws, worker):
    return hook_event(ws, "post-tool", {"tool_name": "Agent", "tool_input": {"description": worker, "prompt": "go"},
                                        "tool_response": {"status": "completed", "content": [
                                            {"type": "text", "text": f"Wrote the file for {worker}."}]}})


def notified(ws, worker):
    note = (f"<task-notification><task-id>a1b2c3d4e5f6a7b8c</task-id><status>completed</status>"
            f"<summary>Agent \"{worker}\" completed</summary><result>Wrote the file.</result></task-notification>")
    return hook_event(ws, "prompt", {"prompt": note})


def owes_no_meeting(text, worker):
    return ("R001" in text and "ra_ideas.py register" in text and "review --file" not in text
            and f"Handover answers ({worker})" not in text and "Worker handover" not in text
            and "NOT REVIEWED" not in text)


def test_hook_tells_a_finished_round_worker_apart(tmp_path):
    ws = lab_with_open_round(tmp_path, mutators=("mut-a", "mut-b"), critic="crit-a")
    text = agent_finished(ws, "mut-a")                        # PostToolUse: a foreground Agent result
    assert owes_no_meeting(text, "mut-a"), text
    text = notified(ws, "mut-b")                              # UserPromptSubmit: a background run's notification
    assert owes_no_meeting(text, "mut-b"), text
    text = hook_event(ws, "prompt", {"prompt": "next?"})      # the per-prompt summary
    assert owes_no_meeting(text, "mut-a") and "mut-a" in text, text
    assert sorted(rc.review_pending(ws)) == ["mut-a", "mut-b"]   # still pending: the round's evidence
    # an outsider still owes a meeting; the round workers stay out of its handover questions
    text = agent_finished(ws, "someone-else")
    assert "Worker someone-else finished" in text and "review --file" in text and "ra_ideas.py register" in text, text
    assert "Handover answers (mut-a)" not in text and "`mut-a`'s report" not in text, text


def test_board_does_not_ask_to_review_round_workers(tmp_path):
    ws = lab_with_open_round(tmp_path)
    rc.mark_worker_finished(ws, "mut-a", "test")
    full, summary = rc.render_board(ws, "full"), rc.render_board(ws, "summary")
    assert "NOT REVIEWED" not in full + summary and "Review worker" not in full + summary, full + summary
    assert "nothing waiting for review" in full and "R001" in full and "mut-a" in full, full
    assert "mut-a" in summary and "ra_ideas.py register" in summary, summary


def write_review(ws, body):
    f = ws / "research" / "reviews" / "REVIEW_1.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    put(f, body)
    return gate(ws, "review", "--file", "research/reviews/REVIEW_1.md")


def test_review_keeps_a_round_workers_entry(tmp_path):
    ws = lab_with_open_round(tmp_path)
    score_board(ws)
    rc.mark_worker_finished(ws, "mut-a", "test")
    rc.mark_worker_finished(ws, "someone-else", "test", handover=True)
    code, out, err = write_review(ws, REVIEW_BODY + "Reviewed someone-else's report.\n" + REVIEW_ANSWERS)
    assert code == 0, out + err
    assert rc.review_pending(ws) == ["mut-a"] and "ra_ideas.py register" in out
    assert rc.lab_reviews(ws)[-1]["workers"] == ["someone-else"]


def test_review_of_only_round_workers_is_refused(tmp_path):
    ws = lab_with_open_round(tmp_path)
    rc.mark_worker_finished(ws, "mut-a", "test")               # no scores yet: mut-a is all there is to name
    code, out, err = write_review(ws, REVIEW_BODY.replace("pin_distance", "mut-a") + REVIEW_ANSWERS)
    assert code != 0 and "ra_ideas.py register --workspace . --round R001" in err, err
    assert "Handover answers (mut-a)" not in err and rc.review_pending(ws) == ["mut-a"]


def test_register_after_an_unrelated_review_mid_round(tmp_path):
    fx = RoundFixture(tmp_path)                                   # mut-a and crit-a finished (hook-style records)
    score_board(fx.ws)
    rc.mark_worker_finished(fx.ws, "someone-else", "test", handover=True)
    code, out, err = write_review(fx.ws, REVIEW_BODY + "Reviewed someone-else's report.\n" + REVIEW_ANSWERS)
    assert code == 0, out + err
    code, out = run(fx.ws, "register", "--round", "R001")
    assert code == 0, out
    assert rc.review_pending(fx.ws) == []


def test_close_returns_round_workers_to_the_review_rule(tmp_path):
    ws = lab_with_open_round(tmp_path)
    score_board(ws)
    rc.mark_worker_finished(ws, "mut-a", "test", handover=True)
    assert run(ws, "close", "--round", "R001", "--reason", "wrong question")[0] == 0
    assert "Worker mut-a finished" in ra_hooks.review_call(ws, None)
    assert "NOT REVIEWED - mut-a" in rc.render_board(ws, "full")
    code, out, err = write_review(ws, REVIEW_BODY + REVIEW_ANSWERS)
    assert code == 0, out + err
    assert rc.review_pending(ws) == [] and rc.lab_reviews(ws)[-1]["workers"] == ["mut-a"]


# ---------------------------------------------------------------------------
# attack: one critic on one thing that exists; the two skills and the docs
# ---------------------------------------------------------------------------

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
    # on a lab the critic owes a review meeting, so the answers go there
    assert "research/reviews/REVIEW_<n>.md" in out and "ra_gate.py review" in out and "## Manager answers" not in out


def test_attack_brief_shape_standalone(tmp_path):
    ws = tmp_path / "plain"
    (ws / "docs").mkdir(parents=True)
    put(ws / "README.md", "# Curtain shop\nPattern design.\n")
    put(ws / "docs" / "drape.md", "# Drape plan\nHang every curtain from one rail.\n")
    code, out = run(ws, "attack", "--target", "docs/drape.md", "--slug", "drape", "--critic", "crit-y")
    assert code == 0, out
    assert sorted(p.name for p in (ws / "research").iterdir()) == ["ideas"]
    ideas = ws / "research" / "ideas"
    assert "Curtain shop" in (ideas / "CONTEXT_drape.md").read_text(encoding="utf-8")
    brief = (ideas / "CRITIC_BRIEF_drape.md").read_text(encoding="utf-8")
    for needle in ("`docs/drape.md`", "research/ideas/CONTEXT_drape.md", "research/ideas/CRITIQUE_drape.md",
                   "# CRITIQUE - drape - crit-y", "You are **crit-y**", "- NEEDS:", "## BUILD TARGETS", "SWAP",
                   "The idea is fixed", "One entry per claim",
                   f'attack --workspace "{ws.resolve().as_posix()}" --check research/ideas/CRITIQUE_drape.md'):
        assert needle in brief, needle
    for absent in ("## RANKING", "## HYBRIDS", "{{"):
        assert absent not in brief, absent
    assert "mutator" not in brief.lower()
    for f in ideas.iterdir():
        assert b"\r\n" not in f.read_bytes(), f.name
    assert "research/ideas/CRITIQUE_drape.md" in out and "--check" in out and "crit-y" in out
    assert "## Manager answers" in out and "REVIEW_" not in out                  # standalone: answers in the critique
    # the brief's check line runs from any working directory
    cmd = next(ln for ln in brief.splitlines() if ln.startswith('python "') and "--check" in ln)
    put(ideas / "CRITIQUE_drape.md", critique_md("crit-y", [ATTACK_HOLDS, {**ATTACK_DEAD, "killed_by": LAW_KILL}], [],
                                                 ["forever: an eviction rule"], rid="drape"))
    p = subprocess.run([sys.executable, *shlex.split(cmd)[1:]], cwd=tmp_path, capture_output=True, timeout=120,
                       env={**os.environ, "PYTHONUTF8": "1"})
    assert p.returncode == 0 and "## Manager answers" in p.stdout.decode("utf-8"), p.stdout + p.stderr
    # the round's own critic brief carries none of the attack's text
    assert run(ws, "open", "--slug", "s", "--question", "q?", "--mutators", "a", "--critic", "b")[0] == 0
    assert "One entry per claim" not in (rc.load_round(ws, "R001")[0] / "CRITIC_BRIEF.md").read_text(encoding="utf-8")


def test_attack_refusals(tmp_path):
    ws = lab(tmp_path)
    put(ws / "PLAN.md", "x\n")
    put(tmp_path / "outside.md", "x\n")
    base = ["attack", "--slug", "p", "--critic", "crit-x"]
    for bad in ("NOPE.md", str(tmp_path / "outside.md"), "research"):           # missing, outside, a folder
        code, out = run(ws, *base, "--target", bad)
        assert code != 0 and "[RA IDEAS] REFUSED" in out, bad
    assert run(ws, "attack", "--target", "PLAN.md", "--slug", "bad slug", "--critic", "c")[0] != 0
    assert run(ws, "attack", "--target", "PLAN.md", "--slug", "p", "--critic", "a/b")[0] != 0
    assert run(ws, "attack", "--target", "PLAN.md", "--slug", "p")[0] != 0        # no critic named
    assert run(ws, *base, "--target", "PLAN.md")[0] == 0
    assert run(ws, *base, "--target", "PLAN.md")[0] == 0                         # no critique yet: brief rewritten
    put(ws / "research" / "ideas" / "CRITIQUE_p.md", "# CRITIQUE - p - crit-x\n")
    code, out = run(ws, *base, "--target", "PLAN.md")
    assert code != 0 and "CRITIQUE_p.md" in out                                   # a written critique is kept


ATTACK_HOLDS = {"family": "hit-rate", "test": "replay one day of real requests", "twin": "an LRU cache - keeps all",
                "verdict": "SURVIVES"}
ATTACK_DEAD = {"family": "forever", "test": "a soak run until the disk fills", "verdict": "DEAD",
               "twin": "a write-only log - a cache is read back", "killed_by": LAB_KILL,
               "needs": "an eviction rule that keeps the hot set"}


def test_attack_check_holds_the_critique_to_the_kill_rules(tmp_path):
    ws = lab(tmp_path)
    put(ws / "PLAN.md", "We will cache everything forever.\n")
    assert run(ws, "attack", "--target", "PLAN.md", "--slug", "cache-plan", "--critic", "crit-x")[0] == 0
    crit = ws / "research" / "ideas" / "CRITIQUE_cache-plan.md"

    def check(entries, targets=("forever: an eviction rule",)):
        put(crit, critique_md("crit-x", entries, [], targets, rid="cache-plan"))
        return run(ws, "attack", "--check", "research/ideas/CRITIQUE_cache-plan.md")

    code, out = check([ATTACK_HOLDS, ATTACK_DEAD])
    assert code == 0, out
    assert "review meeting" in out and "## Manager answers" not in out             # a lab answers in the review
    for broken, needle in (({"killed_by": "too unusual"}, "does not cite anything"),
                           ({"killed_by": "DIRECTIVE: U-999"}, "U-999"),
                           ({"needs": ""}, "NEEDS")):
        code, out = check([ATTACK_HOLDS, {**ATTACK_DEAD, **broken}])
        assert code != 0 and "CRITIQUE_cache-plan.md line" in out and needle in out, (broken, out)
    code, out = check([ATTACK_HOLDS, ATTACK_DEAD], targets=())
    assert code != 0 and "BUILD TARGETS" in out                                   # a NEEDS with no build target
    code, out = check([{**ATTACK_HOLDS, "test": ""}, {**ATTACK_DEAD, "killed_by": "SWAP: a plain LRU cache with a TTL",
                                                      "needs": ""}], targets=())
    assert code != 0 and "TEST" in out and "SWAP" not in out                      # a survivor still carries its test
    assert run(ws, "attack", "--check", "research/ideas/CRITIQUE_none.md")[0] != 0
    assert rc.list_rounds(ws) == []


def lf_as_stored(path):
    """No CRLF where git keeps the file: a tracked file's index copy (core.autocrlf may make the checkout CRLF),
    else the bytes on disk."""
    try:
        eol = subprocess.run(["git", "ls-files", "--eol", "--", path.name], cwd=path.parent, capture_output=True,
                             text=True, timeout=60).stdout.split()
    except (OSError, subprocess.SubprocessError):
        eol = []
    return eol[0] in ("i/lf", "i/none") if eol else b"\r\n" not in path.read_bytes()


def test_new_skills_are_installed_and_documented(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))  # install.py sits at the repo root; restored after the test
    import install
    assert "ra-brainstorm" in install.ALL_SKILLS and "ra-critical-thinking" in install.ALL_SKILLS
    for name in ("ra-brainstorm", "ra-critical-thinking"):
        skill = ROOT / "skills" / name / "SKILL.md"
        assert skill.read_text(encoding="utf-8").startswith("---\nname: " + name + "\n")
        for f in (skill, ROOT / "skills" / name / "agents" / "openai.yaml"):
            assert lf_as_stored(f), f
        for doc in ("SKILL.md", "README.md", "skills/ra-ask/SKILL.md"):
            assert name in (ROOT / doc).read_text(encoding="utf-8")
    brain = (ROOT / "skills" / "ra-brainstorm" / "SKILL.md").read_text(encoding="utf-8")
    for op in ("FLIP", "MERGE", "REMOVE", "STEAL", "EXTREME"):
        assert op in brain


def test_plugin_manifest_lists_every_skill_folder():
    listed = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["skills"]
    subs = sorted(f"./skills/{p.parent.name}" for p in (ROOT / "skills").glob("*/SKILL.md")
                  if p.parent.name != "research-anything")
    assert listed[0] == "./skills/research-anything"  # the main skill, through its mirror, as it always was
    assert sorted(listed[1:]) == subs

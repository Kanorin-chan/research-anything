"""v1.7 lock holes: every lock in a live lab run (2026-12-04..06) was walked around, not broken.

One section per hole. The fixtures are the run's own commands and decisions, trimmed.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402

GATE = ROOT / "scripts" / "ra_gate.py"
ENGINE = ROOT / "scripts" / "ra_log_engine.py"
HOOKS = ROOT / "scripts" / "ra_hooks.py"
HARNESS_VARS = ("OPENCODE", "OPENCODE_SESSION_ID", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_ENTRYPOINT",
                "CODEX_HOME", "CODEX_SANDBOX", "CODEX_SESSION_ID", "ANTIGRAVITY_CLI", "GEMINI_CLI", "XDG_DATA_HOME",
                "CLAUDE_PROJECT_DIR", "CLAUDE_CONFIG_DIR", "RA_WORKER")
USER_WORDS = "ok park that one and start the new one"
FILLED_INVENTORY = (
    "# Inventory\n## 0. What the Idea Needs\n| ID | Need | Kind | Core | State | Where | From |\n"
    "| :- | :- | :- | :- | :- | :- | :- |\n"
    "| N-01 | a reply from raw letters | FUNCTION | CORE | MISSING | nothing yet | U-001 |\n"
    "## 1. What We Already Have\n| Item | Path | What | Used |\n| :- | :- | :- | :- |\n"
    "| v1 code | `F:/v1` | the old body | YES |\n"
    "## 2. Parts Triage\n| Part | K/U | Solution | Evidence |\n| :- | :- | :- | :- |\n"
    "| hearing | UNKNOWN | none yet | - |\n"
    "## 3. The Brick\n- **End-to-end path**: raw letters -> one loop -> reply\n"
    "- **Brick status**: {status}\n- **Weakest link right now**: everything\n"
)


def env_for(tmp_path, **extra):
    env = {k: v for k, v in os.environ.items() if k not in HARNESS_VARS}
    home = str(tmp_path / "home")
    env.update({"USERPROFILE": home, "HOME": home, "PYTHONUTF8": "1"})
    env.update(extra)
    return env


def run(script, args, env, cwd):
    p = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, env=env, cwd=str(cwd))
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


@pytest.fixture
def env(tmp_path):
    return env_for(tmp_path)


@pytest.fixture
def ws(tmp_path, env):
    w = tmp_path / "ws"
    w.mkdir()
    assert run(GATE, ["init", "--workspace", str(w)], env, tmp_path)[0] == 0
    return w


def gate(ws, env, tmp_path, *args):
    return run(GATE, [args[0], "--workspace", str(ws), *args[1:]], env, tmp_path)


def state(ws):
    return json.loads((ws / "research" / ".ra_state.json").read_text(encoding="utf-8-sig"))


def edit_state(ws, fn):
    p = ws / "research" / ".ra_state.json"
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    fn(data)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def fill_plain_summary(ws, full_id, text="what this one tries, in a sentence a person can follow"):
    """Put a real `Plain summary` into a hypothesis's report (advance out of Stage 2 and conclude need one).
    Does nothing when the report is not there (the hypothesis was refused)."""
    path = ws / "research" / "hypotheses" / full_id / "REPORT.md"
    if path.is_file():
        body = path.read_bytes().decode("utf-8")  # bytes: LF stays LF
        path.write_bytes(body.replace(rc.PLAIN_SUMMARY_TEMPLATE, text).encode("utf-8"))


def new_hyp(ws, env, tmp_path, hid, *extra):
    # `init` makes a lab: a hypothesis there starts from an idea round or the user's words.
    # Writes a valid need map when the lab has none: a test that wants a lab without a map must not use this.
    if rc.need_map_problems(ws):  # a lab needs its need map before a hypothesis (N-01 is the CORE row)
        write_inventory(ws, "RUNS (2026-12-06, python run.py, replies)")
    result = gate(ws, env, tmp_path, "new-hypothesis", "--id", hid, "--slug", f"s{hid.lower()}",
                  "--user-idea", "the user wants this part tried on the real data", "--serves", "N-01", *extra)
    fill_plain_summary(ws, f"{hid.upper()}_s{hid.lower()}")
    return result


def falsify(ws, env, tmp_path):
    return gate(ws, env, tmp_path, "conclude", "--verdict", "FALSIFIED", "--issue", "the spike scored under target",
                "--workflow", "raced one family on the real set", "--found", "this family cannot reach the target")


def write_inventory(ws, status):
    dpath = ws / "research" / "DIRECTIVES.md"  # the need map's CORE row cites U-001
    if not dpath.exists() or "## U-001" not in dpath.read_text(encoding="utf-8"):
        with dpath.open("a", encoding="utf-8") as f:
            f.write("\n## U-001\n> answer from raw letters\n- **Source**: chat\n")
    (ws / "research" / "INVENTORY.md").write_text(FILLED_INVENTORY.format(status=status), encoding="utf-8")


# ---------------------------------------------------------------- 1. one open hypothesis at a time

def test_new_hypothesis_refused_while_one_is_open(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    code, out, err = new_hyp(ws, env, tmp_path, "H002")
    assert code != 0
    assert "H001_sh001" in err and "conclude" in err
    assert state(ws)["active_hypothesis"] == "H001_sh001"
    assert not (ws / "research" / "hypotheses" / "H002_sh002").exists()


def test_rerunning_the_open_hypothesis_is_allowed(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0


def test_leaving_by_falsify_counts(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    assert falsify(ws, env, tmp_path)[0] == 0
    assert new_hyp(ws, env, tmp_path, "H002")[0] == 0
    assert state(ws)["consecutive_falsifications"] == 1


def test_user_words_park_the_open_one(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    code, out, err = new_hyp(ws, env, tmp_path, "H002", "--user-approved", USER_WORDS)
    assert code == 0, err
    s = state(ws)
    assert s["active_hypothesis"] == "H002_sh002"
    assert s["parked_hypotheses"][0]["hypothesis"] == "H001_sh001"
    assert s["parked_hypotheses"][0]["user_approved"] == USER_WORDS
    assert s["consecutive_falsifications"] == 0


def test_rename_chain_reaches_the_five_fail_stop(ws, env, tmp_path):
    # H008 -> H009 bench v2 -> H010 bench v3 -> H011 ... : each rename now costs a falsification.
    for i in range(1, 6):
        assert new_hyp(ws, env, tmp_path, f"H00{i}")[0] == 0
        assert falsify(ws, env, tmp_path)[0] == 0
    code, out, err = new_hyp(ws, env, tmp_path, "H006")
    assert code != 0 and "5 consecutive" in err


# ---------------------------------------------------------------- 2. no scored rounds before Stage 3

def report_with_sweep(ws, hyp, families=("aa", "bb", "cc")):
    p = ws / "research" / "hypotheses" / hyp / "REPORT.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# Report\n## 3. Option Sweep\n" + "".join(f"- `{f}`\n" for f in families) + "## 4. Next\n",
                 encoding="utf-8")


def bench(ws, text="print('RA_SCORE=5')\n"):
    f = ws / "bench" / "score.py"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return "bench/score.py"


def numeric_rule(ws, hyp, stage, scorer="bench/score.py"):
    def fn(d):
        d["active_hypothesis"] = hyp
        d["current_stage"] = stage
        rule = {"component": "c1", "hypothesis": hyp, "metric": "m", "target": 90.0, "min_gain": 1.0,
                "lower_is_better": False, "max_rounds_per_approach": 10, "purpose": "p", "success_criteria": "s",
                "if_never_works": "n", "max_rounds": 2, "status": "ACTIVE"}
        if scorer:
            rule["scorer"] = {scorer: rc.raw_sha256(ws / scorer)}
        d["stop_rules"] = {"c1": rule}
    edit_state(ws, fn)
    report_with_sweep(ws, hyp)


def engine_run(ws, env, tmp_path, hyp, *extra, code="print('RA_SCORE=5')"):
    return run(ENGINE, ["run", "--workspace", str(ws), "--hypothesis", hyp, *extra, "--", sys.executable, "-c", code],
               env, tmp_path)


@pytest.mark.parametrize("stage", ["STAGE_0_INTAKE_AND_SYNC", "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING",
                                   "STAGE_2_HYPOTHESIS_FORMULATION"])
def test_scored_round_refused_before_stage3(ws, env, tmp_path, stage):
    bench(ws)
    numeric_rule(ws, "H001_x", stage)
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")
    assert code == 2
    assert "Stage 3" in err and "advance" in err
    assert not (state(ws).get("scoreboard") or {}).get("H001_x", {}).get("approaches")


def test_initial_repro_runs_in_stage1_but_is_not_scored(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING")
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--initial-repro")
    assert code == 0, err
    assert not (state(ws).get("scoreboard") or {}).get("H001_x", {}).get("approaches")


def test_round_on_a_closed_hypothesis_refused(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H002_y", "STAGE_3_SANDBOX_PROTOTYPE")
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")
    assert code == 2 and "H002_y" in err


def test_standalone_runs_in_any_stage(ws, env, tmp_path):
    numeric_rule(ws, "H001_x", "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING", scorer=None)
    code, out, err = engine_run(ws, env, tmp_path, "STANDALONE")
    assert code == 0, err


def test_stage3_round_is_scored(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE")
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")
    assert code == 0, err
    rounds = state(ws)["scoreboard"]["H001_x"]["approaches"]["aa"]["rounds"]
    assert [r["score"] for r in rounds] == [5.0]


# ---------------------------------------------------------------- 3. the ruler is frozen

def test_numeric_stop_rule_needs_a_scorer(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    args = ["stop-rule", "--component", "c1", "--purpose", "score the encoder on typos",
            "--success-criteria", "typo top-1 over 80 on 20k words", "--if-never-works", "try a learned code",
            "--metric", "typo_top1", "--target", "80", "--min-gain", "1"]
    code, out, err = gate(ws, env, tmp_path, *args)
    assert code != 0 and "--scorer" in err
    bench(ws)
    code, out, err = gate(ws, env, tmp_path, *args, "--scorer", "bench/score.py")
    assert code == 0, err
    assert "bench/score.py" in state(ws)["stop_rules"]["c1"]["scorer"]


def test_changed_scorer_blocks_the_next_round(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE")
    assert engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")[0] == 0
    # H007: "L5 taken out of learning_score" - the bench is edited after a miss.
    bench(ws, "print('RA_SCORE=95')  # L5 taken out\n")
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")
    assert code == 2
    assert "bench/score.py" in err and "changed" in err
    assert len(state(ws)["scoreboard"]["H001_x"]["approaches"]["aa"]["rounds"]) == 1


def test_resealing_a_changed_scorer_needs_user_words(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE")
    bench(ws, "print('RA_SCORE=95')\n")
    base = ["stop-rule", "--component", "c1", "--scorer", "bench/score.py"]
    code, out, err = gate(ws, env, tmp_path, *base)
    assert code != 0 and "--user-approved" in err
    code, out, err = gate(ws, env, tmp_path, *base, "--user-approved", "yes the bench had a bug, use the new one")
    assert code == 0, err
    assert engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")[0] == 0


def test_unsealed_old_rule_blocks_until_first_seal(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE", scorer=None)
    code, out, err = engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")
    assert code == 2 and "--scorer" in err
    code, out, err = gate(ws, env, tmp_path, "stop-rule", "--component", "c1", "--scorer", "bench/score.py")
    assert code == 0, err
    assert engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")[0] == 0


def test_scorer_must_exist(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0
    code, out, err = gate(ws, env, tmp_path, "stop-rule", "--component", "c1", "--purpose", "score the encoder on typos",
                          "--success-criteria", "typo top-1 over 80", "--if-never-works", "try a learned code",
                          "--metric", "m", "--target", "80", "--min-gain", "1", "--scorer", "bench/missing.py")
    assert code != 0 and "bench/missing.py" in err


# ---------------------------------------------------------------- 4. a run leaves evidence

def test_run_keeps_its_output_beside_the_log(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE")
    assert engine_run(ws, env, tmp_path, "H001_x", "--approach", "aa")[0] == 0
    rec = state(ws)["log_runs"]["H001_x"]
    out_file = ws / rec["output"]
    assert out_file.is_file() and "RA_SCORE=5" in out_file.read_text(encoding="utf-8")
    assert rec["output_sha256"] == rc.raw_sha256(out_file)


def test_silent_run_is_not_a_pass(ws, env, tmp_path):
    code, out, err = engine_run(ws, env, tmp_path, "STANDALONE", code="pass")
    assert code != 0
    assert state(ws)["log_runs"]["STANDALONE"]["outcome"] == "FAIL"
    assert "no output" in (out + err)


# ---------------------------------------------------------------- 5. brick first

def test_brick_not_built_needs_brick_flag(ws, env, tmp_path):
    write_inventory(ws, "NOT BUILT. Building waits for the user's go.")
    code, out, err = new_hyp(ws, env, tmp_path, "H001")
    assert code != 0 and "--brick" in err and "NOT BUILT" in err
    code, out, err = new_hyp(ws, env, tmp_path, "H001", "--brick")
    assert code == 0, err
    assert state(ws)["brick_hypothesis"] == "H001_sh001"


def test_brick_not_built_user_words_open_a_part(ws, env, tmp_path):
    write_inventory(ws, "NOT BUILT")
    code, out, err = new_hyp(ws, env, tmp_path, "H001", "--user-approved", "start with the encoder first, brick later")
    assert code == 0, err


def test_brick_built_needs_nothing(ws, env, tmp_path):
    write_inventory(ws, "RUNS (2026-12-06, python run.py, replies)")
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0


def test_advance_out_of_stage1_checks_the_brick_too(ws, env, tmp_path):
    assert new_hyp(ws, env, tmp_path, "H001")[0] == 0  # INVENTORY still a template here
    write_inventory(ws, "NOT BUILT")
    (ws / "research" / "WORKFLOW_MAP.md").write_text("# Map\nfilled\n", encoding="utf-8")
    edit_state(ws, lambda d: d.update({"current_stage": "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING"}))
    snap = ws / "research" / "context_snapshots" / "SNAPSHOT_REGISTRY.json"
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(json.dumps({"snapshots": {"S": {"status": "ACTIVE", "tier": "WORKFLOW_SLICE"}}}), encoding="utf-8")
    code, out, err = gate(ws, env, tmp_path, "advance")
    assert code != 0 and "NOT BUILT" in err
    assert new_hyp(ws, env, tmp_path, "H001", "--brick")[0] == 0
    edit_state(ws, lambda d: d.update({"current_stage": "STAGE_1_WORKFLOW_AND_CONTEXT_MAPPING"}))
    code, out, err = gate(ws, env, tmp_path, "advance")
    assert code == 0, err


# ---------------------------------------------------------------- 6. decide cannot waive a gate

WAIVERS = {
    "D-003": ("Keep G123 1024 + 256 core as the word encoder although the dense look-alike typo score is 67.23 against "
              "a target of 80; no target lowered, no more typo rounds; next is wiring it into a v1 copy",
              "Exact edit distance gets 51 pct on the same dense set and two thirds of G123's misses are as close"),
    "D-008": ("Build order: links that weaken plus surprise-sized change (S2/S3) before the door gate (H002 parked)",
              "AGY-04 direction review DRIFTING: hub wins come from grow-only links (is-to-line 228 vs 76)"),
    "D-009": ("H007: L5 (silence on never-taught words) taken out of learning_score; silence switch off; "
              "learning_score = mean of DIS, L1, L12, L2; L5 reported aside only",
              "U-061: 'i dont know' is too early. She has no language yet, so her silence is a cutoff"),
    "D-013": ("H008 skips a separate agy plan review; agy reviews the built piece (A+C+D) instead",
              "AGY-06 (the user's own check, U-065) set this exact direction two hours ago; agy weekly quota is low"),
    "D-014": ("After AGY-07 (DRIFTING): H010 bench v3 (teacher sees outcomes only, no hidden-rule curriculum)",
              "AGY-07 found the teacher read hidden rules (yardstick.rs:238-305, 660-722)"),
}
PLAIN_DECISIONS = {
    "D-001": ("Step 0 before H001: bench-00 = v1's own failure tests run as-is on a sandbox copy, release build",
              "ARCHITECTURE 10 scores every step against v1's failure tests, but no measured baseline exists"),
    "D-002": ("AGY-02 cancelled; start H001 (encoder) now; agy gets only open design questions Claude cannot settle",
              "The user (U-051) asked why agy re-runs what Claude already checked and expected code by now"),
    "D-004": ("Next part is read-only questions (H003) on a new working copy of v1, not wiring G123 into v1 yet",
              "Nothing in v1 reads spelling closeness: every membrane compare is resonance <= 2 plus exact bytes"),
    "D-005": ("Next proof H005: next-word prediction and writing on held-out real text against a tuned NN",
              "The user asked if the engine can learn and write out properly like an NN (U-052) and left the pick to me"),
    "D-006": ("H006: test whether the engine's local surprise rule can train learned inner cells as well as backprop",
              "H005: cells for exact word runs cap at the word counter (71.4 pct of the NN at 2M)"),
    "D-007": ("Language: her body stays Rust (engine-v2); Python only for the lab bench around her",
              "v1, engine-v2, bench-00 and her failure tests are Rust; she must run live and fast"),
    "D-010": ("Rung 0 is act-first: she acts in the black-box sim world and learns what happens, then learns words",
              "U-066 (the user: a sim world she can learn things in, a black box)"),
    "D-011": ("Language and math grow side by side in one brain and one sim world, rung by rung (L0-L5 with M0-M5)",
              "U-067 delegated; AGY-06: counting balls grounds numbers the same way pushing grounds 'push'"),
    "D-012": ("Step gate: a rung opens only when the one before scores over 90% on unseen cases over 50 runs",
              "U-068 delegated, with the user's point that she must know when to learn and when not to"),
    "D-015": ("Bench v3 calls: E1 counts a never-lived situation only if some train kind in her life could show it",
              "REVIEW_16: 471 never-shown E1 entries include outcomes no thing in her world could produce"),
    "D-016": ("Build the rung-1 word bench now, in parallel with H012: teacher names what she sees and does",
              "U-070 asks about words; the yardstick is written before the part it judges (lesson)"),
    "D-017": ("Finding words in a letter stream (S5, segmentation without spaces) moves from rung 4 to rung 1a",
              "U-071: does she learn English itself before words? Today letters are a born sense"),
}


@pytest.mark.parametrize("did", sorted(WAIVERS))
def test_decide_waiver_needs_user_words(ws, env, tmp_path, did):
    what, why = WAIVERS[did]
    code, out, err = gate(ws, env, tmp_path, "decide", "--what", what, "--why", why)
    assert code != 0 and "--user-approved" in err, did
    code, out, err = gate(ws, env, tmp_path, "decide", "--what", what, "--why", why,
                          "--user-approved", "fine, keep it and move on")
    assert code == 0, err
    assert "fine, keep it and move on" in (ws / "research" / "DECISIONS.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("did", sorted(PLAIN_DECISIONS))
def test_plain_decision_passes(ws, env, tmp_path, did):
    what, why = PLAIN_DECISIONS[did]
    code, out, err = gate(ws, env, tmp_path, "decide", "--what", what, "--why", why)
    assert code == 0, (did, err)


def test_waiver_finder_on_the_real_set():
    hits = {d for d, (w, y) in {**WAIVERS, **PLAIN_DECISIONS}.items() if rc.decision_waiver(f"{w}\n{y}")}
    assert hits == set(WAIVERS)


# ---------------------------------------------------------------- 7. the manager hook stops crying wolf

FALSE_BLOCKS = [
    ("PowerShell", r"Set-Location F:\lab; $b = Get-Content .\research\reviews\AGY-01_brief.md -Raw; "
                   r"agy -p $b --model m 2>&1 | Out-File -Encoding utf8 .\research\reviews\AGY-01_reply.json"),
    ("Bash", "cd /f/engine/crates && awk 'NR>=940 && NR<=1030 && /fn [a-z_]+\\(/ {print NR\": \"$0}' brain/src/lib.rs"),
    ("Bash", "M=~/.claude/projects/F--lab/memory/MEMORY.md; [ -f \"$M\" ] && cat \"$M\"; "
             "printf '%s\\n' '- [agy invocation](reference-agy-invocation.md) - flags' >> \"$M\"; tail -n 2 \"$M\""),
    ("Bash", 'cd F:/lab && G="C:/x/ra_gate.py" && python "$G" stop-rule --component word-encoder '
             '--purpose "Turn a heard word into a cell code: spelling bits (similar spellings close) + unique core '
             '(no two words share a cell). v1 scrambles, so cat/bat share nothing (U-047)." --target 80'),
    ("PowerShell", 'Set-Location F:/lab; $n = "Shell is off in this mode; use your file-read tools."; '
                   'Set-Content -Encoding utf8 research/reviews/AGY-06_brief-2.md $n'),
    ("Bash", 'cd /f/lab && python "$G" conclude --verdict PROVEN --issue "H007: links that only grow" '
             '--workflow "surprise-sized links: 100 on unseen (cat->bird flips once)" --found "x"'),
    ("Bash", 'cd /f/lab && python "$G" stop-rule --component first-act --metric rung0_score --target 90 '
             '--purpose "Rung 0: she learns what her acts do (expect -> act -> surprise => change)"'),
    ("Bash", 'cd /f/lab/research && grep -n -i -E "^> .*(not doing it properly|drift|hardcod)" DIRECTIVES.md '
             '| cut -c1-200; echo ---; du -sh sandbox/* 2>/dev/null | sort -h | tail -n 16'),
]
STILL_BLOCKS = [
    ("Bash", "echo x > src/a.py"),
    ("Bash", 'cat a.txt > "src/b.py"'),
    ("Bash", "printf 'x' >> src/c.py"),
    ("Bash", "cmd 2>&1 > src/d.py"),
    ("Bash", "cat a | tee src/e.py"),
    ("Bash", "sed -i 's/a/b/' src/f.py"),
    ("Bash", "cp research/x.py src/g.py"),
    ("PowerShell", r"Out-File -FilePath src\h.py -InputObject x"),
    ("PowerShell", "Set-Content src/i.py hi"),
    ("PowerShell", "Set-Content -Encoding utf8 src/j.py $n"),
    ("PowerShell", "'x' | Out-File -Encoding utf8 .\\src\\k.py"),
    ("Bash", 'echo "a > b" > src/l.py'),
]


def hook(tmp_path, ws, tool, command):
    payload = {"tool_name": tool, "tool_input": {"command": command}, "cwd": str(ws), "session_id": "s1",
               "hook_event_name": "PreToolUse"}
    p = subprocess.run([sys.executable, "-I", str(HOOKS), "pre-tool"], input=json.dumps(payload).encode(),
                       capture_output=True, env=env_for(tmp_path), cwd=str(ws))
    return p.returncode, p.stderr.decode("utf-8", "replace")


@pytest.mark.parametrize("tool,command", FALSE_BLOCKS)
def test_false_blocks_from_the_run_now_pass(tmp_path, ws, tool, command):
    code, err = hook(tmp_path, ws, tool, command)
    assert "lab manager" not in err, err


@pytest.mark.parametrize("tool,command", STILL_BLOCKS)
def test_real_code_writes_still_block(tmp_path, ws, tool, command):
    code, err = hook(tmp_path, ws, tool, command)
    assert code == 2 and "lab manager" in err, command


# ---------------------------------------------------------------- 8. native workers count for the Stage 3 gate

def test_stage3_accepts_reviewed_native_workers(ws, env, tmp_path):
    sb = ws / "research" / "sandbox" / "H001_x"
    sb.mkdir(parents=True)
    (sb / "spike.py").write_text("print('RA_SCORE=1')\n", encoding="utf-8")

    def fn(d):
        d["active_hypothesis"] = "H001_x"
        d["current_stage"] = "STAGE_3_SANDBOX_PROTOTYPE"
        d.setdefault("lab", {})["reviews"] = [{"n": 1, "workers": ["spike-aa"], "file": "research/reviews/REVIEW_1.md"}]
    edit_state(ws, fn)
    code, out, err = gate(ws, env, tmp_path, "advance")
    assert code == 0, err
    assert state(ws)["current_stage"] == "STAGE_4_ADVERSARIAL_BREAK_TEST"


def test_stage3_without_any_worker_still_blocks(ws, env, tmp_path):
    sb = ws / "research" / "sandbox" / "H001_x"
    sb.mkdir(parents=True)
    (sb / "spike.py").write_text("print('RA_SCORE=1')\n", encoding="utf-8")
    edit_state(ws, lambda d: d.update({"active_hypothesis": "H001_x", "current_stage": "STAGE_3_SANDBOX_PROTOTYPE"}))
    code, out, err = gate(ws, env, tmp_path, "advance")
    assert code != 0


# ---------------------------------------------------------------- 9. cheese scan on every scored round

CHEESY = (
    "def answer(q):\n"
    "    if q == 'cat':\n        return 'meow'\n"
    "    elif q == 'dog':\n        return 'woof'\n"
    "    elif q == 'cow':\n        return 'moo'\n"
    "    elif q == 'duck':\n        return 'quack'\n"
    "    elif q == 'bat':\n        return 'squeak'\n"
    "    return ''\n"
    "print('RA_SCORE=99')\n"
)


def test_scored_round_records_cheese(ws, env, tmp_path):
    bench(ws)
    numeric_rule(ws, "H001_x", "STAGE_3_SANDBOX_PROTOTYPE")
    spike = ws / "research" / "sandbox" / "H001_x" / "aa" / "spike.py"
    spike.parent.mkdir(parents=True)
    spike.write_text(CHEESY, encoding="utf-8")
    code, out, err = run(ENGINE, ["run", "--workspace", str(ws), "--hypothesis", "H001_x", "--approach", "aa", "--",
                                  sys.executable, str(spike)], env, tmp_path)
    assert code == 0, err
    rnd = state(ws)["scoreboard"]["H001_x"]["approaches"]["aa"]["rounds"][-1]
    assert rnd["cheese"] >= 1
    assert "CHEESE" in out

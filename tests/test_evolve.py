import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402
import ra_evolve  # noqa: E402
from test_permissions import fork, make_ws, oc_env  # noqa: E402

EVOLVE = ROOT / "scripts" / "ra_evolve.py"
MODEL = "api:fake-evolver"
SOLVER = "# EVOLVE-BLOCK-START\ndef f(x):\n    return x * 1\n# EVOLVE-BLOCK-END\n"
BENCH = (
    "import importlib.util, sys\n"
    "data = {'seen': [1, 2, 3, 4], 'heldout': [10, 20, 30]}[sys.argv[1]]\n"
    "spec = importlib.util.spec_from_file_location('cand', sys.argv[2]); m = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(m)\n"
    "print(f'RA_SCORE={sum(abs(m.f(x) - 2 * x) for x in data)}')\n"
)
# Five constant branches = the AST lookup-table cheese ra_cheese_audit rejects.
CHEESE = "def f(x):\n" + "".join(f"    if x == {i}:\n        return {2 * i}\n" for i in range(1, 6)) + "    return x\n"


def workspace(tmp_path, grant=True):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "solver.py").write_text(SOLVER, encoding="utf-8")
    (ws / "bench.py").write_text(BENCH, encoding="utf-8")
    if grant:
        rc.grant_agent(ws, MODEL, "use the fake-evolver on the test server", "test")
    return ws


def run(ws, *args):
    env = {**os.environ, "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, str(EVOLVE), *args, "--workspace", str(ws)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=120)
    return p.returncode, p.stdout + p.stderr


def init(ws, name="t", score="python bench.py seen {program}", unseen="python bench.py heldout {program}",
         model=MODEL, program="solver.py"):
    return run(ws, "init", "--name", name, "--program", program, "--score-cmd", score, "--unseen-cmd", unseen,
               "--model", model, "--api-base", "http://127.0.0.1:9/v1", "--lower-is-better")


def fake_run(ws, name, best_code, stamp="20260101-000000"):
    best = ws / "research" / "evolve" / name / "runs" / stamp / "best"
    best.mkdir(parents=True)
    (best / "best_program.py").write_text(best_code, encoding="utf-8")
    meta_path = ws / "research" / "evolve" / name / "EVOLVE.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["runs"].append({"run": stamp})
    meta_path.write_text(json.dumps(meta), encoding="utf-8")


def test_api_grant_needs_model_named_and_scope(tmp_path):
    assert rc.quote_names_agent("use glm on the server for evolving", "api:glm-5.3-flash")
    assert not rc.quote_names_agent("use the server", "api:glm-5.3-flash")
    assert "ra-evolve" in rc.grant_scope("api:glm-5.3-flash")
    ws = tmp_path / "ws"
    assert not rc.is_agent_allowed(ws, "api:glm-5.3-flash", own_harness="")


def test_fork_survives_an_api_grant(tmp_path):
    env = oc_env(tmp_path)
    ws = make_ws(tmp_path, env)
    rc.grant_agent(ws, "api:glm-5.3-flash", "use glm on the server", "chat")
    code, out, err = fork(ws, env, tmp_path)
    assert code == 0, out + err


def test_init_scores_baseline_and_hides_the_exam(tmp_path):
    ws = workspace(tmp_path)
    code, out = init(ws)
    assert code == 0, out
    edir = ws / "research" / "evolve" / "t"
    meta = json.loads((edir / "EVOLVE.json").read_text(encoding="utf-8"))
    assert meta["baseline"] == {"seen": 10.0, "unseen": 60.0}
    evaluator = (edir / "evaluator.py").read_text(encoding="utf-8")
    assert "heldout" not in evaluator and "seen {program}" in evaluator
    assert (edir / "initial_program.py").read_text(encoding="utf-8") == SOLVER


def test_init_refusals(tmp_path):
    ws = workspace(tmp_path, grant=False)
    code, out = init(ws)
    assert code == 1 and "No user grant" in out
    rc.grant_agent(ws, MODEL, "use the fake-evolver on the test server", "test")
    code, out = init(ws, unseen="python bench.py seen {program}")
    assert code == 2 and "cannot equal" in out
    code, out = init(ws, score="python bench.py seen")
    assert code == 2 and "{program}" in out
    (ws / "cheesy.py").write_text(CHEESE, encoding="utf-8")
    code, out = init(ws, program="cheesy.py")
    assert code == 1 and "fails the cheese audit" in out
    assert init(ws)[0] == 0
    code, out = init(ws)
    assert code == 2 and "already exists" in out


def test_init_refused_during_research(tmp_path):
    ws = workspace(tmp_path)
    (ws / "research" / ".ra_state.json").write_text(
        json.dumps({"active_hypothesis": "H001_x", "current_stage": "STAGE_3_SANDBOX_PROTOTYPE"}), encoding="utf-8")
    code, out = init(ws)
    assert code == 1 and "still in research" in out


def test_evaluate_candidate_rejects_cheese_and_signs_scores(tmp_path):
    ws = workspace(tmp_path)
    cheesy = ws / "cheesy.py"
    cheesy.write_text(CHEESE, encoding="utf-8")
    out = ra_evolve.evaluate_candidate(str(cheesy), str(ws), "python bench.py seen {program}", 60, True)
    assert out["metrics"]["combined_score"] == ra_evolve.FAILED_SCORE and "rejected" in out["artifacts"]
    out = ra_evolve.evaluate_candidate(str(ws / "solver.py"), str(ws), "python bench.py seen {program}", 60, True)
    assert out["metrics"]["combined_score"] == -10.0 and out["metrics"]["ra_score"] == 10.0
    out = ra_evolve.evaluate_candidate(str(ws / "solver.py"), str(ws), "python -c \"print('hi')\" {program}", 60, True)
    assert out["metrics"]["valid"] == 0.0 and "no RA_SCORE" in out["artifacts"]["error"]


def test_exam_verdicts(tmp_path):
    ws = workspace(tmp_path)
    assert init(ws)[0] == 0
    cases = {
        "IMPROVED": "def f(x):\n    return x * 2\n",
        # Right on the small seen numbers only: memorised the training range.
        "OVERFIT": "def f(x):\n    return 2 * x if x < 5 else 0\n",
        "NO_GAIN": "def f(x):\n    return x\n",
    }
    for i, (verdict, code) in enumerate(cases.items()):
        stamp = f"20260101-00000{i}"
        fake_run(ws, "t", code, stamp)
        rc_, out = run(ws, "exam", "--name", "t", "--run", stamp)
        assert rc_ == 0 and f"VERDICT: {verdict}" in out, out
        run_dir = ws / "research" / "evolve" / "t" / "runs" / stamp
        assert f"VERDICT: {verdict}" in (run_dir / "EXAM.md").read_text(encoding="utf-8")
        assert (run_dir / "best.diff").exists()
    assert (ws / "solver.py").read_text(encoding="utf-8") == SOLVER

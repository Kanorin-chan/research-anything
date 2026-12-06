---
name: ra-evolve
description: Improve code that already works and already won, by evolving it with OpenEvolve against a blind scorer, then checking the best version on unseen data. Use when a chosen winner (graduated, or working code with a score) needs optimizing - faster, more accurate, smaller. Not for research or picking an approach.
---

# RA Evolve: Improve a Chosen Winner With OpenEvolve (`ra-evolve`)

**Improving, not researching.** Research picks the approach (Option Sweep, race, plateau switch). ra-evolve takes the winner and squeezes it. While a hypothesis is still in Stage 1-3, `ra_evolve.py init` refuses.

[OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve) (Apache-2.0, an open AlphaEvolve) does the evolving: an LLM writes changed versions, a scorer grades them, and the best of each kind are kept (MAP-Elites + islands). RA adds the rules around it: a user-granted mutator model, cheese rejected before scoring, a final exam on data the evolver never saw, and records.

## When it fits (all four, or don't use it)
1. The approach is already chosen and the code works.
2. A scorer prints `RA_SCORE=<number>` in seconds, not minutes (it runs hundreds of times).
3. A second scorer on **held-out data** exists (the exam). Without it, a better score proves nothing.
4. The part to improve is small: one file, ideally one marked block.

## 0. Install OpenEvolve and get the user's grant
```bash
python -m pip install openevolve
```
OpenEvolve calls the mutator model hundreds of times from its own process. It needs a grant whose quote is the user's words naming that model, even for your own harness:
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_gate.py" allow-agent \
  --workspace "." --agent "api:<model>" --quote "<the user's exact words>" --source "<when>"
```
`api:<model>` = a model on an OpenAI-compatible endpoint (local llama.cpp / vLLM). `claude-code:<model>` and `codex:<model>` drive those CLIs (they spend the user's subscription). Never pick the model yourself.

## 1. Mark the block, set up, score the baseline
In the winner's file, wrap the part to improve:
```python
# EVOLVE-BLOCK-START
def solve(...): ...
# EVOLVE-BLOCK-END
```
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_evolve.py" init \
  --workspace "." --name "<slug>" --program "<path/to/winner.py>" \
  --score-cmd "python bench.py --data seen {program}" \
  --unseen-cmd "python bench.py --data heldout {program}" \
  --model "api:<model>" --api-base "http://<host>:<port>/v1" \
  [--lower-is-better] [--iterations 50] [--timeout-sec 120] [--api-key-env NAME]
```
`{program}` is replaced by each candidate's path. `init` copies the winner to `research/evolve/<slug>/`, refuses a winner that already fails the cheese audit, scores the original on both commands, and writes `evaluator.py` + `config.yaml`. The unseen command is kept out of `evaluator.py`, so the evolver never sees it.

## 2. Run (long job: start it in the background)
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_evolve.py" run --workspace "." --name "<slug>"
```
Output goes to `research/evolve/<slug>/runs/<stamp>/openevolve.log`. Read only its tail. When OpenEvolve finishes, the exam runs by itself.

## 3. The exam and the verdict
```bash
python "${CLAUDE_SKILL_DIR}/../research-anything/scripts/ra_evolve.py" exam --workspace "." --name "<slug>" [--run <stamp>]
```
Re-scores the best program on both commands, re-audits it, and writes `EXAM.md`, `best.diff` and a `LAB_LOG.md` row:

| Verdict | Meaning | Do |
| :--- | :--- | :--- |
| `IMPROVED` | Better on seen AND unseen data | Show the user `best.diff`; apply only with their sign-off |
| `OVERFIT` | Better only on the data it trained against | Don't apply. Widen the seen data or the exam |
| `NO_GAIN` | Not better than the original | Keep the original |
| `BROKEN` / `REJECTED` | A scorer failed on re-run / cheese found | Don't apply |

## Rules
- ra-evolve never writes into the project. Applying `best.diff` is a normal change: user sign-off, then re-run the project's audits.
- Each rejected candidate's reason goes back into OpenEvolve's next prompt, so the evolver learns what RA bans.
- If the exam keeps saying `NO_GAIN` or `OVERFIT`, the approach has hit its ceiling: that is research again (Option Sweep), not more iterations.

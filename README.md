# RA — Research Anything (`research-anything`) v1.6.0

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Version: 1.6.0](https://img.shields.io/badge/Version-1.6.0-orange.svg)](#)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Core: Zero Dependencies](https://img.shields.io/badge/Core%20Dependencies-None%20(Stdlib)-brightgreen.svg)](#credits--built-on)
[![Platforms](https://img.shields.io/badge/Platforms-OpenCode%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Gemini%20CLI-purple.svg)](#installation-30-second-setup)

**RA (`research-anything`)** is a composable **Super-Skill Suite** for first-principles R&D, stateful project grilling, systemic multi-hop root-cause debugging, `/fork` context controlling, real-environment `.log` telemetry, and User-Eyes visual/asset reality auditing across **OpenCode**, **Claude Code**, **OpenAI Codex**, **Google Antigravity (AGY)**, and **Gemini CLI**.

Use it **partially** (e.g., just talking through a project with `/ra-talk`, mapping a subsystem with `/ra-workflow-map`, or fixing a bug from its upstream root cause with `/ra-systemic-debug`) **or** run the **Full 8-Stage Super-Skill (`/research-anything`)** for zero-shot inventions where standard pre-trained boilerplate fails.

---

## Installation (30-Second Setup)

Pick one installation route per agent (installing both a managed plugin and a manual copy gives you every skill twice).

<details>
<summary><strong>Claude Code</strong> (Plugin Marketplace)</summary>

```bash
claude plugin marketplace add Kanorin-chan/research-anything
claude plugin install research-anything@kanorin-chan
```

</details>

<details>
<summary><strong>Codex</strong> (Plugin Marketplace)</summary>

```bash
codex plugin marketplace add Kanorin-chan/research-anything
codex plugin add research-anything@kanorin-chan
```

Updates itself at startup. Every skill includes `agents/openai.yaml` metadata.

</details>

<details>
<summary><strong>GitHub Copilot</strong> (CLI and VS Code)</summary>

```bash
copilot plugin marketplace add Kanorin-chan/research-anything
copilot plugin install research-anything@kanorin-chan
```

In VS Code, run **Chat: Install Plugin From Source** and enter `https://github.com/Kanorin-chan/research-anything`.

</details>

<details>
<summary><strong>OpenCode, Antigravity (AGY), Claude Code, Codex & Gemini CLI</strong> (One-Command Python Installer)</summary>

Clone this repository and run [`install.py`](./install.py) (zero dependencies, Python 3.8+ stdlib; only the optional `ra-evolve` needs `pip install openevolve`):

```bash
git clone https://github.com/Kanorin-chan/research-anything.git
cd research-anything

# Install all 14 composable skills globally across OpenCode, Claude Code, Codex, Antigravity, and Gemini CLI:
python install.py --target all

# Or install for a specific platform:
python install.py --target opencode      # -> ~/.agents/skills/* & ~/.config/opencode/skills/*
python install.py --target claude        # -> ~/.claude/skills/*
python install.py --target codex         # -> ~/.agents/skills/* & ~/.codex/skills/*
python install.py --target antigravity   # -> ~/.agents/skills/* & ~/.gemini/config/skills/*
python install.py --target gemini        # -> ~/.gemini/skills/*
```

</details>

<details>
<summary><strong>Gemini CLI</strong> (Git Skill Installer)</summary>

```bash
gemini skills install https://github.com/Kanorin-chan/research-anything.git --path skills
```

</details>

<details>
<summary><strong>Any Agent via <code>skills.sh</code></strong> (<code>npx skills@latest</code>)</summary>

```bash
# Install the entire suite for your agent (opencode, claude-code, codex, cursor, windsurf, etc.):
npx skills@latest add Kanorin-chan/research-anything -a <agent>

# Or install a single skill on its own:
npx skills@latest add Kanorin-chan/research-anything --skill=ra-systemic-debug
npx skills@latest add Kanorin-chan/research-anything --skill=ra-talk
npx skills@latest add Kanorin-chan/research-anything --skill=research-anything
```

</details>

---

## Composable Skill Suite Reference (Partial vs. Full Flows)

Every skill in this repo splits on one axis: **who can invoke it**.
- **User-invoked** skills (`disable-model-invocation: true` in `SKILL.md` and `policy.allow_implicit_invocation: false` in `agents/openai.yaml`) run only when you explicitly invoke them; their job is to orchestrate.
- **Model-invoked** skills can be invoked directly by you *or* reached automatically by the agent (or by another skill via `Call the Skill tool with "<skill>"`).

### User-Invoked Orchestrators

- **[`ra-ask`](./skills/ra-ask/SKILL.md)**: **Router over the entire RA skill suite.** Ask which partial skill or full flow fits your current situation (includes [PHASE-BOUNDARIES.md](./skills/ra-ask/PHASE-BOUNDARIES.md) for choosing between Continue, `/ra-context-fork`, `/clear`, `handoff`, and `/compact`).
- **[`ra-talk`](./skills/ra-talk/SKILL.md)**: **Just talk through the project (no coding).** Runs the Pre-Question Search Gate (`ra_gate.py check-question`) so the agent reads your existing `GLOSSARY.md`, `reference/`, `assets/`, and `VISION_AND_MISSION.md` first, then drives [`ra-grilling`](./skills/ra-grilling/SKILL.md) and [`ra-domain-modeling`](./skills/ra-domain-modeling/SKILL.md) to interview you in frontier rounds (`❓ Q1 ... ➡️ Recommended`) and update `GLOSSARY.md` + `research/INVARIANTS.md` inline.

### Model-Invoked (and User-Invocable) Engineering & R&D Skills

- **[`ra-systemic-debug`](./skills/ra-systemic-debug/SKILL.md)**: **Systemic Multi-Hop Root-Cause Debugger (Fix From Root, Never Patch a Band-Aid).**
  1. Builds a fast, deterministic real-environment `.log` feedback loop (`ra_log_engine.py run`) that goes red (`[FAIL]`/`[STUCK]`) on the exact bug (bans 30-minute mocked unit tests).
  2. Traces `-N` to `+N` hops in `WORKFLOW_MAP.md`, proves `Symptom != Culprit`, locks innocent working functions as **`PROTECTED_WORKING`**, and locks existing **`BC-xxx` behavioral contracts** to prevent whack-a-mole regressions.
  3. Formulates 3–5 ranked falsifiable hypotheses with explicit predictions.
  4. Replaces the broken upstream pipe from first principles (**strictly bans** `try/except: pass`, `if x is None` crash-site guards, clamping, or extra boolean flags) and verifies via `ra_log_engine.py audit` + `ra_cheese_audit.py`.
- **[`ra-workflow-map`](./skills/ra-workflow-map/SKILL.md)**: **Standalone `-N` to `+N` Hop Workflow, Blast-Radius & Contract Mapper.** Traces upstream producers $\rightarrow$ shared state $\rightarrow$ target node $\rightarrow$ downstream consumers in `research/WORKFLOW_MAP.md`, locks `PROTECTED_WORKING` functions and `BC-xxx` contracts, and stamps SHA-256 file hashes (`ra_gate.py map-context`).
- **[`ra-context-fork`](./skills/ra-context-fork/SKILL.md)**: **Multi-Platform `/fork` Context Controller, 1-Concurrency Baton & Portable Handoff.** Compiles Read-Once snapshots (`BASE_FRAMEWORK`, `WORKFLOW_SLICE`, `TASK_EPHEMERAL`), forks bounded 1-task packets across **OpenCode (`opencode`)**, **Claude Code (`claude`)**, **Codex (`codex`)**, and **Antigravity/Gemini (`agy`)**, manages the 1-concurrency baton (`return-baton`), writes portable cross-harness `/handoff` files (`ra_context_harness.py handoff`), and auto-evicts stale snapshots on `HASH_DRIFT`.
- **[`ra-log-verify`](./skills/ra-log-verify/SKILL.md)**: **Production `.log` Telemetry Spine, OS Watchdog & Flow Auditor.** Injects zero-dependency `RALogger` (`Python`/`JS`/`TS`/`PHP`), runs real commands under an OS watchdog timer (`ra_log_engine.py run --timeout-sec 60`), and audits `[PASS]`/`[DECISION]`/`[STUCK]`/`[FAIL]` hops + `BC-xxx` contracts (`ra_log_engine.py audit`).
- **[`ra-visual-audit`](./skills/ra-visual-audit/SKILL.md)**: **User-Eyes Visual, Provided-Asset & Container-Fit Gate.** Auto-discovers provided workspace assets (`assets/`, `public/`, `icons/`, `sprites/`), extracts native `WxH` dimensions & aspect ratios (`W:H`) for container fitting (`ra_visual_audit.py scan-assets`), blocks ignored provided assets (`[IGNORED_PROVIDED_ASSETS]`) or broken asset paths (`[BROKEN_ASSET_PATH]`), and audits real screenshots (`>= 64x64`, Shannon entropy `>= 2.2`).
- **[`ra-anti-cheese`](./skills/ra-anti-cheese/SKILL.md)**: **Axiom Seal, Anti-Cheese AST Scanner & Self-Forging Harness/Reviewer.** Cryptographically seals `AXIOMATIC_PRIMITIVES` (`ra_gate.py seal-axioms`), scans for hardcoded lookup tables and band-aids (`ra_cheese_audit.py`), and forges `project_harness.py` + the cold-eyes `ra-reviewer` agent (`ra_forge.py`).
- **[`ra-evolve`](./skills/ra-evolve/SKILL.md)**: **Improve a Chosen Winner With [OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve) (optional).** For code that already works and already won, never for research. OpenEvolve evolves it against your scorer (`RA_SCORE=`) on a model the user granted (`allow-agent --agent api:<model>` for an OpenAI-compatible endpoint); RA rejects cheese before scoring, keeps the held-out exam command away from the evolver, and gives `IMPROVED` / `OVERFIT` / `NO_GAIN` on unseen data (`ra_evolve.py init`, `run`, `exam`). Never writes into your project.
- **[`ra-brainstorm`](./skills/ra-brainstorm/SKILL.md)**: **Idea Rounds: Routes to the User's Idea, Without the User.** The user's idea stays fixed; the route to it is what mutates. `ra_ideas.py open` builds `CONTEXT.md` from the project's records (no manager notes in it). 1 to 3 fresh mutators list a shelf of what already exists (≥ 12 real names from ≥ 3 fields, each tagged `WORLD`, `PROJECT`, `USER` or `WALL`), write the `OBVIOUS` answer first and may not use it, and bend the shelf with `FLIP` / `MERGE` / `REMOVE` / `STEAL` / `EXTREME` (≥ 6 mutants, each naming its parent). A different fresh critic attacks every mutant. `register` checks the files and records the ranked survivors, which pre-fill the Option Sweep (`ra_gate.py new-hypothesis --ideas R00n`). A round where every route died leaves build targets, not a dead end.
- **[`ra-critical-thinking`](./skills/ra-critical-thinking/SKILL.md)**: **Attack an Idea, Plan or Result Without the User.** For each claim: `ASSUMES`, `KILLS` + `TEST`, `TWIN`, `BREAKS`, `VERDICT` (`SURVIVES` / `NEEDS-TEST` / `DEAD`). A kill cites an invariant, a user directive, a dead end, a named law, the twin (`RENAMED`) or what the idea was swapped for (`SWAP`), and says what would have to exist (`NEEDS`); "too strange" kills nothing. It is the critic of every idea round, or works alone: `ra_ideas.py attack` puts one file in front of a fresh critic (no round, no gate), `attack --check` holds the critique to the kill rules, and the manager answers each point in writing.
- **[`ra-grilling`](./skills/ra-grilling/SKILL.md)**: **Relentless Design-Tree Interview Primitive.** Interviews the user in frontier rounds (`❓ Q1 ... ➡️ Recommended`), checking local files/images for facts first via `check-question`.
- **[`ra-domain-modeling`](./skills/ra-domain-modeling/SKILL.md)**: **Active Shared Language (`GLOSSARY.md`), Invariants (`INVARIANTS.md`) & ADR Builder.** Challenges fuzzy/overloaded terms, stress-tests with concrete edge cases, cross-references code with Zero-Trust Comment verification, and updates `GLOSSARY.md` & `INVARIANTS.md` inline.
- **[`research-anything`](./skills/research-anything/SKILL.md)**: **The Full 8-Stage Super-Skill (`STAGE_0` $\rightarrow$ `STAGE_7`).** Orchestrates the entire Scientific Method state machine for zero-shot inventions, novel algorithms, neural architectures, custom cryptography, games, and hardware/material systems.

---

## Why Standard AI Agents Fail at Real Engineering & R&D (And How RA Fixes It)

| Failure Mode | What Standard AI Agents Do | How **RA (`research-anything`) v1.6.0** Solves It |
| :--- | :--- | :--- |
| **1. 1-Hop Symptom Blindness & Innocent-Function Mutation** | User says *"Function A is broken!"* and the AI blindly mutates `Function A`, breaking working code when the real bug was `Function C` 2 hops upstream (`Symptom != Culprit`). | **`ra-workflow-map` & `ra-systemic-debug` (`ra_gate.py map-context`)**: Traces `-N` to `+N` hops in `WORKFLOW_MAP.md`, proves culprit vs. innocent victim, and locks working functions as `PROTECTED_WORKING`. |
| **2. Whack-a-Mole Ping-Pong Regressions** | Fixes Bug B by wiping shared state, which silently breaks Behavior A that depended on that state. | **Existing Behavioral Contracts (`BC-xxx`)**: Locks all existing working guarantees (`BC-001`, `BC-002`...) in `WORKFLOW_MAP.md` and verifies every contract in real-environment `.log` traces. |
| **3. Context Bloat & Subagent Re-Reading** | Either dumps 7 tasks onto 1 long-context agent (causing attention decay) or spawns subagents that each re-read the entire codebase from scratch. | **`ra-context-fork` (`ra_context_harness.py`)**: Enforces **Read-Once $\rightarrow$ Fork-Many** snapshots (`BASE_FRAMEWORK`, `WORKFLOW_SLICE`, `TASK_EPHEMERAL`), **1-Concurrency Baton Relay**, **1 atomic task per R&D subagent**, and auto-eviction on SHA-256 hash drift across **OpenCode**, **Claude Code**, **Codex**, and **Antigravity/Gemini**. |
| **4. 30-Minute Trash Unit-Test Marathons** | Wastes 30 minutes running mocked `test_xyz.py` suites that pass in a synthetic bubble while the real deployment breaks or hangs. | **`ra-log-verify` (`ra_log_engine.py`)**: Bans synthetic unit tests; wires deployment code to `RALogger` (`Python`/`JS`/`TS`/`PHP`) logging `flow=caller->callee`, `inputs`, `state_before/after`, `delta`, `output`, `contract=BC-xxx`, and `[PASS]`/`[DECISION]`/`[STUCK]`/`[FAIL]` under a hard OS watchdog timer. |
| **5. Code-Context Visual Blindness & Ignored/Misfitted Provided Assets** | Reads CSS/HTML/shader code and claims *"UI looks great!"* while ignoring the user's provided assets/icons (substituting bare CSS boxes, emoji, or `placehold.co`), hallucinating broken asset paths, or squishing/stretching assets into the wrong container aspect ratio. | **`ra-visual-audit` (`ra_visual_audit.py`)**: Auto-discovers provided assets (`assets/`, `public/`, `icons/`, `sprites/`), extracts native `WxH` & aspect ratio (`W:H`), blocks ignored provided assets (`[IGNORED_PROVIDED_ASSETS]`) or broken asset paths (`[BROKEN_ASSET_PATH]`), verifies real screenshots (`>= 64x64`, Shannon entropy `>= 2.2`), and audits container fit in `VISUAL_AUDIT.md`. |
| **6. Missing Domain Knowledge / Unverified Equations** | Hallucinates domain APIs or math formulas when working in specialized domains instead of pulling verified skills, papers, or benchmark vectors. | **Optional R&D Crawler Suite (`ra_crawler.py`)**: On-demand when a project benefits from external knowledge — Priority #1: **Skill Crawler** (quarantine-audits & installs skills **project-locally** to `.claude/skills/` & `.agents/skills/`); Priority #2: **Paper Crawler** (arXiv & Semantic Scholar); Priority #3: **Data Crawler** (real test vectors). |
| **7. No Project-Specific Guardrails or Cold Review** | Uses generic prompts with no automated pre/post-edit hooks or independent reviewer to catch subtle regressions. | **`ra-anti-cheese` (`ra_forge.py`)**: Generates a custom project skill, executable `research/harness/project_harness.py` (CLI + Claude Code `PreToolUse`/`PostToolUse`/`Stop` hooks), and a cold-eyes `ra-reviewer` agent. |
| **8. The Boilerplate Reflex** | Forces textbook patterns onto novel ideas whose mechanics and connections are fundamentally different. | **First-Principles Mandate (Stage 2)**: Forbids pattern-matching; requires explicit mathematical/structural derivation and Pre-Edit/Pre-Creation justification in `REPORT.md` before coding. |
| **9. The "Hardcoded Data" Slippery Slope & Band-Aids** | Sees legitimate math/syntax symbols (like `=`) labeled `# hardcoded` and uses that as an excuse to dump lookup tables, `if input == X: return Y`, or `try/except: pass` band-aids when stuck. | **Axiom Seal + AST Cheese Auditor (`ra_cheese_audit.py`)**: Separates SHA-256 sealed `AXIOMATIC_PRIMITIVES` from forbidden data cheesing; fails immediately if tampered with. |
| **10. Misalignment & Lazy Repeat Questions** | Starts coding before aligning with the user, or asks the user the same question repeatedly instead of checking reference images and docs already on disk. | **`/ra-talk` + Pre-Question Gate (`check-question`)**: Scans `GLOSSARY.md`, `reference/`, `assets/`, and `REFERENCES_INDEX.md` first, then runs frontier grilling rounds and updates `GLOSSARY.md` inline. |

| **11. Lazy Retry Loops & Fake Progress** | Tweaks the same approach for hours ("tracks better", "speeds up"), re-runs it under a new name, and calls activity progress. | **Scoreboard + Plateau Lock (v1.4)**: every `ra_log_engine.py run` is a round that must print `RA_SCORE=`; 3 blind or 2 flat rounds lock the approach until a **fresh subagent's** `COLD_REVIEW_<n>.md` (`CONTINUE | SWITCH | BRICK-FIRST`) is registered via `ra_gate.py cold-review`. **No side doors (v1.7)**: one open hypothesis, a sealed scorer, rounds only from Stage 3, and no self-signed waivers. |
| **12. Manager Does the Bench Work & Forgets the Plan** | The main agent writes the prototypes itself, never reviews what workers return, and after compaction forgets which approaches are dead. | **Lab Manager Harness (v1.5, `ra_hooks.py`)**: the main agent is blocked from writing code (workers do it), every worker report forces a review meeting (`ra_gate.py review` with `DECISION / LESSON / NEXT`), and a live **lab board** (aim, the user's newest lasting rules, approaches with paper ceiling + trend, lessons, next decision) is pushed into context on every prompt, after compaction and every 25 tool calls. |

---

## The Product Loop & the Lab (v1.4 → v1.5)

The vision stays fixed; the architecture evolves in **generations**. Every stage serves this loop:

1. **Map what the idea needs, then take stock** (`research/INVENTORY.md`). Section 0 is the **need map**: everything the idea needs, each need `HAVE`, `PARTLY` or `MISSING`, with the **core** marked `CORE` and backed by the user's own words (a directive id or a quoted line of the vision). The user has already said what the core is; the manager reads it from their words and does not ask again. Then open every provided asset, dataset, dump and tool. Triage each part of the product **KNOWN** (with evidence of fit) or **UNKNOWN** (gets R&D).
2. **Brick first**: the crudest end-to-end version that runs, before polishing any part. It should run through the core.
3. **The core first**: every hypothesis says which need it serves (`new-hypothesis --serves N-01`); work that is off the core must say why the core cannot move without it (`--because`), and a third off-core hypothesis in a row is refused. The board shows each core need and when it was last worked. Weakest link only, inside the need being worked. When the core is a wall, an idea round opens on it (`ra_ideas.py open --need N-01 --wall --tried "..."`) instead of a side job.
4. **Option sweep, then race**: ≥ 3 approach **families** for that link, raced cheaply on the same real data; each spike prints `RA_SCORE=`. A numeric stop rule (`ra_gate.py stop-rule --metric --target --min-gain`) and a paper ceiling per family (`ra_gate.py ceiling`) are registered **before** building.
5. **Plateau = switch, not tweak**: the scoreboard locks a flat approach; only a fresh subagent's cold review unlocks it.
6. **Graduate, use, repeat**: `PROVEN` needs an `--unseen` round at target and the user's sign-off; the next weakest link starts the next generation.

**Telling the user**: `ra_gate.py tell` prints where the idea stands in plain words (the idea, the core, what works, what is missing, what just happened, what is next); `tell --technical` adds ids, scores and paths. Every hypothesis report carries a `Plain summary` line that `tell` reads from, and a short reminder is shown before the manager talks to the user.

**Autonomy contract**: the user owns the vision, the invariants and sign-off. Everything else is decided and recorded (`ra_gate.py decide` → `research/DECISIONS.md`); the user's **lasting rules** are kept apart, in their own words (`ra_gate.py directive` → `research/DIRECTIVES.md`). That file is not a chat log: each entry must say what it requires from now on (`--rule`), and questions, reactions and one-time tasks are not recorded. `ra_gate.py board` prints the live lab board; `ra_gate.py resume` picks an existing run back up.

---

## The 8-Stage RA State Machine (When Running Full `/research-anything`)

Every full R&D track is deterministically governed by [`scripts/ra_gate.py`](./scripts/ra_gate.py):

```text
[STAGE 0: INTAKE_AND_SYNC] (/ra-talk)
  ├── Mandatory Pre-Question Search Gate (ra_gate.py check-question)
  ├── Frontier Grilling & Shared Language -> GLOSSARY.md, VISION_AND_MISSION.md & INVARIANTS.md
  ├── [Optional] R&D Crawler Suite (ra_crawler.py: 1. Skills -> 2. Papers -> 3. Data)
  └── Self-Forging Project Skill, .py Hooks & Review Agent (ra_forge.py)
       │
       ▼
[STAGE 1: WORKFLOW_AND_CONTEXT_MAPPING] (/ra-workflow-map & /ra-context-fork) ◄─┐
  ├── Full -N to +N hop trace & blast radius in research/WORKFLOW_MAP.md        │
  ├── Prove Culprit vs. Innocent Victim -> Lock PROTECTED_WORKING nodes         │
  ├── Lock Existing Behavioral Contracts (BC-001, BC-002...)                    │
  └── Create Read-Once Shared Context Snapshot (ra_context_harness.py create)   │
       │                                                                        │
       ▼                                                                        │
[STAGE 2: HYPOTHESIS_FORMULATION] ◄─────────────────────────────────────────────┤
  └── Culprit proof, Pre-Edit Justification & math formulation (REPORT.md)      │
       │                                                                        │
       ▼                                                                        │
[STAGE 3: SANDBOX_PROTOTYPE & CONTEXT FORKING] (/ra-context-fork)               │
  ├── Quarantined prototype inside research/sandbox/Hxxx_<slug>/                │
  ├── Fork shared snapshot to Subagents (opencode / claude / codex / agy)       │
  ├── 1-Concurrency Baton Relay + Return Baton with Subagent Report             │
  ├── Wire deployment telemetry via RALogger (ra_log_engine.py inject-sdk)      │
  └── Cryptographic SHA-256 sealing of legitimate AXIOMATIC_PRIMITIVES          │
       │                                                                        │
       ▼                                                                        │ (If FALSIFIED:
[STAGE 4: ADVERSARIAL_BREAK_TEST & REAL .LOG TELEMETRY] (/ra-log-verify)        │  Quarantine to
  ├── Execute real workflow under OS Watchdog (ra_log_engine.py run)            │  research/graveyard/,
  └── Audit .log for [PASS]/[DECISION]/[STUCK]/[FAIL] & BC-xxx contracts        │  log Self-Learning,
       │                                                                        │  keep main codebase
       ▼                                                                        │  100% clean, & loop
[STAGE 5: ANTI_CHEESE_AND_VISUAL_REALITY_AUDIT] (/ra-anti-cheese & /ra-visual)  │  up to 5x autonomously)
  ├── AST + regex scan for lookup tables, band-aids & axiom tampering           │
  └── User-Eyes Visual & Provided-Asset Fit Gate (ra_visual_audit.py)           │
       │                                                                        │
       ▼                                                                        │
[STAGE 6: LAB_REPORT_AND_LEARNING] ─────────────────────────────────────────────┘
  └── Provenance log (who/what/when) + Self-Learning triad (Issue:Workflow:Found)
       │
       ▼ (Only when PROVEN & Cheese-Free)
[STAGE 7: GRADUATION_REVIEW (Mandatory User Sign-Off)]
  ├── Run project_harness.py check-all & cold-eyes ra-reviewer audit
  └── Present Lab Report & wait for explicit User Sign-Off before merging
```

---

## CLI Reference (The Deterministic Python Engines)

All engines work both in **Standalone / Partial Mode** (`--hypothesis STANDALONE`, auto-initializing `research/` lazily when needed) and in **Full 8-Stage Mode**:

### 1. `ra_gate.py` — State-Machine, Pre-Question & Workflow Snapshot Gatekeeper
```bash
# Mandatory Pre-Question Gate: scan GLOSSARY.md, reference/, assets/, docs/, and REFERENCES_INDEX.md
python scripts/ra_gate.py check-question --workspace .

# Stamp Stage 1 Workflow Map with tracked file hashes and PROTECTED_WORKING functions (auto-inits research/)
python scripts/ra_gate.py map-context --workspace . --agent "MAIN_ORCHESTRATOR" \
  --files "bot_pipeline.py" --protected "bot_pipeline.py:func_a_summon"

# Refresh context: print current stage, workflow staleness, protected nodes, BC-xxx, and INV-xxx
python scripts/ra_gate.py status --workspace .

# Start a new hypothesis, seal axioms, advance, conclude, or graduate
python scripts/ra_gate.py new-hypothesis --workspace . --id H001 --slug "retry_fix" --agent "MAIN_ORCHESTRATOR"
#   one open at a time; add --brick while INVENTORY.md says NOT BUILT; --user-approved "<words>" parks the open one
#   on a lab add --ideas R001 (a registered idea round) or --user-idea "<the user's exact words>" (see section 7)
#   on a lab add --serves N-01[,N-04] (the need(s) of INVENTORY.md section 0 it serves); off the core also --because "<why the core cannot move without this, now>" (20+ chars)
python scripts/ra_gate.py seal-axioms --workspace . --file "src/axioms.py"   # sandbox paths are refused
python scripts/ra_gate.py advance --workspace .
python scripts/ra_gate.py conclude --workspace . --verdict PROVEN \
  --issue "Upstream retry recovery cleared session dispatch ledger" \
  --workflow "User blamed downstream consumer func_a_summon; 2-hop trace isolated func_c" \
  --found "Transient retry state and session-once dispatch ledgers must remain orthogonal"

# Product loop & lab manager (v1.4 / v1.5)
python scripts/ra_gate.py stop-rule --workspace . --component "tile_reader" --purpose "..." --success-criteria "..." \
  --metric "checkpoint_pass_rate" --target 0.9 --min-gain 0.02 --max-rounds 2 --if-never-works "ocr" \
  --scorer bench/score_tiles.py data/heldout/   # sealed ruler: runs refused once it changes
python scripts/ra_gate.py ceiling --workspace . --approach "template_match" --estimate 0.6 --basis "39-point hand test"
python scripts/ra_gate.py status --workspace . --scoreboard          # hand to a FRESH subagent when locked
python scripts/ra_gate.py cold-review --workspace . --file "research/hypotheses/H001_x/COLD_REVIEW_1.md" --reviewer "cold-1"
python scripts/ra_gate.py review --workspace . --file "research/reviews/REVIEW_1.md"   # DECISION / LESSON / NEXT
python scripts/ra_gate.py decide --workspace . --what "..." --why "..." --alternatives "a; b"   # waiving a gate needs --user-approved
python scripts/ra_gate.py directive --workspace . --quote "it has to run offline" --rule "No part may need a network connection" --source "chat 2026-11-08"   # lasting rules only
python scripts/ra_gate.py board --workspace .                        # live lab board
python scripts/ra_gate.py resume --workspace .                       # pick an existing run back up
python scripts/ra_gate.py tell --workspace .                         # where the idea stands, in plain words for the user (add --technical for ids and scores)

# Safety harness (v1.6): other agents, the delete door, OpenCode rules
python scripts/ra_gate.py allow-agent --workspace . --agent "opencode:llamacpp/qwen3.8-flash-next"   --quote "to use opencode qwen 3.8 flash as one of your subagent" --source "chat 2026-11-11"   --answers research/answers/before-other-agent_1.md        # grants -> research/AGENT_PERMISSIONS.json
python scripts/ra_gate.py revoke-agent --workspace . --agent "opencode:llamacpp/qwen3.8-flash-next"
python scripts/ra_gate.py opencode-rules --workspace .       # retryable refresh of .opencode/opencode.jsonc deny rules
python scripts/ra_gate.py remove --workspace . --path research/sandbox/H001_x/old.py   --answers research/answers/before-delete_1.md              # moves to research/.trash/<stamp>/ + MANIFEST.json
```

### 2. `ra_context_harness.py` — Multi-Platform `/fork` Controller, Baton & Handoff Engine
```bash
# Create a shared Read-Once context snapshot (BASE_FRAMEWORK, WORKFLOW_SLICE, or TASK_EPHEMERAL)
python scripts/ra_context_harness.py create --workspace . \
  --id "SNAP_WORKFLOW" --tier "WORKFLOW_SLICE" \
  --files "bot_pipeline.py" --summary "Compiled -2 to +2 hop workflow map and BC-001/BC-002 contracts"

# Fork the shared snapshot to Subagent_A, then dispatch the brief with your own harness's native sub-agent tool
# (other harnesses and CLI forms need `ra_gate.py allow-agent` with the user's words)
python scripts/ra_context_harness.py fork --workspace . \
  --snapshots "SNAP_WORKFLOW" --subagent "Subagent_A" --task-type "REAL_RD" \
  --task "Build isolated prototype in research/sandbox/H001_retry_fix/ and wire RALogger"

# Return the 1-concurrency baton once Subagent_A's report has its `## Handover answers` (auto-evicts hash-drifted snapshots)
python scripts/ra_context_harness.py return-baton --workspace . --subagent "Subagent_A" --status COMPLETED \
  --report-file "research/context_snapshots/reports/REPORT_Subagent_A.md"

# Write a portable session handoff document (for when the user switches harness or directory)
python scripts/ra_context_harness.py handoff --workspace . \
  --focus "Verify edge-case retry sequences" \
  --summary "Mapped workflow and isolated func_c ledger clear bug" \
  --suggested-skills "ra-systemic-debug" "ra-log-verify"
```

### 3. `ra_log_engine.py` — Production `.log` Spine, OS Watchdog & Flow Auditor
```bash
# Inject zero-dependency RALogger SDK (python, js, ts, or php)
python scripts/ra_log_engine.py inject-sdk --workspace . --lang python --dest "research/sandbox/STANDALONE"

# Run real workflow under a hard OS watchdog timer (defaults to --hypothesis STANDALONE)
python scripts/ra_log_engine.py run --workspace . --timeout-sec 60 --cmd "python app.py"

# Audit the generated .log file for [PASS]/[DECISION]/[STUCK]/[FAIL], variable deltas, and BC-xxx contracts
python scripts/ra_log_engine.py audit --workspace .
```

### 4. `ra_visual_audit.py` — User-Eyes Visual, Provided-Asset & Container-Fit Gate
```bash
# Scan provided workspace/sandbox assets, native WxH/aspect ratios, unused assets, and broken asset paths
python scripts/ra_visual_audit.py scan-assets --workspace .

# Initialize & audit User-Eyes Visual + Provided-Asset Fit Reality (verifies assets, dimensions & entropy >= 2.2)
python scripts/ra_visual_audit.py init --workspace .
python scripts/ra_visual_audit.py audit --workspace .
```

### 5. `ra_cheese_audit.py`, `ra_forge.py` & `ra_crawler.py` (Optional On-Demand Crawler)
```bash
# Scan code for axiom tampering, lookup tables, hardcoded branches, and band-aid exception swallowing
python scripts/ra_cheese_audit.py --workspace . --files "bot_pipeline.py"

# Forge project-local skill, research/harness/project_harness.py, .claude/settings.local.json hooks, & ra-reviewer
python scripts/ra_forge.py --workspace . --name "bot-pipeline" --domain "stateful-dispatch-pipeline"

# [Optional / On-Demand] Crawl domain skills (installed project-locally), papers, or benchmark test vectors
python scripts/ra_crawler.py skill --workspace . --query "game-development"
python scripts/ra_crawler.py paper --workspace . --query "monotonic state lattice"
python scripts/ra_crawler.py data --workspace . --query "json-test-suite"
```

### 6. `ra_evolve.py` — Improve a Chosen Winner With OpenEvolve (Optional)
```bash
# Needs: pip install openevolve, and the user's grant for the mutator model
python scripts/ra_gate.py allow-agent --workspace . --agent "api:<model>" --quote "<the user's exact words>" --source "<when>"

# Copy the winner, write the scorer wrapper + config, score the original on seen and unseen data
python scripts/ra_evolve.py init --workspace . --name speedup --program solver.py \n  --score-cmd "python bench.py --data seen {program}" --unseen-cmd "python bench.py --data heldout {program}" \n  --model "api:<model>" --api-base "http://127.0.0.1:8080/v1" --lower-is-better

# Evolve (long job), then the exam: IMPROVED / OVERFIT / NO_GAIN / BROKEN / REJECTED in EXAM.md + best.diff
python scripts/ra_evolve.py run --workspace . --name speedup
python scripts/ra_evolve.py exam --workspace . --name speedup
```

### 7. `ra_ideas.py` — Idea Rounds and Attacks (No User in the Loop)
```bash
# Open a round: CONTEXT.md from the records, one brief per worker (1 to 3 mutators; the critic is none of them)
python scripts/ra_ideas.py open --workspace . --slug same-kind --question "how do we make <this part of the idea> work?" \
  --mutators mut-a mut-b --critic crit-a [--seed "<the user's words>"] [--component tile_reader]

# Dispatch each worker fresh: native sub-agent tool with its name as the description, or a snapshot-free fork
python scripts/ra_context_harness.py fork --workspace . --ideas R001 --subagent mut-a

# Check the workers' files, record the ranked survivors (one DECISIONS.md entry; the workers' review meeting)
python scripts/ra_ideas.py register --workspace . --round R001     # --accept-shortfall: keep fewer than 3 survivors
python scripts/ra_ideas.py open --workspace . --round R001 --again --mutators mut-c --critic crit-b   # second pass

# The core is a wall: a round on that need, with what was tried (the facts of its concluded hypotheses go in CONTEXT.md)
python scripts/ra_ideas.py open --workspace . --need N-01 --wall --tried "<what was tried and where it stopped>"   --mutators mut-a mut-b --critic crit-a      # --need alone is an ordinary round on that need; new-hypothesis --ideas then serves it

# Start a hypothesis from the round's survivors, or from the user's own words
python scripts/ra_gate.py new-hypothesis --workspace . --id H002 --slug same_kind --ideas R001
python scripts/ra_gate.py new-hypothesis --workspace . --id H002 --slug same_kind --user-idea "<the user's exact words>"

# List rounds, or abandon the open one
python scripts/ra_ideas.py show --workspace .
python scripts/ra_ideas.py close --workspace . --round R001 --reason "asked two questions at once"

# Attack one existing file with a fresh critic (no round, no gate), then hold its critique to the kill rules
python scripts/ra_ideas.py attack --workspace . --target PLAN.md --slug cache-plan --critic crit-x
python scripts/ra_ideas.py attack --workspace . --check research/ideas/CRITIQUE_cache-plan.md
```

---

## Safety Harness (v1.6)

- **Identity**: records hold the agent's real `harness:model`; `--agent` is only a claim (a warning shows when they differ).
- **Other agents**: your own harness's native sub-agent tool is free only on your own model (no `model=` override). Other models, CLI forms (`claude -p`, `opencode run`, even your own harness's) and other harnesses need `ra_gate.py allow-agent` with the user's exact words, naming that agent. A grant for one model covers only that model; a harness-wide grant (`--agent opencode`) needs words saying any model is fine.
- **Delete door**: `ra_gate.py remove` moves to `research/.trash/` with a manifest; its answers must name every path it removes. The Claude Code hook blocks shell deletes (also behind `timeout`, `nice`, `env`, `sudo`, `stdbuf`, `nohup`, `time`, `builtin`, `command`), `git checkout .` / `git rm` / `git restore`, moves of a protected record or out of the workspace, other agent CLIs and encoded commands. The OpenCode forge writes deny rules to `.opencode/opencode.jsonc`.
- **Templates**: `resources/injections/*.md`, shown at remind and answer levels. Answer gates sit on review, return-baton, graduate, allow-agent and remove. Each answers file approves one gate only. A worker dispatched with the native tool must still answer the handover questions (in its report, or under `## Handover answers (<worker>)` in the review).
- **Idea rounds (a limit)**: `ra_ideas.py register` checks that every named worker has a recorded hand-back newer than its pass and that the critic is none of the mutators. It checks worker names and records, not authorship: no script can prove who typed a file.

- **Need map (a limit)**: `new-hypothesis --serves` records which need a hypothesis claims to serve and does not verify the claim. The board's `last worked` and `MAP MISMATCH` lines are what show a false one.

### What the OpenCode rules do not cover

OpenCode has no pre-tool hook, so its lane is glob rules only (best-effort). Known gaps:

- **Moves**: only moves naming a protected record are denied (`mv *DECISIONS.md*`, `research/graveyard`, ...). `mv x ../x.bak`, `Move-Item x C:\tmp` of any other file, copy-then-delete, `robocopy /MOV` and `xcopy` pass.
- **Wrappers**: prefixes other than `timeout`, `nice`, `env`, `stdbuf`, `nohup` and `sudo` (and behind those only `rm` / `rmdir`); `xargs sh -c`, `watch`, `Start-Process`, `& { }` blocks, `Invoke-Expression "..."` and `-EncodedCommand`.
- **Inside a shell string** (`bash -c`, `cmd /c`, `pwsh -c`) a delete word or agent CLI is caught only where it starts a word, after a space or a quote: `bash -c "x;rm y"` passes.
- **Interpreters** other than Python, Node and Bun one-liners (`perl -e unlink`, `ruby -e`, `php -r`), and deletes written into a script file that is then run.
- **Discovery** by listing install folders (`ls ~/AppData/Roaming/npm`) has no rule, and `type <cli>` is not denied (`type` is `Get-Content` in PowerShell). The Claude hook blocks both.
- **`git checkout <path>`** without `--` passes (a bare name may be a branch).
- **Sub-agent model**: OpenCode's native `subagent` tool takes any `model=`, and neither a permission action nor an agent's configured `model` pins it (verified live on 2.2.7: an agent configured with one model still ran the model passed in). RA can only detect it: `status`, `board` and `resume` print `[RA] UNAPPROVED MODEL USED: <model> in sub-session <id>` for any sub-session on a model that is neither yours nor granted, and log it once in `LAB_LOG.md`.
- **Model catalogue**: the Code Mode `tools.opencode.models` call is denied (action `opencode_models`, verified live), and so are `opencode models`, `opencode providers` and `opencode auth`. Reading OpenCode's own config files with the read tool is not.
- **Move one-liners**: `shutil.move`, `os.rename` / `os.replace` and Node `renameSync` inside `python -c` / `node -e` are denied; `from shutil import move; move(a, b)`, an aliased module and a script file pass.
- **Env prefixes**: OpenCode keeps `X=1` in front of the command (verified live), so `X=1 rm x` and `X=1 <agent cli>` get their own deny rules; `RA_WORKER=<name> <cli> ... -m <granted model>` (the form `fork` prints) is allowed.
- **Granted models**: an `allow-agent` grant naming a model allows only direct launches that pass it (`-m <model>`, `--model "<model>"`); a shell-wrapped launch (`bash -c "<cli> ... -m <model>"`) stays denied. The glob matches the model string anywhere in the command, so a prompt containing `-m <granted model>` (`... run "do -m <model> now"`) passes and runs the default model; the Claude hook reads only the first `-m`.
- **Shared model words**: a grant quote is checked word by word, so one distinguishing word covers every model that has it ("opencode gpt" covers any gpt model).
- **Hook move calls**: the Claude hook classifies `shutil.move`, `os.rename` and `os.replace` one-liners, not `Path(...).rename(...)` or `from shutil import move`.
- **Over-blocks**: `git restore --staged x`, a path whose last part is exactly an agent name (`ls src/claude`), a delete word starting a word inside a shell string (`bash -c "echo rm me"`), and any `=` before a separate `rm` or agent-CLI word (`make A=1 rm x`, `npm test --x=1 claude`) are denied. Searches and commits (`grep`, `egrep`, `rg`, `git grep`, `git log`, `git commit`, `findstr`, `Select-String`, `sls`) are allowed last, so `grep --include=*.md opencode` and `git commit -m "a=b rm x"` pass; `rg --pre`, `git grep -O` / `--open-files-in-pager` and command substitution (`$(` or a backtick) inside those heads are denied last, so they cannot run a denied program. `git log --ext-diff` / `--textconv` and `git commit` hooks can run configured programs, and RA does not deny them.

### Changelog

- **1.7.0 (unreleased)**: No side doors. A real run walked around every lock without tripping one: it kept opening new hypotheses, rewrote its bench after misses, ran rounds from Stage 1, and waived gates with `decide`. Now: one open hypothesis at a time (leaving = FALSIFIED, parking = the user's words); `--brick` while the brick is NOT BUILT; `stop-rule --scorer` seals the ruler and runs are refused once it changes; scored rounds only from Stage 3 and only on the open hypothesis; every run keeps its output (`run_<stamp>.out.txt`) and a silent run is a FAIL; a report-only cheese scan on every scored round (shown on the board); `decide` needs `--user-approved` to waive a gate; the Stage 3 gate accepts reviewed native workers; the manager hook no longer blocks on `>` inside quotes, `>=`, `$var` targets or Windows backslash paths.
  - **Idea rounds** (`ra-brainstorm`, `ra-critical-thinking`; 12 → 14 skills): RA now makes ideas, not only tests them, with no user in the loop. The user's idea stays fixed and the route to it mutates: `ra_ideas.py` has fresh mutators list what already exists and bend it into routes, and a different fresh critic attacks every route; a kill cites something and says what would have to exist. On a lab, `new-hypothesis` needs `--ideas R00n` (pre-fills the Option Sweep) or `--user-idea`; map and debug workspaces are exempt. `ra_ideas.py attack` puts one plan or result in front of a fresh critic, with no gate.
  - **Map, compass and plain words**: `research/INVENTORY.md` section 0 is a need map (each need HAVE / PARTLY / MISSING, the core marked from the user's own words); on a lab `new-hypothesis --serves` says which need a hypothesis serves, off-core work needs `--because`, a third off-core one in a row is refused, and the board shows each core need and when it was last worked; a core that is a wall opens `ra_ideas.py open --need N-01 --wall --tried "..."`; `ra_gate.py tell` prints the state in plain words for the user (`--technical` adds the detail) and every report carries a `Plain summary`.
  - **Directives are rules, not a chat log**: the agent was recording nearly everything the user said. `ra_gate.py directive` now needs `--rule` (what every later session must or must not do) and takes 300 characters of quote at most; the board no longer shows a running count, and nothing tells the agent that only recorded words count. Existing `DIRECTIVES.md` files still read as before.
- **1.6.0**: Safety harness. Real-identity resolution, `allow-agent` / `revoke-agent` / `opencode-rules`, the `remove` delete door with `.trash`, Claude Code hook blocks (shell deletes, agent CLIs, encoded commands; PowerShell matchers), OpenCode deny rules, injection templates with answer gates. The platform command catalogue is no longer advertised to agents. Claude Code workers are told apart from the manager by their own transcript. The OpenCode lane is best-effort: see "What the OpenCode rules do not cover" above. A grant's quote must name the agent (harness and model); a model grant covers that model only. OpenCode identity falls back to the newest assistant message when the session has no model column. CLI workers carry `RA_WORKER`. Forge writes the delete door into `AGENTS.md`.

---

## Credits & Built On

- **[OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve)** (Apache-2.0): the evolution engine behind the optional `ra-evolve` skill (LLM mutation, MAP-Elites, island populations). RA calls it as an installed package and does not copy its code.
- **[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)** (Google DeepMind): the original idea OpenEvolve implements.

## License

Released under the [MIT License](./LICENSE).

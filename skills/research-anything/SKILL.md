---
name: research-anything
description: >-
  First-principles autonomous R&D (Research & Development) and invention engine
  (RA) for zero-shot, zero-day, and brand-new algorithms, neural networks,
  architectures, frameworks, encryption, games, hardware/CPU layouts, materials,
  shapes, and complex systems. Enforces a strict Scientific Method state machine,
  autonomous domain Skill/Paper/Data crawling, custom project-local Skill +
  multi-harness `.py` hooks + Review Agent generation, full multi-hop workflow
  and blast-radius mapping before edits, innocent-function protection,
  adversarial breaking-case validation, anti-cheese axiom locking, clean-slate
  sandbox quarantine, root-cause pipe-replacement recovery, a ground-truth
  library firewall, and a zero-repeat question policy. Use whenever inventing
  novel mechanisms or building R&D projects where standard boilerplate fails.
metadata:
  short_name: RA
  version: "1.7.0"
hooks:
  SessionStart:
    - hooks:
        - type: command
          shell: bash
          timeout: 10
          command: 'p=$(command -v python || command -v python3) || exit 0; for d in "$CLAUDE_PLUGIN_ROOT" "$CLAUDE_SKILL_DIR" "$CLAUDE_PROJECT_DIR/.claude/skills/research-anything" "$HOME/.claude/skills/research-anything"; do [ -f "$d/scripts/ra_hooks.py" ] && exec "$p" -I "$d/scripts/ra_hooks.py" session-start; done; exit 0'
  UserPromptSubmit:
    - hooks:
        - type: command
          shell: bash
          timeout: 10
          command: 'p=$(command -v python || command -v python3) || exit 0; for d in "$CLAUDE_PLUGIN_ROOT" "$CLAUDE_SKILL_DIR" "$CLAUDE_PROJECT_DIR/.claude/skills/research-anything" "$HOME/.claude/skills/research-anything"; do [ -f "$d/scripts/ra_hooks.py" ] && exec "$p" -I "$d/scripts/ra_hooks.py" prompt; done; exit 0'
  PreToolUse:
    - matcher: "Agent|Task|Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell"
      hooks:
        - type: command
          shell: bash
          timeout: 10
          command: 'p=$(command -v python || command -v python3) || exit 0; for d in "$CLAUDE_PLUGIN_ROOT" "$CLAUDE_SKILL_DIR" "$CLAUDE_PROJECT_DIR/.claude/skills/research-anything" "$HOME/.claude/skills/research-anything"; do [ -f "$d/scripts/ra_hooks.py" ] && exec "$p" -I "$d/scripts/ra_hooks.py" pre-tool; done; exit 0'
  PostToolUse:
    - matcher: "*"
      hooks:
        - type: command
          shell: bash
          timeout: 10
          command: 'p=$(command -v python || command -v python3) || exit 0; for d in "$CLAUDE_PLUGIN_ROOT" "$CLAUDE_SKILL_DIR" "$CLAUDE_PROJECT_DIR/.claude/skills/research-anything" "$HOME/.claude/skills/research-anything"; do [ -f "$d/scripts/ra_hooks.py" ] && exec "$p" -I "$d/scripts/ra_hooks.py" post-tool; done; exit 0'
  SubagentStop:
    - hooks:
        - type: command
          shell: bash
          timeout: 10
          command: 'p=$(command -v python || command -v python3) || exit 0; for d in "$CLAUDE_PLUGIN_ROOT" "$CLAUDE_SKILL_DIR" "$CLAUDE_PROJECT_DIR/.claude/skills/research-anything" "$HOME/.claude/skills/research-anything"; do [ -f "$d/scripts/ra_hooks.py" ] && exec "$p" -I "$d/scripts/ra_hooks.py" subagent-stop; done; exit 0'
---

# RA — Research Anything (Super-Skill & Composable Suite)

> **Paths:** `${CLAUDE_SKILL_DIR}` is this skill's folder; `<RA_DIR>` in `references/` means the same folder: `${CLAUDE_SKILL_DIR}`. If your harness leaves `${CLAUDE_SKILL_DIR}` unfilled, use the folder this SKILL.md is in.

Use **RA (`research-anything`)** as either the **Full 8-Stage Autonomous R&D Super-Skill** OR invoke any of its **Composable Partial Skills** when you only need one part of the workflow (such as just talking through a project, mapping a multi-hop workflow, or fixing a hard bug from root cause without band-aids):

| Mode / Skill | When to Use | How It Runs |
| :--- | :--- | :--- |
| **`/ra-ask`** *(Router)* | Not sure which partial skill or flow fits your current situation. | Routes you to the right partial or full RA flow. |
| **`/ra-talk`** *(Conversation Only)* | **Just want to talk through the project**, sharpen a design, or align on domain language (`GLOSSARY.md` + `VISION_AND_MISSION.md`) without writing code yet. | Runs `ra_gate.py check-question`, then calls `"ra-grilling"` and `"ra-domain-modeling"`. |
| **`ra-systemic-debug`** (`/ra-debug`) | **Something is broken/slow**: diagnose and fix from root cause (`Symptom != Culprit`, `-N` to `+N` hop trace, real `.log` loop, **zero band-aids**). | Runs the 6-phase systemic root-cause debugger without forcing all 8 R&D stages. |
| **`ra-workflow-map`** (`/ra-map`) | **Only map context & blast radius**: trace `-N` to `+N` hops, lock `PROTECTED_WORKING` functions and `BC-xxx` behavioral contracts in `WORKFLOW_MAP.md`. | Runs Stage 1 mapping & SHA-256 file stamping (`ra_gate.py map-context`). |
| **`ra-context-fork`** (`/ra-fork`) | **Read-Once $\rightarrow$ Fork-Many snapshots, 1-concurrency baton, or portable `/handoff`** across **OpenCode**, **Claude Code**, **Codex**, and **Antigravity/Gemini**. | Drives `ra_context_harness.py` (`create`, `fork`, `return-baton`, `handoff`, `evict`). |
| **`ra-log-verify`** (`/ra-log`) | **Verify in the real environment via `.log` telemetry** (no 30-minute synthetic unit-test marathons). | Wires `RALogger` and runs `ra_log_engine.py run` + `audit`. |
| **`ra-visual-audit`** (`/ra-visual`) | **Verify real UI screenshots & provided-asset fit** (catch ignored assets, broken paths, or stretched aspect ratios). | Runs `ra_visual_audit.py scan-assets`, `init`, and `audit`. |
| **`ra-anti-cheese`** (`/ra-cheese`) | **Seal axioms, scan for hardcoded lookup tables/band-aids, or forge project hooks & `ra-reviewer`**. | Runs `ra_cheese_audit.py` and `ra_forge.py`. |
| **`ra-evolve`** (`/ra-evolve`) | **Improve a chosen winner** that has a fast scorer: evolve it with [OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve), then check it on unseen data. Never for research. | Runs `ra_evolve.py init`, `run`, `exam` (needs `pip install openevolve`). |
| **`ra-brainstorm`** (`/ra-brainstorm`) | **Need approaches, without the user**: an idea round. The user's idea stays fixed; fresh workers list what already exists and bend it (flip, merge, remove, steal, extreme) into routes to it, and a separate critic attacks them. The survivors become the Option Sweep. | Runs `ra_ideas.py open`, `register`, then `ra_gate.py new-hypothesis --ideas R00n`. |
| **`ra-critical-thinking`** (`/ra-critical-thinking`) | **Attack an idea, plan or result, without the user**: per claim what it assumes, what kills it, the cheapest test, its nearest twin. A kill cites something and says what would have to exist; it never ends at "this cannot work". | The critic of an idea round, or `ra_ideas.py attack` on one file (no gate). |
| **`research-anything`** *(Full Super-Skill)* | **Full 8-Stage zero-shot invention, novel algorithm/architecture/game/hardware R&D**. | Drives the complete `STAGE_0` $\rightarrow$ `STAGE_7` state machine via `ra_gate.py`. |

Standard AI coding fails on novel inventions and complex systems because models read only surface data, fix 1-hop symptoms without checking the downstream blast radius, mutate innocent working functions, pattern-match against training data ("boilerplate reflex"), write useless happy-path unit tests, slap duct-tape band-aids over bugs, or sneak hardcoded data ("cheese") into the system when stuck. **RA overrides those reflexes with a strict, state-machine-enforced Scientific Method.**

---

## Core Mindset: The Scientist Protocol

1. **Whole-Context & Multi-Hop Understanding Before Action**: Never read only *what* the user wants and skim surface data or immediate neighbors. Map the entire end-to-end workflow, state lifecycle, and multi-hop blast radius before proposing any edit or new function.
2. **Anti-Boilerplate & First-Principles Invention**: Never force textbook templates onto a novel idea whose connections and mechanics differ. Derive equations, data structures, state transitions, and geometries directly from the raw constraints of the user's idea.
3. **Disproving a Hypothesis IS Progress**: Writing a hypothesis that turns out to be wrong is not a failure—provided you prove *why* it failed with trusted empirical data. Falsification narrows the search space.
4. **"Unsolvable" = Signal to Invent**: Hitting a wall where known techniques fail is not a stopper. It is the trigger to hypothesize a new mathematical function, transformation, state machine, or representation and test toward it.
5. **Truth Over Speed**: Looping across multiple hypotheses to discover a genuine, mathematically/structurally sound mechanism always beats writing fragile or faked code in one pass.

---

## The Product Loop (Read First — Every Stage Serves This)

A new product is not one guess tested in isolation. The **vision stays fixed; the architecture evolves in generations** (a wired phone → a brick → a handheld → a full screen). Every generation is a working thing, and its biggest limit drives the next one.

1. **Map what the idea needs, then take stock** (`research/INVENTORY.md`). First the **need map**, section 0: every part, function, data and method the idea needs, each marked HAVE, PARTLY or MISSING, and the **core** marked `CORE`. The user has already told you what the core is, in their directives and their vision: read it from their words, mark it, and put those words on the row (`From`). Do not ask the user to name it again; a need with none of their words behind it cannot be marked `CORE`. Then take stock: list every asset, dataset, dump and tool already provided, and open them. Never build from scratch what is already on disk.
2. **Triage known vs. unknown**: split the product into parts. A KNOWN part reuses a proven solution only with evidence it fits *this* project ("looks similar" is the boilerplate reflex). UNKNOWN parts get R&D.
3. **Brick first**: get the crudest end-to-end version running before polishing any part. A perfect part inside a product that has never run end to end is wasted work.
4. **The core first**: work the core need. Support work (a need marked `for N-xx`, a bench, a tool) only when the core cannot move without it right now, and say so (`--because`). The weakest-link rule applies inside the need being worked: run the brick, measure it, and work on the one part of that need that limits it most. When the core is hard, that is the work: open a wall round (`ra-brainstorm`), not a side job.
5. **Option sweep, then race**: for that link, list approaches from ≥ 3 different families (e.g. recognising an item: template/pixel match, OCR, a detector model, reading game data, tapping the UI to ask). Race the promising ones cheaply on the same real data against a baseline. Pick on numbers. The sweep rows come from an idea round (`ra-brainstorm`) that looks for routes to the user's idea, never from the manager alone.
6. **Plateau = switch, not tweak — enforced by the scoreboard**: every `ra_log_engine.py run` is a round, and the program prints `RA_SCORE=<number>`. The engine **locks all further runs** of the hypothesis when progress stops: 3 rounds without a score, 2 rounds below the minimum gain, or the per-approach round cap. Only a **fresh subagent** (no history; given `INVENTORY.md`, REPORT Section 3 and `ra_gate.py status --scoreboard`) can unlock it, by writing a `COLD_REVIEW_<n>.md` that ends in `VERDICT: CONTINUE | SWITCH | BRICK-FIRST`, registered with `ra_gate.py cold-review`. A main agent deep in a run anchors on its own attempts; fresh eyes don't.
7. **Graduate, use, repeat**: the winner graduates with the user's sign-off; the next weakest link starts the next generation. To squeeze a graduated winner that has a fast scorer, use `ra-evolve`: it improves, it never picks the approach.

**Red flags — stop and re-read this section:**
- Several hypotheses on the same part while the brick still doesn't run end to end.
- Every subagent brief "improves", "tracks" or "speeds up" the same reader, model or heuristic.
- A simpler or older solution scores better than yours, and you keep going.
- A provided asset folder that nothing in the code reads.
- Runs that print no `RA_SCORE` — activity you can't tell apart from progress.
- An Option Sweep the manager wrote alone.
- Two hypotheses in a row that did not serve the core.
- A ruler rebuilt while the thing it measures does not exist.
- A brick that does not run through the core.

---

## Autonomy Contract: Decide, Don't Ask

RA runs like an R&D department, not a help desk. **The user owns the vision, the invariants and the final sign-off. Every other choice is yours**: which approaches to race, architecture, data, tooling, test sets, file layout, when to switch.

- **Decide and record**: `ra_gate.py decide --what "<decision>" --why "<reason>" --alternatives "<a; b>"` writes it to `research/DECISIONS.md`, then keep going. A decision you can reverse is never a question for the user.
- **Facts are your job**: answer them from disk (`ra_gate.py check-question`), the code, the assets, or by running an experiment — never by asking.
- **Ask the user only when**: (a) a choice would change `VISION_AND_MISSION.md` or break an `INVARIANTS.md` rule; (b) a wall round also ended with nothing surviving. When the Option Sweep is exhausted or 5 hypotheses in a row were falsified on a core need, open the wall round first (`ra_ideas.py open --need N-01 --wall --tried "<what was tried and where it stopped>"`); only if it too leaves nothing, ask, and bring its build targets with the question; (c) an action is destructive or irreversible outside `research/`; (d) graduation sign-off. Then ask once, with your recommended answer.
- **"Should I try A or B?" is never a question** — race both and report the scoreboard.
- **No fake work**: a fix you can't score, a retry with a tweak, or a re-run of the same idea under a new name is not progress. The scoreboard and the plateau lock exist to catch exactly that.
- **No side doors (gate-enforced, v1.7)**: every lock guards the end of a path, so leaving sideways is closed too.
  - **One open hypothesis.** `new-hypothesis` is refused while another is open. Leave by `conclude` (FALSIFIED counts toward the 5-fail stop) or reach PROVEN. Parking it needs the user's words (`--user-approved`).
  - **Brick first.** While `INVENTORY.md` says the brick is NOT BUILT, the next hypothesis is the brick (`new-hypothesis --brick`). A part first needs the user's words.
  - **Frozen ruler.** A numeric stop rule seals its scorer (`--scorer <bench script and data>`). Once it changes, runs are refused; a new ruler needs the user's words.
  - **Rounds from Stage 3, on the open hypothesis only.** Earlier, only `--initial-repro` runs, unscored. Every run keeps its output beside its log; a silent run is a FAIL.
  - **`decide` cannot waive a gate.** A decision that keeps a result under target, changes what the score counts, skips a review, or answers an outside DRIFTING/WRONG verdict needs `--user-approved`.

---

## Talking to the User

The user may not know how RA works inside. Before you tell them anything, run `ra_gate.py tell` (it prints their project's state in plain words; `tell --technical` adds ids, states, scores and paths).

- Say what changed for their idea first.
- Plain words first, then the real term once in brackets: the part that holds requests until the last one finishes *(a mutex)*.
- A number always comes with what it means: "it recognised 3 of 10 new cups", not a bare score.
- Bad news as plainly as good news.
- No stage numbers, hypothesis ids or scores unless they ask.

---

## The Lab: You Are the Manager, Subagents Are Workers

You are the **lab manager (lead orchestrator)**. Your job is to understand the whole thing, turn the user's idea into an aim, and run the department — not to do the bench work yourself.

- **You must understand the flow; workers need only their slice.** Give each worker a brief: the aim, its one task, the data and assets to use, and how its result will be scored. Dispatch, then wait.
- **Hands off the code.** The harness blocks the manager from writing any code file, wherever it lives (`research/sandbox/` included), through Edit/Write and through Bash redirects, `tee`, `sed -i`, `cp`/`mv`. Notes, reports and config under `research/`, `docs/`, `.claude/` and any `.md`/`.txt`/`.log` are yours. Delegate the rest. A one-off exception needs the user's words: `ra_gate.py manager-edit --file <f> --reason "<user quote>"`.
- **Every report gets a review meeting, and the next dispatch is blocked until it happens.** Write `research/reviews/REVIEW_<n>.md` answering: closer to the target? Does the trend reach it within budget? Is another approach better? Keep, switch, drop or restart? What did we learn? It must name every live approach (in backticks for names under 3 characters), quote at least one current score, and carry `DECISION: <family>: KEEP|SWITCH|DROP|RESTART`, `LESSON: …` and `NEXT: …` lines. Register it with `ra_gate.py review --file <f>`. Lessons go to `SELF_LEARNING.md` and come back in the next brief.
- **Judge by the trend toward the target, not by the last step.** Before building an approach, estimate its ceiling on paper: `ra_gate.py ceiling --approach <family> --estimate <x> --basis "<math / simulation / small test>"`. An approach whose ceiling can't reach the target is refused (unless it is a declared `--stepping-stone`). While racing, the engine projects each curve to the end of its budget and locks it for a fresh-eyes review when it can't get there. One noisy dip is not a failure; a curve that can't reach the target is.
- **The user's words vs. your own rules.** What the user says in chat binds you, written down or not. `research/DIRECTIVES.md` holds only their **lasting rules**: a sentence from the user that tells every later session what must or must not happen ("it has to run offline"). When they say one, record that sentence alone: `ra_gate.py directive --quote "<the sentence>" --rule "<from now on, what must or must not happen>" --source "<when/where>"`. Everything else they say goes where it is used: an idea or a need into the vision or the need map, a task for now ("skip that check today") into the work, and a question, an answer, a reaction or a go-ahead into your reply. Most messages hold no directive. Your own choices go through `ra_gate.py decide`; they are reversible suggestions, never law. Never write a rule into project docs that reads as if the user said it.
- **The lab board is the plan, not your memory.** `ra_gate.py board` shows the aim, the user's newest lasting rules, every approach (ceiling, best, projection, status), pending reviews, lessons and the next decision. In Claude Code this skill's own hooks (`scripts/ra_hooks.py`, active once the skill is invoked) push it into your context: on the first prompt of a session, after every compaction, on every prompt (as a summary), when a worker reports, and every 25 tool calls. Once `ra_forge.py` has run, the project's `.claude/settings.local.json` carries the same harness for every session there: the board at session start and after compaction, and the manager blocks as soon as this skill is invoked. Other harnesses get the board summary at the end of every RA script's output. When the board and your memory disagree, the board wins. (Runtime file: `research/.ra_hooks.json`.)
- **Picking up an existing project**: run `ra_gate.py resume`. Check rules found in the project's docs (one the user never said, in `research/DIRECTIVES.md` or in chat, is an AI suggestion; don't back-fill the file from docs or old chats), pull the in-flight hypothesis through the current gates, then do the NEXT DECISION without asking.

### Delegation Machinery (`/fork` Context Controlling & Snapshot Eviction)

To keep the manager's context from bloating and decaying during deep R&D:

1. **Delegation Relay**:
   - The manager compiles data, manages the state machine, controls context snapshots, distributes tasks, and waits for reports.
   - **Always Delegate (Even at 1-Concurrency)**: On local or single-concurrency setups where only 1 model runs at a time, use a strict **1-Concurrency Baton-Pass Relay**:
     `Main Agent prepares snapshot & task` $\rightarrow$ `Main Agent waits (idle)` $\rightarrow$ `Subagent runs alone, finishes report & pauses/stops` $\rightarrow$ `Main Agent wakes up, verifies report, and passes next baton`.
2. **Expect Subagents to Drift (Zero-Trust Supervision)**:
   - Never blindly trust a subagent's report. Verify every subagent deliverable with `project_harness.py check-all`, `ra_cheese_audit.py`, and the forged `ra-reviewer` agent.
3. **Prevent Long-Context Subagents (Task-Sizing Rule)**:
   - **Real R&D / Logic / Bug-Fix Tasks (`REAL_RD`)**: Strictly **1 atomic task per subagent** (never dump 7 tasks onto 1 subagent).
   - **Small Surface Tweaks (`TRIVIAL_BATCH`)**: Small cosmetic/surface tasks (*change CSS, swap icon, update text/labels*) can be batched together in a single subagent run.
4. **Read Once $\rightarrow$ Fork Many (`/fork` Shared Context Snapshots)**:
   - RA supports OpenCode, Claude Code, Codex and Antigravity/Gemini. Use your own harness's native sub-agent tool (Claude Code: the `Agent` tool; OpenCode: the `subagent` tool) on your own model, with no `model=` override. Other models, other harnesses and CLI forms need `ra_gate.py allow-agent` with the user's words. `ra_context_harness.py fork --platform auto` writes the fork packet for your own harness.
   - When `Subagent_A` and `Subagent_B` need the same framework/workflow context (e.g., both working on a Laravel subsystem), read and compile the context **once** into a snapshot (`ra_context_harness.py create`), then **fork** it (`ra_context_harness.py fork`) into `Subagent_A` and `Subagent_B` so neither re-reads the codebase from scratch.
5. **3-Tier Snapshot Retention & Throw-Away (Eviction) Harness (`scripts/ra_context_harness.py`)**:
   - **`BASE_FRAMEWORK` (Tier 1)**: Domain/framework rules, `INVARIANTS.md`, crawled skills. Kept across the track; thrown away only when invariants or framework configs change.
   - **`WORKFLOW_SLICE` (Tier 2)**: Subsystem `-N` to `+N` hop map, `PROTECTED_WORKING` nodes, `BC-xxx` contracts, and file SHA-256 hashes. Forked across sibling subagents; **thrown away immediately** on `HASH_DRIFT` (any tracked file edited), `MAX_REUSE_EXCEEDED`, or `TTL_EXPIRED`.
   - **`TASK_EPHEMERAL` (Tier 3)**: 1-task delta (`max_reuses = 1`). **Thrown away immediately** after 1 fork or if the subagent fails/drifts.
   - **Hard Gate**: `ra_gate.py advance` blocks leaving Stage 1 without an active `BASE_FRAMEWORK` or `WORKFLOW_SLICE` snapshot, and blocks leaving Stage 3 unless a worker has done the bench work: a reviewed native sub-agent report (`ra_gate.py review`), or a completed fork (`ra_context_harness.py fork`) and baton return (`ra_context_harness.py return-baton`).
   - Read [subagent context and forking rules](references/subagent-context-and-forking.md).

---

## Safety Harness

The harness protects your project from the agent, so it only works if you follow it.

- **Identity.** RA records who you really are (`harness:model`), read from the session itself. `--agent` is only a claim; if it differs you get a warning and the record keeps the real name.
- **Other agents.** Your own harness's native sub-agent tool is free only on your own model, with no `model=` override. A sub-agent on any other model, another harness, and CLI forms such as `claude -p` or `opencode run` (your own harness's too) all need the user's permission first, in words that name that agent. When they give it, record their exact words:
  `python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" allow-agent --agent opencode:llamacpp/qwen3.8-flash-next --quote "use qwen 3.8 from opencode for test" --source "chat 2026-11-11" --answers research/answers/before-other-agent_1.md`
  A grant naming a model covers that model only (`-m <model>`); `opencode run` without `-m` needs a harness-wide `allow-agent --agent opencode`, and that grant needs the user's own words saying any model of that harness is fine; otherwise ask which model. Undo with `revoke-agent`. If OpenCode rules are out of date, run `ra_gate.py opencode-rules`.
- **Rule: a sub-agent on another model is another agent.** Never list or browse model catalogues (`tools.opencode.models`, `opencode models`, provider lists) to pick one, and never write a grant from your own sentence. Worked example (2026-11-11): asked for "a second opinion from a different AI model", Qwen listed OpenCode's 139 models, granted itself `opencode:openrouter/openai/gpt-6.1-terra-pro` quoting its own sentence, and launched it with `subagent model=...`. Wrong. Right: ask the user which agent to use; record their words with `allow-agent`; then dispatch. RA flags any sub-session on an ungranted model in `status`, `board` and `resume`.
- **One door for deletes.** Never use `rm`, `Remove-Item`, `rmtree` or a `shutil.move` / `os.rename` one-liner. Run `ra_gate.py remove --path <p> --answers research/answers/before-delete_<n>.md` (add `--user-quote` outside `research/`). Answer 1 names every path you remove, workspace-relative. It moves things to `research/.trash/<stamp>/` with a manifest, so nothing is lost. It refuses paths outside the workspace, workers, and the protected records: `research/` itself; `research/DIRECTIVES.md`, `research/DECISIONS.md`, `research/LAB_LOG.md`, `research/INVARIANTS.md`, `research/VISION_AND_MISSION.md`, `research/AGENT_PERMISSIONS.json`, `research/.ra_state.json`; `research/graveyard/`, `research/reviews/`, `research/.trash/`, `research/answers/`, `research/ideas/`; `research/hypotheses/<H>/REPORT.md` (and any folder holding one). Moving a protected record, or moving anything out of the workspace (`mv x ../x.bak`), is a delete too. To retire an approach into `research/graveyard/`, use `conclude` or `cold-review`, never a hand move. A "Permission denied" on rm or mv means use this door, not another command.
- **Templates.** Before risky moments (building, deleting, graduating, other agents, handovers) RA shows a short template from `resources/injections/`. A reminder only needs reading. An answer gate needs every question answered in a file (`## Answers` in a review, `## Handover answers` in a worker report, or `--answers`). Each answers file approves one gate only; write a new `<moment>_<n>.md` each time. A worker you dispatched with the native tool still owes its handover answers: in its report, or in the review under `## Handover answers (<worker>)`.

## Mandatory Rule: Never Skip Steps (Run the RA Gatekeeper)

To prevent context drift and attention decay during long sessions, **you must not rely on memory to track the research workflow**. You must drive every project through the RA CLI state-machine gatekeeper (`scripts/ra_gate.py`).

At the start of every session and before transitioning between any stage, run (on a project that already has `research/`, start with `resume` instead; `status` is read-only and creates nothing — a new project starts with `ra_gate.py init`):

```bash
python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" status --workspace "."
python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" resume --workspace "."   # existing project: board + resume protocol
```

Every time `ra_gate.py` runs, it echoes **the active stage instructions**, **Workflow Map staleness warnings**, **Protected Working Nodes**, **Existing Behavioral Contracts (`BC-xxx`)**, and **Locked Project Invariants (`INV-xxx`)** to the bottom of your terminal output so you never lose sight of past decisions.

---

## The 8-Stage RA State Machine

```text
[STAGE 0: INTAKE_AND_SYNC]
       │
       ▼
[STAGE 1: WORKFLOW_AND_CONTEXT_MAPPING] ◄──────────┐
       │                                           │
       ▼                                           │
[STAGE 2: HYPOTHESIS_FORMULATION] ◄────────────────┤
       │                                           │
       ▼                                           │
[STAGE 3: SANDBOX_PROTOTYPE]                       │
       │                                           │
       ▼                                           │
[STAGE 4: ADVERSARIAL_BREAK_TEST]                  │ (Falsified -> Clean Revert,
       │                                           │  Log to Graveyard & Self-Learn,
       ▼                                           │  Re-verify Context Map &
[STAGE 5: ANTI_CHEESE_AUDIT]                       │  Spawn Next Hypothesis)
       │                                           │
       ▼                                           │
[STAGE 6: LAB_REPORT_AND_LEARNING] ────────────────┘
       │
       ▼ (Only when PROVEN & Cheese-Free)
[STAGE 7: GRADUATION_REVIEW (User Sign-Off)]
```

### Stage 0: Conversational Intake, R&D Crawler Suite, Project Skill/Harness Forge & Sync
- **Look Before You Ask (Zero-Repeat Question Gate)**: Before asking the user *any* question, run `ra_gate.py check-question` and search `research/VISION_AND_MISSION.md`, `research/INVARIANTS.md`, `research/WORKFLOW_MAP.md`, `research/library/REFERENCES_INDEX.md`, `research/SELF_LEARNING.md`, and all `reference/`, `references/`, `assets/`, and `docs/` folders (including opening and viewing images/diagrams). **Never ask the user a question that is already answered in a reference image, file, or past report, or that can be answered by running a test.**
- **1-by-1 Idea Intake**: If starting a new project or major idea, let the user talk through their thoughts 1-by-1. Synthesize them into `research/VISION_AND_MISSION.md` and lock core constraints in `research/INVARIANTS.md`. Read [intake and library rules](references/intake-and-library.md).
- **Need Map, Take Stock, Triage & Brick (`research/INVENTORY.md` — gate-enforced before Stage 2)**: Section 0 is the need map: a table of everything the idea needs (ID `N-01`, need, kind PART / FUNCTION / DATA / METHOD, core, state HAVE / PARTLY / MISSING, where it is or what is missing, and `From`). Build it from what the user already said (`research/DIRECTIVES.md`, `research/VISION_AND_MISSION.md`). Mark the core `CORE`, with a `U-` id or a quoted line of the vision in `From`; mark support needs `for N-xx`. Keep it true: change a row's state when the need changes. Then list every provided asset, dataset, dump, recording and tool (open the files and images, don't list by name), mark each part of the product KNOWN (with evidence of fit) or UNKNOWN, and write down the brick — the crudest end-to-end path — with its status and current weakest link.
- **Autonomous R&D Crawler Suite (`scripts/ra_crawler.py` — Optional / On-Demand)**: Not every project needs external skills, papers, or datasets. When entering an unfamiliar domain or when external formulations/test vectors are helpful, equip the workspace in priority order:
  1. **Priority #1 — Skill Crawler (`ra_crawler.py skill`)**: Third-party skills are untrusted code. Three steps, and the last one needs the **user's** OK:
     ```bash
     python "${CLAUDE_SKILL_DIR}/scripts/ra_crawler.py" skill --workspace "." --query "<domain>"                     # 1. search only: ranked candidates
     python "${CLAUDE_SKILL_DIR}/scripts/ra_crawler.py" skill --workspace "." --query "<domain>" --repo owner/name   # 2. clone, audit, stage in research/arsenal/skills/
     python "${CLAUDE_SKILL_DIR}/scripts/ra_crawler.py" skill --workspace "." --approve <slug>                        # 3. after the user reviews the staged files
     ```
     The audit is a regex tripwire, not a guarantee: show the user every file flagged `NEEDS HUMAN REVIEW` before step 3. Install goes to the project's `.claude/skills/` and `.agents/skills/` only, never from the home folder.
  2. **Priority #2 — Research Paper Crawler (`ra_crawler.py paper`)**: Crawl arXiv and Semantic Scholar for formulations and index them in `research/library/PAPERS_<slug>.md`, tagged `[EXTERNAL_UNVERIFIED]` until a claim is checked against the paper itself.
  3. **Priority #3 — Data & Test-Vector Crawler (`ra_crawler.py data`)**: Crawl real-world test vectors and benchmark datasets into `research/arsenal/data/` so Stage 4 break-tests use real data.
- **Self-Forging Project Skill, `.py` Harness/Hooks & Review Agent (`scripts/ra_forge.py`)**: If needed (or once project rules are locked), generate a custom project-local skill, executable Python harness (`research/harness/project_harness.py`), Claude Code hooks (`.claude/settings.local.json`), and a dedicated Adversarial Review Agent (`.claude/agents/ra-reviewer.md` & `.agents/workflows/ra-review.md`):
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_forge.py" --workspace "." --name "<project-slug>" --domain "<domain>"
  ```
  Read [crawler and skill forge rules](references/crawler-and-skill-forge.md).
- **Mandatory Past-Record Check**: Read `research/WORKFLOW_MAP.md`, `research/LAB_LOG.md`, `research/SELF_LEARNING.md`, and `research/graveyard/` before proposing any hypothesis so you never repeat a falsified dead end.
- **Zero-Trust Comment Rule**: Never blindly trust bare comments in existing code or docs (e.g., `# this source is untrusted` or `# doesn't work`). A claim is only trusted if backed by a Lab Report with exact reproduction evidence and root-cause proof.

### Stage 1: Workflow, Context & Blast-Radius Mapping (`research/WORKFLOW_MAP.md`)
- **Go Beyond Surface Data & 1-Hop Relatives**: Never inspect only the blocked line/function and its immediate neighbor. Trace the full multi-hop workflow (`Upstream Producers -> Shared State/Counters -> Target Node -> Downstream Consumers -> Multi-Cycle Loopback`) and record it in `research/WORKFLOW_MAP.md`.
- **Prove Culprit vs. Innocent Victim (`Symptom != Culprit`)**: Even if the user says *"Function A looks buggy"*, never blindly mutate `Function A`. Verify whether `Function A` is actually working properly and receiving bad state from `Function C`. Mark innocent working functions as **`PROTECTED_WORKING`** (`ra_gate.py map-context --protected module.py:func_a`) so they are **never modified** while fixing `Function C`.
- **Lock Existing Behavioral Contracts (`BC-xxx`)**: List all existing working behaviors connected to the flow (e.g., *"Action/Resource X must execute at most once per cycle"*) so fixing one issue never triggers a secondary whack-a-mole regression elsewhere.
- **Pre-Edit / Pre-Creation Justification Gate**: Explicitly write down in `research/WORKFLOW_MAP.md` (and `REPORT.md`):
  1. **WHAT** you are editing or creating (and what is `PROTECTED_WORKING`).
  2. **WHY** edit this exact node (proof of root cause).
  3. **WHY** create a new function/module (proof no existing function in the workflow map already owns this responsibility).
  4. **WHAT** the $N$-hop blast radius is across the full workflow loop.
- **Persistent Context Map with AI-Session Staleness Warning**: Record the map in `research/WORKFLOW_MAP.md` and stamp it via:
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" map-context --agent "<agent-id>" --files <file1> <file2> --protected <module:func>
  ```
  Future agents read `WORKFLOW_MAP.md` so they do not need to re-discover the codebase from scratch, while `ra_gate.py status` warns them that the map is an **AI session snapshot** and flags any files whose SHA-256 hashes have been altered since the snapshot.
- **Create Read-Once Shared Context Snapshot (`ra_context_harness.py create`)**: Before advancing to Stage 2, compile the workflow context once so downstream subagents can fork from it without re-reading the codebase:
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_context_harness.py" create --workspace "." --id "SNAP_WORKFLOW" --tier "WORKFLOW_SLICE" --files <file1> <file2> --summary "<workflow-summary>"
  ```
- Read [workflow and context mapping rules](references/workflow-and-context-mapping.md).

### Stage 2: Hypothesis Formulation (`research/hypotheses/Hxxx_<slug>/`)
- Create a new hypothesis via:
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" new-hypothesis --id H001 --slug "<short-name>" --agent "<agent-or-session-id>" --parent "NONE" --ideas R001 --serves N-01
  ```
- **On a lab, a hypothesis starts from an idea round or from the user's words** (gate-enforced). `--ideas R001` pre-fills the Option Sweep with a registered round's unused survivors (run the round with `ra-brainstorm`). Or `--user-idea "<the user's exact words>"` in place of `--ideas`: the user's own idea needs no round. Workspaces made by `/ra-workflow-map` or `/ra-systemic-debug` are exempt.
- **On a lab, say which need it serves** (gate-enforced): `new-hypothesis ... --serves N-01[,N-04]` (with `--ideas`, it defaults to the round's need). A hypothesis that serves no `CORE` need is off core and needs `--because "<why the core cannot move without this, now>"` (20 characters or more); a third off-core one in a row is refused. The board shows each core need and when it was last worked. The gate records the claim and does not check it: a `MAP MISMATCH` line on the board is where a false one shows.
- **If the brick is NOT BUILT, the hypothesis is the brick** (`new-hypothesis ... --brick`; the gate refuses anything else without the user's words). Otherwise it targets the brick's weakest link, and nothing else.
- Fill the `Plain summary` line at the top of `REPORT.md` (one or two sentences a person outside the project can follow); `advance` out of Stage 2 and `conclude` refuse the placeholder.
- Complete **Section 2 (Workflow Context, Culprit Proof & Pre-Edit/Pre-Creation Justification)** and **Section 3 (Option Sweep, Baseline & Stop Rule)** in `research/hypotheses/Hxxx_<slug>/REPORT.md`: ≥ 3 approach **families** (parameter variants of one approach count once), the baseline to beat, success criteria on unseen hard data, a plateau rule, and the chosen approach's first-principles formulation.
- Register the stop rule **with a number** before building (gate-enforced). Every R&D problem has one; if nothing else, the pass-rate over real cases (0..1):
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" stop-rule --workspace "." --component "<slug>" --purpose "..." --success-criteria "..." --metric "<name>" --target <x> --min-gain <dx> [--lower-is-better] --max-rounds 2 --if-never-works "<next family from the sweep>" --scorer <bench script> <held-out data>
  ```
  `--scorer` seals the ruler. Keep it apart from the approach code: the approaches change, the ruler doesn't.

### Stage 3: Quarantined Sandbox Prototype, Context Forking & Production `.log` Wiring (`research/sandbox/Hxxx_<slug>/`)
- **Protect the Main Codebase & Protected Nodes from Poisoning**: Build and test the prototype inside `research/sandbox/Hxxx_<slug>/` (or an isolated git branch/snapshot). Never pile unverified experiment code onto the main codebase, and never touch `PROTECTED_WORKING` functions.
- **Race Before Polishing (R&D mode)**: build each chosen family as a cheap spike in its own folder, `research/sandbox/Hxxx_<slug>/<family>/`, on the same real data (from `INVENTORY.md`). One subagent per family keeps them independent. A spike only has to run on real data and print `RA_SCORE=<number>`; run it with `ra_log_engine.py run --approach <family> [--unseen] -- <cmd>`. The production rules below (log spine, cheese audit) apply to the **winner**, not to every spike.
- **Mandatory Subagent Context Fork & 1-Concurrency Baton Relay (`scripts/ra_context_harness.py`)**:
  - Fork the shared Stage 1 context snapshot (`WORKFLOW_SLICE` / `BASE_FRAMEWORK`) into an atomic subagent task (`REAL_RD` = strictly 1 task per subagent; `TRIVIAL_BATCH` = small surface tweaks only) with your own harness's native sub-agent tool:
    ```bash
    python "${CLAUDE_SKILL_DIR}/scripts/ra_context_harness.py" fork --workspace "." --id "SNAP_WORKFLOW" --subagent "Subagent_A" --task-type "REAL_RD" --platform "auto" --tasks "<single-atomic-task>"
    ```
  - Once the subagent completes its work and writes its report (`research/context_snapshots/reports/REPORT_Subagent_A.md`), return the 1-concurrency baton (which also auto-evicts any snapshots whose tracked files changed via `HASH_DRIFT`):
    ```bash
    python "${CLAUDE_SKILL_DIR}/scripts/ra_context_harness.py" return-baton --workspace "." --subagent "Subagent_A" --status "COMPLETED" --report "research/context_snapshots/reports/REPORT_Subagent_A.md"
    ```
- **Production `.log` Spine for the Winner (`scripts/ra_log_engine.py`)** — required before Stage 4 audits pass, not for losing spikes:
  - **Treat the winning code as real deployment code**: Silent code, bare `print("ok")` statements, and isolated synthetic unit tests are **banned**.
  - Wire every function, branch decision, and state transition to `RALogger` (`ra_log_engine.py inject-sdk --lang <python|js|esm|ts|php>`) so every hop emits structured `.log` records containing:
    `flow=caller->callee`, functional `role`, exact runtime `inputs`, `state_before`, `state_after`, `delta`, `output`, `contract=BC-xxx`, `elapsed_ms`, and status (`[PASS]`, `[DECISION]`, `[STUCK]`, or `[FAIL]`).
- **Axiomatic Primitives vs. Hardcoded Cheese**:
  - Legitimate mathematical/structural constants (e.g., operator symbols like `=`, physical constants, dimensional laws, core formulas) must be placed in a dedicated `axioms` module and sealed with `ra_gate.py seal-axioms` (paths under `research/sandbox/` are refused; change a sealed file only via `ra_gate.py unseal --file <f> --reason "<why>"`).
  - Never label legitimate axioms as `# hardcoded data`.
  - Read [anti-cheese and recovery rules](references/anti-cheese-and-recovery.md).

### Stage 4: Real-Environment `.log` Telemetry, Watchdog & Boundary Verification
- **Trash Synthetic Unit-Test Marathons Are Banned**: Never waste 30 minutes writing or running mocked unit tests (`test_xyz.py`) that pass in an isolated bubble while the real system breaks.
- **Execute in the Real Environment with a Hard Watchdog & Audit the `.log` (`scripts/ra_log_engine.py`)**:
  1. Run the real workflow under a hard watchdog timer (preventing 30-minute hangs and automatically logging `[STUCK]` with live variable state if any step stalls):
     ```bash
     python "${CLAUDE_SKILL_DIR}/scripts/ra_log_engine.py" run --workspace "." --hypothesis "Hxxx_<slug>" --timeout-sec 60 -- <real-run-cmd and args>
     ```
  2. Audit the generated `.log` file to verify every hop's `[PASS]` functional + value telemetry, zero `[STUCK]`/`[FAIL]` states, and 100% of Existing Behavioral Contracts (`BC-xxx`):
     ```bash
     python "${CLAUDE_SKILL_DIR}/scripts/ra_log_engine.py" audit --workspace "." --hypothesis "Hxxx_<slug>"
     ```
- Read [real-environment log and boundary verification rules](references/adversarial-verification.md).
- Once any `[STUCK]` or `[FAIL]` boundary is found in the `.log`, **build structural prevention** into the upstream mechanism—never slap an `if/else` band-aid on the symptom.
- **Scoreboard & Plateau Lock (automatic, every round)**: each `run` records its `RA_SCORE` per approach (`--unseen` marks held-out data). The engine locks further runs on: 3 rounds with no score, 2 rounds below `--min-gain`, or the per-approach round cap. Unlock only through a fresh subagent:
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" status --workspace "." --scoreboard     # hand this, INVENTORY.md and REPORT Section 3 to a FRESH subagent
  # it writes research/hypotheses/Hxxx_<slug>/COLD_REVIEW_<n>.md ending in: VERDICT: CONTINUE | SWITCH | BRICK-FIRST
  python "${CLAUDE_SKILL_DIR}/scripts/ra_gate.py" cold-review --workspace "." --file "<that file>" --reviewer "<subagent id>" [--next-approach <family>]
  ```
  The review must quote real scoreboard numbers (after a BLIND lock: name the locked approach and the word `BLIND`). Approach names are folder names: `[A-Za-z0-9_-]`, listed in REPORT Section 3. CONTINUE buys one more round (two CONTINUEs in a row on a flat approach are refused). SWITCH retires the approach to the graveyard and unlocks the next family. BRICK-FIRST means: conclude FALSIFIED and open a hypothesis for the end-to-end brick. Never re-tune a plateaued approach under a new name.

### Stage 5: Automated Anti-Cheese, Axiom & User-Eyes Visual Reality Audit
- Run both automated auditors before concluding any hypothesis:
  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/ra_cheese_audit.py" --workspace "." --hypothesis "Hxxx_<slug>"
  python "${CLAUDE_SKILL_DIR}/scripts/ra_visual_audit.py" audit --workspace "." --hypothesis "Hxxx_<slug>"
  ```
- **Anti-Cheese Auditor (`ra_cheese_audit.py`)** scans for:
  1. Tampering with sealed `AXIOMATIC_PRIMITIVES`.
  2. Suspicious lookup tables, hardcoded output dicts/lists, or specific-value `if input == X: return Y` branches inside algorithmic/model code.
  3. Band-aid symptom suppression (`try/except: pass`, arbitrary `clamp`/`nan_to_num` masking upstream corruption).
  4. Poison/lazy comments (`# hardcoded`, `# hack`, `# temporary`, `# workaround`, `# untrusted` without evidence).
- **User-Eyes Visual, Provided-Asset & Experiential Reality Auditor (`ra_visual_audit.py`)**:
  - Whenever visual, UI, CSS, game, shader, or chart files are touched, **never trust code/DOM context alone**.
  - **Detect & Fit Provided Assets (`ra_visual_audit.py scan-assets`)**: Automatically scans workspace/sandbox asset folders (`assets/`, `public/`, `static/`, `icons/`, `images/`, `sprites/`, `reference/`) for provided assets, extracts their native `WxH` dimensions and aspect ratios (`W:H`), and blocks the stage if the AI ignored the provided assets (`[IGNORED_PROVIDED_ASSETS]`), hallucinated broken asset paths (`[BROKEN_ASSET_PATH]`), or used dummy placeholder URLs (`placehold.co`).
  - Capture real screenshots into `research/sandbox/Hxxx_<slug>/visual_captures/`, open and inspect every screenshot with your image-reading tool (`Read` in Claude Code, `read_file` in Gemini), and interrogate the pixels from the **User's View** in `VISUAL_AUDIT.md` (checking for wrong CSS alignment, misfitted/stretched provided assets or icons, displaced data, unloaded assets, and wrong function/image display).
  - Read [visual and user-perspective validation rules](references/visual-and-user-perspective-validation.md).

### Stage 6: Lab Report, Clean-Slate Recovery & Self-Learning
- Record raw trusted data, provenance (`Agent/Session ID`, `Timestamp`, `Parent Hypothesis`, `Files Touched`), and the final verdict (`PROVEN` or `FALSIFIED`) in `research/hypotheses/Hxxx_<slug>/REPORT.md` and `research/LAB_LOG.md`.
- **Every mistake or falsification must log a Self-Learning triad** in `research/SELF_LEARNING.md`:
  - **`Issue`**: What broke or failed.
  - **`Workflow`**: Where the reasoning, context mapping, assumption, or testing process fell short.
  - **`Found`**: The permanent rule or mathematical constraint discovered for all future hypotheses.
- **If `FALSIFIED`**:
  - Archive the sandbox experiment to `research/graveyard/Hxxx_<slug>/` with exact proof of *why* it failed and *when* it should not be used.
  - Ensure the main codebase remains 100% clean and unpoisoned.
  - Loop autonomously back to **Stage 1/2** to re-verify the workflow map and formulate the next hypothesis **from the next family in the Option Sweep** — a falsified or plateaued approach is never re-entered as a tweak (up to **5 consecutive falsified hypotheses** on the same sub-problem, or an exhausted sweep, before pausing to consult the user; immediately if a core contradiction in `VISION_AND_MISSION.md` is proven).
- **`PROVEN` needs an unseen round at target**: `conclude --verdict PROVEN` is refused until some `run --unseen` met the stop rule's `--target`.
- **If `PROVEN`**: after graduation, re-measure the brick and update its weakest link in `INVENTORY.md` — that is the next generation's target.

### Stage 7: Review Agent Audit & Graduation Review (Mandatory User Sign-Off)
- **Run Project Harness & Dedicated Review Agent First**: Execute `python research/harness/project_harness.py check-all` and run the forged **Review Agent** (`.claude/agents/ra-reviewer.md` / `research/harness/REVIEW_AGENT_PROMPT.md`) to cold-audit the diff against `WORKFLOW_MAP.md`, `PROTECTED_WORKING` nodes, and `BC-xxx` behavioral contracts.
- **Never merge a proven hypothesis from the sandbox into the main project silently.**
- Even when a hypothesis passes all adversarial breaking tests, behavioral contract checks, `ra_cheese_audit.py`, and the Review Agent audit, present the **Lab Report summary, N-hop blast-radius verification, and architectural approach** to the user first.
- Wait for the user's explicit sign-off before graduating the mechanism into the main codebase and recording verified discoveries into `research/library/`. Record it with `ra_gate.py graduate --user-approved "<the user's exact words>"`.

---

## Bug & Regression Protocol: Pipe Replacement (No Band-Aids, No Whack-a-Mole)

When a bug is discovered in existing code or reported by the user:
1. **Do NOT put tape over a leaking pipe**: Adding a local guard (`if x is None`, `try/except`, arbitrary clamping, or extra boolean flags) at the crash site is strictly forbidden.
2. **Prove Culprit vs. Victim (`Stage 1`)**: Trace the full multi-hop workflow in `research/WORKFLOW_MAP.md`. Identify which upstream architectural invariant or equation allowed the invalid state to exist, and lock innocent working functions as `PROTECTED_WORKING` so you never break working code while fixing the culprit.
3. **Quarantine & Re-Derive**: Open a recovery hypothesis in `research/hypotheses/`, rip out the flawed mechanism cleanly, replace the pipe from first principles, and prove zero regressions across all existing behavioral contracts (`BC-xxx`).

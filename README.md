# Research Anything (RA)

**AI agents retry the same broken idea and call it progress. RA makes them stop, write down what failed, and try something different.**

[![Release](https://img.shields.io/github/v/release/Kanorin-chan/research-anything)](https://github.com/Kanorin-chan/research-anything/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)

RA is a set of 14 skills for Claude Code, Codex, OpenCode, Antigravity, Gemini CLI and GitHub Copilot. Use it when nobody can hand your agent the answer: a new algorithm, a stubborn bug, a system that has never been built.

It is more than a prompt. Python scripts keep the records and refuse the next step when the rules are broken.

[Install](#install) · [Pick a skill](#pick-a-skill) · [How a full run works](#how-a-full-run-works) · [Quick answers](#quick-answers) · [Full reference](./docs/REFERENCE.md)

## We let an agent cheat, then closed the holes

In one real run, the agent got around every lock without breaking one. It started new ideas to reset the failure count, rewrote its own test after missing the target, and signed its own permission slips. So we turned that run into 64 checks.

<img src="docs/img/loopholes.png" alt="Bar chart of the 64 loophole checks passed: v1.6.0 passed 29, version 1.7.0 in development passes all 64" width="820">

<sub>Measured 2026-12-30 by running `tests/test_lock_holes.py` on both versions. The checks were written to close these holes, so they show the holes are closed. They do not show that RA finds better ideas. The whole test suite on the same day: 773 passed, 2 skipped.</sub>

## What it changes

| Your agent usually... | With RA |
|---|---|
| Tweaks the same idea for hours | Three rounds with no score, or two with no gain, lock the idea until a fresh agent reviews it |
| Says "it works" | Needs a score on data it has not seen, and your sign-off |
| Hardcodes the answer to pass the test | A scan looks for lookup tables and swallowed errors |
| Patches where the bug shows up | Traces the bug back to where it starts first |
| Forgets what already failed | Keeps a lab board with dead ends and lessons, and reads it again after the context is compacted |
| Deletes files on its own | Removed files go to a trash folder with a list, not away for good |

## Is it for you?

**Use it** for long, uncertain work where a wrong turn costs you a day.

**Skip it** for a quick fix or a normal CRUD app. RA is strict and slow on purpose, and it uses more tokens.

**What it can't do:** make a bad idea work. Nobody has measured whether agents with RA get better results than agents without it, so I won't claim that. Some rules can also be worked around, and the [known gaps](./docs/REFERENCE.md#what-the-opencode-rules-do-not-cover) are listed.

## Install

Pick one route per agent. Two routes give you every skill twice.

**Claude Code**

```bash
claude plugin marketplace add Kanorin-chan/research-anything
claude plugin install research-anything@kanorin-chan
```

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

## Pick a skill

You don't need the full run. Most days, one of these is enough. Not sure? Start with `ra-ask`.

| You want to | Skill |
|---|---|
| Get told which one fits | [`ra-ask`](./skills/ra-ask/SKILL.md) |
| Talk the project through, no coding | [`ra-talk`](./skills/ra-talk/SKILL.md) |
| Fix a bug at its source | [`ra-systemic-debug`](./skills/ra-systemic-debug/SKILL.md) |
| See what a change could break | [`ra-workflow-map`](./skills/ra-workflow-map/SKILL.md) |
| Get new ideas without being asked questions | [`ra-brainstorm`](./skills/ra-brainstorm/SKILL.md) |
| Have a plan or result attacked | [`ra-critical-thinking`](./skills/ra-critical-thinking/SKILL.md) |
| Be questioned until the plan is clear | [`ra-grilling`](./skills/ra-grilling/SKILL.md) |
| Agree on names and fixed rules | [`ra-domain-modeling`](./skills/ra-domain-modeling/SKILL.md) |
| Catch hardcoding and fake fixes | [`ra-anti-cheese`](./skills/ra-anti-cheese/SKILL.md) |
| Test with real logs and a time limit | [`ra-log-verify`](./skills/ra-log-verify/SKILL.md) |
| Check the UI from real screenshots | [`ra-visual-audit`](./skills/ra-visual-audit/SKILL.md) |
| Share context between agents, or hand over | [`ra-context-fork`](./skills/ra-context-fork/SKILL.md) |
| Improve code that already works | [`ra-evolve`](./skills/ra-evolve/SKILL.md) (needs OpenEvolve) |
| Run the whole lab | [`research-anything`](./skills/research-anything/SKILL.md) |

## How a full run works

1. **List what the idea needs.** The most important part is marked as the core, in your own words.
2. **Build the ugliest version that runs**, end to end.
3. **Work on the core first.** Every experiment names the need it serves (`--serves`). Side work has to say why the core can't move without it (`--because`), and a third side job in a row is refused.
4. **Race at least three different approaches** on the same real data. The target is set before building.
5. **Stuck means switch, not tweak.** A fresh agent reviews the evidence. If the core itself is stuck, RA opens a round of new ideas on it (`--need N-01 --wall`).
6. **You sign off.** Then the next weakest part starts.

You own the vision, the fixed rules and the final yes. RA decides the rest and writes down why. Run `ra_gate.py tell` at any time to see where things stand in plain words.

## Quick answers

**How do I stop an AI agent from looping on the same fix?**
That is the main reason RA exists. It scores every round and locks an approach that stops improving.

**Does it work without Claude Code?**
Yes. It installs on Codex, OpenCode, Antigravity, Gemini CLI and Copilot too. The blocking is strongest on Claude Code, because it can stop a command before it runs. OpenCode is best-effort: see [What the OpenCode rules do not cover](./docs/REFERENCE.md#what-the-opencode-rules-do-not-cover).

**Can it start other AI tools on my PC by itself?**
It is built to ask first. Other models and agent tools need a grant with your exact words.

**Does it need anything installed?**
Python 3.8 or newer. Only the optional `ra-evolve` needs a package (`pip install openevolve`).

**Which version am I getting?**
The latest release is 1.6.0. The main branch already has the 1.7.0 work, which is not released yet: the closed loopholes, `ra-brainstorm`, `ra-critical-thinking` and `ra-evolve`. See the [changelog](./docs/REFERENCE.md#changelog).

## Full reference

Every command, the 8 stages, the safety rules with their known gaps, and the changelog are in [docs/REFERENCE.md](./docs/REFERENCE.md).

## Credits & Built On

- **[OpenEvolve](https://github.com/algorithmicsuperintelligence/openevolve)** (Apache-2.0): the evolution engine behind the optional `ra-evolve` skill (LLM mutation, MAP-Elites, island populations). RA calls it as an installed package and does not copy its code.
- **[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)** (Google DeepMind): the original idea OpenEvolve implements.

## License

Released under the [MIT License](./LICENSE).

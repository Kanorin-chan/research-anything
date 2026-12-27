#!/usr/bin/env python3
"""
ra_ideas.py - the idea round: fresh mutators bend what exists into new ideas, a fresh critic attacks them.

  open   start a round in research/ideas/R<nnn>_<slug>/: CONTEXT.md (built from the project's records, with
         no manager reasoning in it), one MUTATOR_BRIEF per mutator and the CRITIC_BRIEF. With --round R001
         --again it opens the round's second pass.
  register  check the workers' IDEAS and CRITIQUE files and record the ranked survivors in ROUND.json; on a lab
         it also writes one DECISIONS.md entry and counts as the review meeting for the round's workers.
  close  abandon an OPEN round; its workers go back under the normal review rule.
  show   list the rounds.
  attack one fresh critic on one file that exists (a plan, a report, a result, a design): CONTEXT_<slug>.md and
         CRITIC_BRIEF_<slug>.md in research/ideas/; --check holds its CRITIQUE_<slug>.md to the kill rules.
         No round, no gate, no state change.

One round is OPEN at a time. Its record is ROUND.json beside the briefs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

# ra_common lives next to this script; `python -I` does not put the script dir on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ra_common import (  # noqa: E402
    _atomic_write,
    _read_text,
    append_decision,
    approach_key,
    board_aim,
    brick_status,
    clear_reviews,
    graveyard_facts,
    ideas_root,
    list_rounds,
    load_round,
    need_history,
    read_need_map,
    pending_reviews_detail,
    read_directives,
    read_lessons,
    read_state,
    render_injection,
    resolve_identity,
    round_pass_workers as _pass_workers,
    round_passes as _passes,
    save_round,
    snapshot_registry,
    state_file,
    workspace_kind,
)
from ra_ideas_format import (  # noqa: E402
    EMPTY_SECTIONS,
    LIVE,
    NOT_WRITTEN,
    VERDICTS,
    WANTED_SURVIVORS,
    critic_problems,
    critique_problems,
    ideas_problems,
    parse_critique,
    parse_ideas,
    ranking_problems,
    shelf_context_problems,
    targets_problems,
)

FIXED_IDEA = "This is fixed. You are looking for a way to make it work, not for something to do instead."
DIRECTIVE_CAP = 60  # newest user directives copied verbatim into CONTEXT.md
ALL_LESSONS = 10 ** 6  # read_lessons(n=0) returns none
DOC_LINE_CAP = 200  # standalone: lines of README.md / CLAUDE.md
DOC_TITLE_CAP = 100  # standalone: docs/**/*.md titles
MAX_MUTATORS = 3
NAME_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
# The operator pair each mutator leads with, by its place in --mutators (2- and 3-mutator passes).
LEAD_PAIRS = (("FLIP", "REMOVE"), ("MERGE", "STEAL"), ("EXTREME", "STEAL"))
TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "resources" / "templates"
ATTACK = 0  # the pass number render_template gets for an attack: the templates' `if pass 0` blocks
_PASS_BLOCK_RE = re.compile(r"<!-- if pass ([\d ]+) -->\n(.*?)<!-- end if -->\n", re.DOTALL)
_SLOT_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def fail(msg: str, code: int = 2) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def refuse(msg: str) -> None:
    fail(f"[RA IDEAS] REFUSED: {msg}", 1)


def _utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _rel(workspace: Path, path: Path) -> str:
    return path.relative_to(workspace).as_posix()


# ---------------------------------------------------------------------------
# CONTEXT.md: the project as bare facts
# ---------------------------------------------------------------------------

def _nest(text: str, depth: int) -> str:
    """Markdown with every heading pushed `depth` levels down, so a whole file sits inside one section."""
    out, fenced = [], False
    for ln in text.replace("\r\n", "\n").strip("\n").split("\n"):
        if ln.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and re.match(r"#{1,6}\s", ln):
            ln = "#" * depth + ln
        out.append(ln)
    return "\n".join(out).strip("\n")


def _inventory_value(workspace: Path, label_re: str) -> str:
    """A `**<label>**: value` line of research/INVENTORY.md ("" when missing or still a placeholder)."""
    m = re.search(rf"\*\*{label_re}\*\*\s*:\s*(.+)$", _read_text(workspace / "research" / "INVENTORY.md"),
                  re.MULTILINE | re.IGNORECASE)
    val = m.group(1).strip() if m else ""
    return "" if val.startswith("<") else val


def _lab_sections(ws: Path) -> List[Tuple[str, str]]:
    rdir = ws / "research"
    brick = [("End-to-end path", _inventory_value(ws, "End-to-end path")), ("Brick status", brick_status(ws)),
             ("Weakest link", _inventory_value(ws, r"Weakest link[^*\n]*"))]
    exists = "\n".join(f"- {label}: {val or NOT_WRITTEN}" for label, val in brick) if any(v for _, v in brick) else ""
    directives = read_directives(ws)  # oldest first
    shown = directives[::-1][:DIRECTIVE_CAP]
    said = [f"- {d['id']}: " + d["quote"].replace("\n", "\n  ") for d in shown]
    if len(directives) > len(shown):
        said.append(f"({len(directives) - len(shown)} older directives are in research/DIRECTIVES.md)")
    facts = graveyard_facts(ws, read_state(ws) or {})
    dead = "\n".join(f"- {ln.strip()}" for ln in facts.split("\n")) if facts != "none yet" else ""
    lessons = [f"- {x}" for x in read_lessons(ws, n=ALL_LESSONS)]
    bodies = [("INVARIANTS", _nest(_read_text(rdir / "INVARIANTS.md"), 2)), ("WHAT EXISTS", exists),
              ("THE USER SAID", "\n".join(said)), ("DEAD ENDS", dead), ("LESSONS", "\n".join(lessons))]
    return [(head, body or EMPTY_SECTIONS[head]) for head, body in bodies]


def _doc_titles(ws: Path) -> str:
    docs = ws / "docs"
    files = sorted(p for p in docs.rglob("*.md") if p.is_file()) if docs.is_dir() else []
    lines = []
    for p in files[:DOC_TITLE_CAP]:
        title = next((ln[2:].strip() for ln in _read_text(p).split("\n") if ln.startswith("# ")), "")
        lines.append(f"- {_rel(ws, p)}: {title or p.stem}")
    if len(files) > DOC_TITLE_CAP:
        lines.append(f"({len(files) - DOC_TITLE_CAP} more under docs/)")
    return "\n".join(lines)


def _standalone_sections(ws: Path) -> List[Tuple[str, str]]:
    parts = []
    for name in ("README.md", "CLAUDE.md"):
        lines = _read_text(ws / name).rstrip("\n").split("\n")
        if not "".join(lines).strip():
            continue
        body = _nest("\n".join(lines[:DOC_LINE_CAP]), 3)
        if len(lines) > DOC_LINE_CAP:
            body += f"\n({len(lines) - DOC_LINE_CAP} more lines in {name})"
        parts.append(f"### {name}\n{body}")
    titles = _doc_titles(ws)
    if titles:
        parts.append(f"### docs/\n{titles}")
    return [("PROJECT DOCS", "\n\n".join(parts) or "none found (no README.md, CLAUDE.md or docs/*.md)")]


def build_context(workspace: Path, question: str, seed: str, wall_need: str = "", tried: str = "") -> str:
    """CONTEXT.md for a round. A lab (research/.ra_state.json) gives its records; any other folder its docs."""
    ws = Path(workspace).resolve()
    lab = state_file(ws).is_file()
    if lab:
        idea = [board_aim(ws) or "The aim is not written yet (research/VISION_AND_MISSION.md).",
                "The user's own words about it are under THE USER SAID below."]
    else:
        idea = ["The idea is described in PROJECT DOCS below."]
    out = ["# CONTEXT", "", "Built by ra_ideas.py from the project's own files: facts only, no one's opinion.", "",
           "## THE IDEA", *idea, FIXED_IDEA, "", "## QUESTION", question.strip(), ""]
    if wall_need:
        out += ["## THE WALL", f"Need {wall_need} is stuck. What was tried, and where it stopped:", tried.strip(),
                *[f"- {ln}" for ln in need_history(ws, read_state(ws) or {}, wall_need)], ""]
    if seed.strip():
        out += ["## SEED", seed.strip(), ""]
    for head, body in _lab_sections(ws) if lab else _standalone_sections(ws):
        out += [f"## {head}", body, ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Briefs
# ---------------------------------------------------------------------------

def render_template(name: str, pass_no: int, **slots: str) -> str:
    """resources/templates/<name>: keep the `<!-- if pass N [M] -->` blocks naming this pass, fill every {{SLOT}}."""
    text = (TEMPLATE_DIR / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    text = _PASS_BLOCK_RE.sub(lambda m: m.group(2) if str(pass_no) in m.group(1).split() else "", text)
    return _SLOT_RE.sub(lambda m: slots[m.group(1)], text)


def _lead(index: int, count: int) -> str:
    if count < 2:
        return ("You are the only mutator of this pass, so you have no lead pair: use whichever operators fit, "
                "within the rules below.")
    first, second = LEAD_PAIRS[index]
    return (f"**Your lead pair.** Lead with `{first}` and `{second}`: start from those two and give them most of "
            "your mutants. The other mutators of this round lead with other pairs, so together the round covers all "
            "five. The counts in the rules below still apply to your file alone.")


def _file_list(ws: Path, paths: List[Path]) -> str:
    return "\n".join(f"  - `{_rel(ws, p)}`" for p in paths)


def write_briefs(ws: Path, rdir: Path, meta: Dict[str, Any], pass_no: int) -> List[Tuple[str, str, Path]]:
    """Write this pass's MUTATOR_BRIEF_<worker> files and its CRITIC_BRIEF; [(role, worker, brief path)]."""
    sfx = "" if pass_no == 1 else "_p2"
    mutators = meta["mutators"] if pass_no == 1 else meta["mutators_p2"]
    critic = meta["critic"] if pass_no == 1 else meta["critic_p2"]
    rid = meta["id"]
    common = {
        "ROUND": rid, "QUESTION": meta["question"], "CONTEXT": _rel(ws, rdir / "CONTEXT.md"),
        "PASS_LABEL": "" if pass_no == 1 else ", second pass",
        "PASS1_FILES": _file_list(ws, [rdir / f"IDEAS_{m}.md" for m in meta["mutators"]] + [rdir / "CRITIQUE.md"]),
    }
    briefs = []
    for i, worker in enumerate(mutators):
        brief = rdir / f"MUTATOR_BRIEF_{worker}{sfx}.md"
        _atomic_write(brief, render_template(
            "MUTATOR_BRIEF.md", pass_no, WORKER=worker, OUT=_rel(ws, rdir / f"IDEAS_{worker}{sfx}.md"),
            LEAD=_lead(i, len(mutators)),
            FORMAT=render_template("IDEAS.md", pass_no, ROUND=rid, WORKER=worker).strip("\n"),
            HANDOVER=_nest(render_injection("idea-handover", worker=worker, round=rid), 2), **common))
        briefs.append(("mutator", worker, brief))
    brief = rdir / f"CRITIC_BRIEF{sfx}.md"
    _atomic_write(brief, render_template(
        "CRITIC_BRIEF.md", pass_no, WORKER=critic, OUT=_rel(ws, rdir / f"CRITIQUE{sfx}.md"),
        IDEAS_FILES=_file_list(ws, [rdir / f"IDEAS_{m}{sfx}.md" for m in mutators]),
        FORMAT=render_template("CRITIQUE.md", pass_no, ROUND=rid, WORKER=critic).strip("\n"), **common))
    briefs.append(("critic", critic, brief))
    return briefs


def print_dispatch(ws: Path, rdir: Path, meta: Dict[str, Any], briefs: List[Tuple[str, str, Path]]) -> None:
    rid, second = meta["id"], meta["pass"] == 2
    print(f"[RA IDEAS] Opened {rid} `{meta['slug']}`{', second pass' if second else ''}: {meta['question']}")
    print(f"           Context: {_rel(ws, rdir / 'CONTEXT.md')}")
    print("           Dispatch each worker FRESH (no history): the mutators first, the critic after every IDEAS file "
          "is written.")
    print("           Give each dispatch the worker's name as its description/label: the hooks record a worker by it.")
    for role, worker, brief in briefs:
        path = _rel(ws, brief)
        print(f"  {role} {worker}: {path}")
        print(f"    dispatch: native sub-agent tool, description \"{worker}\", prompt \"Read {path} and do exactly "
              f"what it says.\"  OR  ra_context_harness.py fork --workspace . --ideas {rid} --subagent {worker}")
    print(f"           Then: ra_ideas.py register --workspace . --round {rid}")
    if not second:
        print(f"           Fewer than 3 survivors: ra_ideas.py open --workspace . --round {rid} --again "
              "--mutators <names> --critic <name> (one more pass; the critic is never a mutator of this round)")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def check_workers(mutators: List[str], critic: str) -> None:
    for name in [*mutators, critic]:
        if not NAME_RE.fullmatch(name):
            refuse(f"worker name `{name}` must be 1 to 64 letters, digits, `_` or `-`: it names files and the "
                   "dispatch label.")
    if not 1 <= len(mutators) <= MAX_MUTATORS:
        refuse(f"{len(mutators)} mutators given (--mutators {' '.join(mutators)}); a pass takes 1 to {MAX_MUTATORS}.")
    lowered = [m.lower() for m in mutators]
    if len(set(lowered)) != len(lowered):
        refuse(f"a mutator is named twice in --mutators {' '.join(mutators)}.")
    if critic.lower() in lowered:
        refuse(f"the critic `{critic}` is also in --mutators. The critic attacks ideas it did not make: "
               "name a different worker.")


def round_or_refuse(ws: Path, rid: str) -> Tuple[Path, Dict[str, Any]]:
    try:
        return load_round(ws, rid)
    except KeyError:
        refuse(f"no round {rid} under research/ideas/ (ra_ideas.py show --workspace . lists them).")
        raise  # unreachable: refuse() exits


def next_round_id(ws: Path) -> str:
    root = ideas_root(ws)
    names = [p.name for p in root.iterdir()] if root.is_dir() else []
    nums = [int(m.group(1)) for m in (re.match(r"R(\d+)_", n) for n in names) if m]
    return f"R{max(nums, default=0) + 1:03d}"


def check_need(ws: Path, args: argparse.Namespace) -> Dict[str, str]:
    """--need / --wall / --tried checked: {"id", "text"} of the need ("" for both when --need is not given)."""
    tried = (args.tried or "").strip()
    if args.wall and not args.need:
        refuse("--wall is a round on a stuck need: add --need N-xx.")
    if args.wall and len(tried) < 20:
        refuse(f"--wall needs --tried \"<what you tried and where it stopped>\", at least 20 characters "
               f"(got {len(tried)}).")
    if tried and not args.wall:
        refuse("--tried goes with --wall.")
    if not args.need:
        return {"id": "", "text": ""}
    state = read_state(ws)
    if state is None or workspace_kind(ws, state) != "lab":
        refuse("--need names a row of the need map, which only a lab has (research/INVENTORY.md section 0); "
               "a standalone round takes --question.")
    rows = {r["id"]: r for r in read_need_map(ws)}
    need = args.need.strip().upper()
    if need not in rows:
        refuse(f"{args.need} is not on the need map. Needs there: {', '.join(rows) or 'none (the map is empty)'}.")
    return {"id": need, "text": rows[need]["need"]}


def open_round(ws: Path, args: argparse.Namespace) -> None:
    need = check_need(ws, args)
    if args.question is None and need["id"]:
        args.question = f'how do we make "{need["text"]}" work'
    if not args.slug or args.question is None:
        refuse("a new round needs --slug and --question (a second pass is --round R001 --again).")
    if not NAME_RE.fullmatch(args.slug):
        refuse(f"--slug `{args.slug}` must be 1 to 64 letters, digits, `_` or `-`.")
    question = args.question.strip()
    if not question:
        refuse("--question is empty. Give the one question this round answers.")
    check_workers(args.mutators, args.critic)
    busy = [m for m in list_rounds(ws) if m.get("status") == "OPEN"]
    if busy:
        rid = busy[0].get("id")
        refuse(f"{rid} is still OPEN (\"{busy[0].get('question', '')}\"). One round at a time: register it "
               f"(ra_ideas.py register --workspace . --round {rid}) or abandon it "
               f"(ra_ideas.py close --workspace . --round {rid} --reason \"<why>\").")
    rid = next_round_id(ws)
    rdir = ideas_root(ws) / f"{rid}_{args.slug}"
    rdir.mkdir(parents=True)
    _atomic_write(rdir / "CONTEXT.md", build_context(
        ws, question, args.seed or "", need["id"] if args.wall else "", args.tried or ""))
    meta: Dict[str, Any] = {
        "id": rid, "slug": args.slug, "question": question, "component": (args.component or "").strip(),
        "seed": (args.seed or "").strip(), "status": "OPEN", "opened_at": now_iso(), "registered_at": "", "pass": 1,
        "mutators": list(args.mutators), "critic": args.critic, "mutators_p2": [], "critic_p2": "",
        "obvious": [], "survivors": [], "dead": [], "shortfall": 0, "build_targets": [], "opened_at_p2": "",
        "need": need["id"], "wall": bool(args.wall), "tried": (args.tried or "").strip(),
    }
    briefs = write_briefs(ws, rdir, meta, 1)
    save_round(rdir, meta)
    print_dispatch(ws, rdir, meta, briefs)


def open_second_pass(ws: Path, args: argparse.Namespace) -> None:
    if not (args.again and args.round):
        refuse("--round and --again go together: ra_ideas.py open --workspace . --round R001 --again "
               "--mutators <names> --critic <name>")
    extra = [flag for flag, val in (("--slug", args.slug), ("--question", args.question), ("--seed", args.seed),
                                    ("--component", args.component), ("--need", args.need),
                                    ("--wall", args.wall), ("--tried", args.tried)) if val]
    if extra:
        refuse(f"--again keeps the round's own question and CONTEXT.md; drop {', '.join(extra)}.")
    rdir, meta = round_or_refuse(ws, args.round)
    rid = meta["id"]
    if meta.get("status") != "OPEN":
        refuse(f"{rid} is {meta.get('status')}; only an OPEN round gets a second pass.")
    if meta.get("pass", 1) >= 2:
        refuse(f"{rid} is already on its second pass, and a round has 2 passes at most. Register it with whatever "
               f"survived: ra_ideas.py register --workspace . --round {rid}")
    if not (rdir / "CRITIQUE.md").is_file():
        refuse(f"{_rel(ws, rdir / 'CRITIQUE.md')} does not exist. The first pass's critic finishes before a second "
               "pass opens.")
    check_workers(args.mutators, args.critic)
    first = [str(n) for n in [*(meta.get("mutators") or []), meta.get("critic")] if n]
    for name in [*args.mutators, args.critic]:
        if name.lower() in [n.lower() for n in first]:
            refuse(f"`{name}` already worked in pass 1 of {rid} ({', '.join(first)}). A second pass uses fresh "
                   "workers with names unused in pass 1.")
    meta.update({"pass": 2, "mutators_p2": list(args.mutators), "critic_p2": args.critic, "opened_at_p2": now_iso()})
    briefs = write_briefs(ws, rdir, meta, 2)
    save_round(rdir, meta)
    print_dispatch(ws, rdir, meta, briefs)


def cmd_open(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    if args.again or args.round:
        open_second_pass(ws, args)
    else:
        open_round(ws, args)


def cmd_close(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rdir, meta = round_or_refuse(ws, args.round)
    if meta.get("status") != "OPEN":
        refuse(f"{meta['id']} is {meta.get('status')}; only an OPEN round can be closed.")
    reason = args.reason.strip()
    if not reason:
        refuse("--reason is empty. Say why the round is abandoned.")
    meta.update({"status": "ABANDONED", "closed_at": now_iso(), "close_reason": reason})
    save_round(rdir, meta)
    workers = [meta.get("critic"), *(meta.get("mutators") or []), meta.get("critic_p2"), *(meta.get("mutators_p2") or [])]
    print(f"[RA IDEAS] {meta['id']} abandoned: {reason}")
    print(f"           Its workers ({', '.join(sorted({w for w in workers if w}))}) are back under the normal review rule.")


def _when(stamp: Any) -> Optional[dt.datetime]:
    """An ISO-8601 stamp as an aware datetime (`Z` is UTC, no offset is local time); None when unreadable."""
    try:
        t = dt.datetime.fromisoformat(re.sub(r"Z$", "+00:00", str(stamp).strip()))
    except ValueError:
        return None
    return t if t.tzinfo else t.astimezone()


def worker_evidence_problems(ws: Path, meta: Dict[str, Any]) -> List[str]:
    """Every named worker of each pass has a finished hand-back newer than that pass's open: a pending review
    (the hook or return-baton recorded it) or a COMPLETED baton in the context-harness registry."""
    pending = {w.lower(): e.get("last") or e.get("since") for w, e in pending_reviews_detail(ws)}
    batons: Dict[str, List[Any]] = {}
    for r in snapshot_registry(ws).get("subagent_reports") or []:
        if isinstance(r, dict) and r.get("status") == "COMPLETED":
            batons.setdefault(str(r.get("subagent", "")).lower(), []).append(r.get("returned_at"))
    out = []
    for p in _passes(meta):
        key = "opened_at" if p == 1 else "opened_at_p2"
        opened = _when(meta.get(key))
        if opened is None:
            out.append(f"ROUND.json: `{key}` is missing or unreadable, so no worker record of pass {p} can be dated")
            continue
        mutators, critic = _pass_workers(meta, p)
        for w in [*mutators, critic]:
            stamps = [t for t in map(_when, [pending.get(w.lower()), *batons.get(w.lower(), [])]) if t]
            if any(t >= opened for t in stamps):  # stamps are whole seconds: the opening second counts
                continue
            if stamps:
                out.append(f"`{w}`: its latest finished hand-back ({max(stamps).isoformat()}) is older than pass {p}, "
                           f"opened {meta.get(key)}; an older record does not count")
            else:
                out.append(f"`{w}`: no finished hand-back recorded (no pending review, no returned baton)")
    return out


def _read_worker_file(rdir: Path, name: str, parse: Callable[[str, str], Dict[str, Any]],
                      problems: List[str]) -> Optional[Dict[str, Any]]:
    if not (rdir / name).is_file():
        problems.append(f"{name}: does not exist; the worker named in its brief writes it")
        return None
    return parse(_read_text(rdir / name), name)


def examine_round(rdir: Path, meta: Dict[str, Any]) -> Tuple[List[str], Dict[str, Any]]:
    """Parse and check every worker file of the round, both passes; (problems, what they hold)."""
    rid, ctx = meta["id"], _read_text(rdir / "CONTEXT.md")
    everyone = [*_pass_workers(meta, 1)[0], *_pass_workers(meta, 2)[0]]
    problems: List[str] = []
    names: Dict[str, Tuple[str, str]] = {}  # family key -> (file, "<file> line <n>")
    mutants: List[Tuple[int, str, Dict[str, Any]]] = []
    entries: Dict[str, Dict[str, Any]] = {}
    obvious: List[Dict[str, Any]] = []
    p1_shelf: List[str] = []
    p1_dead: Dict[str, str] = {}  # family -> KILLED BY
    final: Optional[Dict[str, Any]] = None
    for p in _passes(meta):
        sfx = "" if p == 1 else "_p2"
        mutators, critic = _pass_workers(meta, p)
        if critic.lower() in {m.lower() for m in everyone}:
            problems.append(f"ROUND.json: the pass {p} critic `{critic}` is also a mutator of {rid}")
        families: List[str] = []
        for w in mutators:
            parsed = _read_worker_file(rdir, f"IDEAS_{w}{sfx}.md", parse_ideas, problems)
            if parsed is None:
                continue
            problems += ideas_problems(parsed, p, list(p1_dead), p1_shelf, list(p1_dead.values()))
            problems += shelf_context_problems(parsed, ctx, p)
            if p == 1:
                p1_shelf += [e["name"] for e in parsed["shelf"] if e["name"]]
            obvious.append({"worker": w, "text": parsed["obvious"], "fits": parsed["fits"] == "YES", "pass": p})
            for m in parsed["mutants"]:
                key, where = approach_key(m["family"]), f"{parsed['file']} line {m['line']}"
                if key in names and names[key][0] != parsed["file"]:
                    problems.append(f"{where}: family `{m['family']}` is also a mutant in {names[key][1]}; family "
                                    "names are unique in a round")
                names.setdefault(key, (parsed["file"], where))
                mutants.append((p, w, m))
                families.append(m["family"])
        crit = _read_worker_file(rdir, f"CRITIQUE{sfx}.md", parse_critique, problems)
        if crit is None:
            continue
        problems += critic_problems(crit, critic, everyone, rid)
        problems += critique_problems(crit, families, ctx)
        for e in crit["entries"].values():
            entries.setdefault(approach_key(e["family"]), e)
        if p == 1:
            p1_dead = {e["family"]: e["killed_by"] for e in crit["entries"].values() if e["verdict"] == "DEAD"}
        final = crit
    live = [m["family"] for _, _, m in mutants if entries.get(approach_key(m["family"]), {}).get("verdict") in LIVE]
    if final is not None:
        problems += ranking_problems(final, live) + targets_problems(final, len(live))
    return problems, {"mutants": mutants, "entries": entries, "obvious": obvious, "final": final}


def round_results(found: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(survivors in rank order, dead) of a round that passed examine_round."""
    rank = {approach_key(f): i for i, f in enumerate(found["final"]["ranking"], 1)}
    survivors, dead = [], []
    for p, w, m in found["mutants"]:
        e = found["entries"][approach_key(m["family"])]
        if e["verdict"] in LIVE:
            survivors.append({"family": m["family"], "worker": w, "verdict": e["verdict"],
                              "rank": rank[approach_key(m["family"])], "pass": p, "predicts": m["predicts"],
                              "test": e["test"]})
        else:
            dead.append({"family": m["family"], "worker": w, "killed_by": e["killed_by"], "needs": e["needs"],
                         "pass": p})
    return sorted(survivors, key=lambda s: s["rank"]), dead


def record_decision(ws: Path, meta: Dict[str, Any]) -> int:
    """One DECISIONS.md entry through the writer `ra_gate.py decide` uses: survivor 1, the rest as alternatives."""
    rid, question, survivors = meta["id"], meta["question"], meta["survivors"]
    if survivors:
        top = survivors[0]
        what = f"Idea round {rid} (\"{question}\") registered: start from survivor 1, `{top['family']}`"
        why = (f"The round's critic ranked it first of {len(survivors)} survivors ({len(meta['dead'])} routes died); "
               f"its first test: {top['test']}")
        alternatives = [f"{s['family']} (rank {s['rank']})" for s in survivors[1:]]
    else:
        targets = meta["build_targets"]
        what = (f"Idea round {rid} (\"{question}\") registered with no survivor: build "
                f"{targets[0] if targets else 'past the kills'} next")
        why = (f"All {len(meta['dead'])} routes died; their kill reasons and build targets are the record of what "
               "the next route must get past")
        alternatives = targets[1:]
    hyp = (read_state(ws) or {}).get("active_hypothesis") or "GENERAL"
    return append_decision(ws, what, why, alternatives, lambda: resolve_identity()["agent"], hyp)


def cmd_register(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rdir, meta = round_or_refuse(ws, args.round)
    rid = meta["id"]
    if meta.get("status") != "OPEN":
        refuse(f"{rid} is {meta.get('status')}; only an OPEN round is registered.")
    lab = state_file(ws).is_file()
    if not lab:
        print("[RA IDEAS] Standalone round (no research/.ra_state.json): worker records are not checked and no "
              "DECISIONS.md entry is written.")
    problems, found = examine_round(rdir, meta)
    evidence = worker_evidence_problems(ws, meta) if lab else []
    if problems or evidence:
        tail = ("\n           Dispatch each worker fresh, as its brief says, and let it finish (native sub-agent "
                "labelled with its name, or ra_context_harness.py fork/return-baton)." if evidence else "")
        refuse(f"{rid} is not registered. Fix these (files in {_rel(ws, rdir)}/), then run register again:\n"
               + "\n".join(f"  - {p}" for p in problems + evidence) + tail)
    survivors, dead = round_results(found)
    if _passes(meta) == [1] and len(survivors) < WANTED_SURVIVORS and not args.accept_shortfall:
        refuse(f"{rid} has {len(survivors)} survivor(s) after its first pass; a round wants {WANTED_SURVIVORS}.\n"
               "           Second pass (fresh workers with names unused in pass 1; they mutate around the kills):\n"
               f"             ra_ideas.py open --workspace . --round {rid} --again --mutators <names> --critic <name>\n"
               "           Or register with what survived:\n"
               f"             ra_ideas.py register --workspace . --round {rid} --accept-shortfall")
    targets = found["final"]["build_targets"]
    meta.update(status="REGISTERED", registered_at=now_iso(), survivors=survivors, dead=dead,
                obvious=found["obvious"], shortfall=max(0, WANTED_SURVIVORS - len(survivors)), build_targets=targets)
    number = record_decision(ws, meta) if lab else 0
    save_round(rdir, meta)
    workers = {w.lower() for p in _passes(meta) for w in [*_pass_workers(meta, p)[0], _pass_workers(meta, p)[1]]}
    clear_reviews(ws, [w for w, _ in pending_reviews_detail(ws) if w.lower() in workers])

    print(f"[RA IDEAS] Registered {rid} `{meta['slug']}`: {len(survivors)} survivor(s), {len(dead)} dead, "
          f"shortfall {meta['shortfall']}.")
    for s in survivors:
        print(f"  {s['rank']}. {s['family']}  {s['verdict']}  (pass {s['pass']}, {s['worker']})  "
              f"first test: {s['test']}")
    for o in found["obvious"]:
        if not o["fits"]:
            print(f"  Not doing (FITS THE IDEA: NO, {o['worker']}): {o['text']}")
    if len(survivors) < WANTED_SURVIVORS:
        print("  Build targets: " + "; ".join(targets))
    if lab:
        print(f"  Recorded D-{number:03d} in research/DECISIONS.md." if number
              else "  research/DECISIONS.md already holds this decision (no change).")
        print("  This was the review meeting for the round's workers; their pending reviews are cleared.")
    print(f"  Next: a hypothesis starts from survivor 1 (ra_gate.py new-hypothesis ... --ideas {rid})." if survivors
          else "  Next: build the first build target, or open a new round seeded with the kill reasons.")


def round_lines(meta: Dict[str, Any]) -> List[str]:
    lines = [f"{meta.get('id')}  {meta.get('status')}  pass {meta.get('pass', 1)}  {meta.get('slug', '')}",
             f"  question: {meta.get('question', '')}",
             f"  pass 1: mutators {', '.join(meta.get('mutators') or [])}; critic {meta.get('critic', '')}"]
    if meta.get("mutators_p2") or meta.get("critic_p2"):
        lines.append(f"  pass 2: mutators {', '.join(meta.get('mutators_p2') or [])}; critic {meta.get('critic_p2', '')}")
    if meta.get("status") == "REGISTERED":
        lines.append(f"  survivors {len(meta.get('survivors') or [])}, dead {len(meta.get('dead') or [])}, "
                     f"shortfall {meta.get('shortfall', 0)}")
    if meta.get("status") == "ABANDONED":
        lines.append(f"  abandoned: {meta.get('close_reason', '')}")
    return lines


def cmd_show(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rounds = [round_or_refuse(ws, args.round)[1]] if args.round else list_rounds(ws)
    if not rounds:
        print("[RA IDEAS] No idea rounds yet. Start one: ra_ideas.py open --workspace . --slug <name> "
              "--question \"<the one question>\" --mutators <names> --critic <name>")
        return
    print("\n".join(line for meta in rounds for line in round_lines(meta)))


# ---------------------------------------------------------------------------
# attack: one fresh critic on one file that exists. No round, no gate, no state change.
# ---------------------------------------------------------------------------

_ATTACK_OUT_RE = re.compile(r"CRITIQUE_([A-Za-z0-9_-]{1,64})\.md")


def attack_paths(ws: Path, slug: str) -> Tuple[Path, Path, Path]:
    """(CONTEXT, CRITIC_BRIEF, CRITIQUE) of attack `slug`, all `<name>_<slug>.md` in research/ideas/."""
    root = ideas_root(ws)
    return root / f"CONTEXT_{slug}.md", root / f"CRITIC_BRIEF_{slug}.md", root / f"CRITIQUE_{slug}.md"


ANSWER_FORM = "`- <claim-name>: ACCEPTED - <what changes>` or `- <claim-name>: REJECTED - <why>`"


def answers_where(ws: Path, critique: str) -> str:
    """Where the manager answers an attack's critique: in the critic's review meeting on a lab, else in the critique."""
    if state_file(ws).is_file():
        return ("on a lab the critic is a worker and owes a review meeting. Answer every entry of the critique in "
                f"that meeting's file, research/reviews/REVIEW_<n>.md ({ANSWER_FORM}), and register it: "
                "ra_gate.py review --workspace . --file research/reviews/REVIEW_<n>.md")
    return f"answer every entry in writing under `## Manager answers` at the end of {critique} ({ANSWER_FORM})."


def write_attack(ws: Path, args: argparse.Namespace) -> None:
    missing = [flag for flag, val in (("--target", args.target), ("--slug", args.slug), ("--critic", args.critic))
               if not val]
    if missing:
        refuse(f"an attack needs --target, --slug and --critic (missing: {', '.join(missing)}). "
               "To check a written critique: ra_ideas.py attack --workspace . --check <CRITIQUE file>")
    for flag, val in (("--slug", args.slug), ("--critic", args.critic)):
        if not NAME_RE.fullmatch(val):
            refuse(f"{flag} `{val}` must be 1 to 64 letters, digits, `_` or `-`: it names files and the dispatch label.")
    target = (ws / args.target).resolve()  # an absolute --target stays absolute
    try:
        rel = _rel(ws, target)
    except ValueError:
        refuse(f"--target `{args.target}` is outside the workspace ({ws.as_posix()}).")
        return  # unreachable: refuse() exits
    if not target.is_file():
        refuse(f"--target `{rel}` is not a file. An attack takes one file: a plan, a report, a result or a design.")
    ctx, brief, out = attack_paths(ws, args.slug)
    if out.exists():
        refuse(f"{_rel(ws, out)} is already written; that attack stays on record. Use a new --slug.")
    question = f"What in `{rel}` breaks, and what would have to exist for it to work?"
    ctx.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(ctx, build_context(ws, question, ""))
    # Absolute workspace: the critic's working directory may not be the workspace root.
    check = f'python "{Path(__file__).resolve().as_posix()}" attack --workspace "{ws.as_posix()}" --check {_rel(ws, out)}'
    _atomic_write(brief, render_template(
        "CRITIC_BRIEF.md", ATTACK, WORKER=args.critic, TARGET=rel, QUESTION=question, CONTEXT=_rel(ws, ctx),
        OUT=_rel(ws, out), CHECK=check,
        FORMAT=render_template("CRITIQUE.md", ATTACK, ROUND=args.slug, WORKER=args.critic).strip("\n")))
    print(f"[RA IDEAS] Attack on `{rel}` ready. No round, no gate: the state is unchanged.")
    print(f"           Context: {_rel(ws, ctx)}")
    print(f"           Dispatch the critic {args.critic} FRESH (no history): native sub-agent tool, description "
          f"\"{args.critic}\", prompt \"Read {_rel(ws, brief)} and do exactly what it says.\"")
    print(f"           It writes {_rel(ws, out)}. When it hands back, check it:")
    print(f"             ra_ideas.py attack --workspace . --check {_rel(ws, out)}")
    print(f"           Then: {answers_where(ws, _rel(ws, out))}")


def check_attack(ws: Path, given: str) -> None:
    """Hold an attack's CRITIQUE_<slug>.md to the round's kill rules, against its CONTEXT_<slug>.md."""
    path = (ws / given).resolve()
    m = _ATTACK_OUT_RE.fullmatch(path.name)
    if not m or path.parent != ideas_root(ws).resolve():
        refuse(f"--check takes an attack's critique, research/ideas/CRITIQUE_<slug>.md (got `{given}`).")
        return  # unreachable: refuse() exits
    ctx_path = attack_paths(ws, m.group(1))[0]
    for p, who in ((path, "the critic named in its brief writes it"), (ctx_path, "ra_ideas.py attack writes it")):
        if not p.is_file():
            refuse(f"{_rel(ws, p)} does not exist; {who}.")
    rel = _rel(ws, path)
    parsed = parse_critique(_read_text(path), rel)
    entries = list(parsed["entries"].values())
    problems = critique_problems(parsed, [e["family"] for e in entries], _read_text(ctx_path))
    if not entries:
        problems.append(f"{rel} line {parsed['eof']}: no `## M: <claim-name>` entry; one entry per claim of the target")
    if any(e["verdict"] == "DEAD" and e["needs"] for e in entries) and not parsed["build_targets"]:
        problems.append(f"{rel} line {parsed['sections'].get('BUILDTARGETS', parsed['eof'])}: a DEAD claim has a "
                        "NEEDS line, so `## BUILD TARGETS` needs at least one `<n>. <claim-name>: <what to build>` line")
    if problems:
        refuse(f"{rel} does not pass. Fix these, then run the check again:\n"
               + "\n".join(f"  - {p}" for p in problems))
    counts = ", ".join(f"{sum(e['verdict'] == v for e in entries)} {v}" for v in VERDICTS)
    print(f"[RA IDEAS] {rel} passes: {len(entries)} claim(s) ({counts}), "
          f"{len(parsed['build_targets'])} build target(s).")
    print(f"           Then the manager: {answers_where(ws, rel)}")


def cmd_attack(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    if args.check is None:
        write_attack(ws, args)
        return
    extra = [flag for flag, val in (("--target", args.target), ("--slug", args.slug), ("--critic", args.critic)) if val]
    if extra:
        refuse(f"--check reads a written critique; drop {', '.join(extra)}.")
    check_attack(ws, args.check)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RA idea rounds: fresh mutators make ideas, a fresh critic attacks them")
    sub = parser.add_subparsers(dest="command", required=True)

    p_open = sub.add_parser("open", help="Open a round (CONTEXT.md + briefs), or its second pass with --round --again")
    p_open.add_argument("--workspace", default=".", help="Workspace root directory")
    p_open.add_argument("--slug", default=None, help="Short name for the round's folder (letters, digits, _ or -)")
    p_open.add_argument("--question", default=None, help="The one question this round answers, one sentence")
    p_open.add_argument("--mutators", nargs="+", required=True, help="1 to 3 mutator worker names")
    p_open.add_argument("--critic", required=True, help="The critic's worker name (never a mutator of this round)")
    p_open.add_argument("--component", default=None, help="The stop-rule component this round serves")
    p_open.add_argument("--seed", default=None, help="An idea to start from (e.g. the user's own words)")
    p_open.add_argument("--need", default=None, metavar="N-01", help="Lab: a round on this need of the need map")
    p_open.add_argument("--wall", action="store_true", help="With --need: the need is stuck; needs --tried")
    p_open.add_argument("--tried", default=None, help="With --wall: what was tried and where it stopped (>= 20 chars)")
    p_open.add_argument("--round", default=None, help="With --again: the round (e.g. R001) to give a second pass")
    p_open.add_argument("--again", action="store_true", help="Open the second pass of --round (2 passes at most)")
    p_open.set_defaults(func=cmd_open)

    p_reg = sub.add_parser("register", help="Check the workers' files and record the round's ranked survivors")
    p_reg.add_argument("--workspace", default=".", help="Workspace root directory")
    p_reg.add_argument("--round", required=True, help="Round id, e.g. R001")
    p_reg.add_argument("--accept-shortfall", action="store_true",
                       help="After pass 1, register with fewer than 3 survivors instead of opening a second pass")
    p_reg.set_defaults(func=cmd_register)

    p_close = sub.add_parser("close", help="Abandon an OPEN round; its workers go back under the normal review rule")
    p_close.add_argument("--workspace", default=".", help="Workspace root directory")
    p_close.add_argument("--round", required=True, help="Round id, e.g. R001")
    p_close.add_argument("--reason", required=True, help="Why the round is abandoned")
    p_close.set_defaults(func=cmd_close)

    p_show = sub.add_parser("show", help="List the rounds")
    p_show.add_argument("--workspace", default=".", help="Workspace root directory")
    p_show.add_argument("--round", default=None, help="Only this round, e.g. R001")
    p_show.set_defaults(func=cmd_show)

    p_att = sub.add_parser("attack", help="One fresh critic attacks one file that exists (plan, report, result, "
                                          "design); no round, no gate, no state change")
    p_att.add_argument("--workspace", default=".", help="Workspace root directory")
    p_att.add_argument("--target", default=None, help="The file to attack, inside the workspace")
    p_att.add_argument("--slug", default=None, help="Short name for this attack's files (letters, digits, _ or -)")
    p_att.add_argument("--critic", default=None, help="The critic's worker name: its dispatch description/label")
    p_att.add_argument("--check", default=None, metavar="CRITIQUE",
                       help="Instead: hold a written research/ideas/CRITIQUE_<slug>.md to the kill rules")
    p_att.set_defaults(func=cmd_attack)
    return parser


def main() -> None:
    _utf8_console()
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

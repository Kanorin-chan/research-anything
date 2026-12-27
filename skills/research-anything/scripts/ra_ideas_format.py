#!/usr/bin/env python3
"""
ra_ideas_format.py - the grammar of an idea round's worker files, and the checks on them.

  parse_ideas / parse_critique   read IDEAS_<worker>.md and CRITIQUE.md (keys matched loosely, BOM and CRLF accepted)
  ideas_problems, critique_problems, ...   what is wrong with them, each problem as `<file> line <n>: ...`
  context_offers                 what a round's CONTEXT.md offers the shelf (PROJECT, USER)

Pure text in, text out: no workspace, no state. ra_ideas.py register reads the files and calls these.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Sequence, Tuple

from ra_common import FAMILY_RE, answers_section, approach_key, check_answers

# ---------------------------------------------------------------------------
# Reading the workers' files: IDEAS_<worker>.md and CRITIQUE.md (keys matched loosely)
# ---------------------------------------------------------------------------

OPERATORS = ("FLIP", "MERGE", "REMOVE", "STEAL", "EXTREME")
VERDICTS = ("SURVIVES", "NEEDS-TEST", "DEAD")
LIVE = ("SURVIVES", "NEEDS-TEST")
SOURCES = ("WORLD", "PROJECT", "USER", "WALL")
KILL_KINDS = {"INVARIANT": "INVARIANT", "DIRECTIVE": "DIRECTIVE", "DEADEND": "DEAD-END", "LAW": "LAW",
              "RENAMED": "RENAMED", "SWAP": "SWAP"}
KILL_IDS = {"INVARIANT": r"INV-\d+", "DIRECTIVE": r"U-\d+", "DEAD-END": r"H\d+"}
KILL_SECTIONS = {"INVARIANT": "INVARIANTS", "DIRECTIVE": "THE USER SAID", "DEAD-END": "DEAD ENDS"}
NO_NEEDS = ("RENAMED", "SWAP")  # the kills that carry no NEEDS line
NOT_WRITTEN = "not written"  # a WHAT EXISTS value with nothing behind it; context_offers keys off it
# What build_context writes in a CONTEXT.md section that has nothing: never citable.
EMPTY_SECTIONS = {"INVARIANTS": "none written (research/INVARIANTS.md)",
                  "WHAT EXISTS": "none written (research/INVENTORY.md section 3)",
                  "THE USER SAID": "none recorded (research/DIRECTIVES.md)",
                  "DEAD ENDS": "none yet", "LESSONS": "none yet"}
_STRANGE_RE = re.compile(r"\b(?:strange|unusual|unfamiliar|not standard|weird|unconventional)", re.IGNORECASE)
MIN_SHELF, MIN_FIELDS = 12, 3
MIN_MUTANTS, MIN_MUTANTS_P2, MIN_OPERATORS = 6, 3, 3
WANTED_SURVIVORS = 3
MIN_NAMING = 15  # characters after `LAW:` / `SWAP:`
MIN_QUOTE = 10  # a phrase quoted from CONTEXT.md
BARE_NEEDS = {"", "none", "nothing", "na", "nothingcould", "impossible"}
MUTANT_KEYS = {"PARENT": "parent", "PARENTS": "parent", "OPERATOR": "operator", "CHANGE": "change",
               "MECHANISM": "mechanism", "PREDICTS": "predicts", "AROUND": "around"}
ENTRY_KEYS = {"ASSUMES": "assumes", "KILLS": "kills", "TEST": "test", "TWIN": "twin", "BREAKS": "breaks",
              "VERDICT": "verdict", "KILLEDBY": "killed_by", "NEEDS": "needs"}
SHELF_FORMAT = "- <name> | <field> | <WORLD, PROJECT, USER or WALL> | <[MEMORY] or [CHECKED: <source>]> | <one line>"
FITS_FORMAT = "`FITS THE IDEA: YES - <why>` or `FITS THE IDEA: NO - <why>`"
_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t#]*$")
_MUTANT_RE = re.compile(r"^\W*M\d+\W*?[:.)\-\u2013\u2014][ \t]*(.+)$")  # `### M1: echo-gate`
_ENTRY_RE = re.compile(r"^\W*M\d*[ \t*]*:[ \t]*(.+)$")  # `## M: echo-gate`
_KEY_RE = re.compile(r"^\s*(?:[-*+]\s+)?[*_`\s]*([A-Za-z][A-Za-z _-]{0,24}?)[*_`\s]*:(.*)$")
_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
_FITS_RE = re.compile(r"^[\s>*_`-]*FITS\s+THE\s+IDEA[\s*_`]*:[\s*_`]*([A-Za-z]*)[\s*_`]*[-\u2013\u2014:,]*\s*(.*)$",
                      re.IGNORECASE)
_TAG_RE = re.compile(r"^\[\s*(?:MEMORY|CHECKED\s*:\s*\S.*?)\s*\]$", re.IGNORECASE)


def _lines(text: str) -> List[str]:
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _clean(text: str) -> str:
    """Text without markdown decoration; "" when nothing but `<template placeholders>` is left."""
    s = text.strip().strip("*`").strip()
    return s if re.sub(r"<[^<>]*>|[\W_]", "", s) else ""


def _key(text: str) -> str:
    return re.sub(r"[^A-Z]", "", text.upper())


def _flat(text: str) -> str:
    return " ".join(text.split()).casefold()


def _norm(text: str) -> str:
    return _flat(_clean(text))


def _words(text: str) -> Tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", text.lower()))


def _block(name: str, line: int, keys: Dict[str, str]) -> Dict[str, Any]:
    return {"family": _clean(name), **{k: "" for k in keys.values()}, "line": line, "lines": {}}


def _field(block: Dict[str, Any], ln: str, n: int, keys: Dict[str, str], field: str) -> str:
    """Fill `block` from a `- KEY: value` line, or continue the open field's value; returns the open field."""
    m = _KEY_RE.match(ln)
    name = keys.get(_key(m.group(1))) if m else None
    if name:
        block[name], block["lines"][name] = _clean(m.group(2)), n
        return name
    if field and ln.strip():
        block[field] = f"{block[field]} {ln.strip()}".strip()
    return field


def _shelf_line(out: Dict[str, Any], ln: str, n: int) -> None:
    s = ln.strip()
    item = _ITEM_RE.match(s)
    if item:
        body = item.group(1)
    elif s.startswith("|") and not re.fullmatch(r"[|:\s-]+", s):
        body = s.strip("|")
    else:
        return  # prose between entries
    parts = [p.strip() for p in body.split("|", 4)]
    if len(parts) < 5:
        out["bad_shelf"].append({"line": n, "text": s})
        return
    name, field, source, tag, note = parts
    out["shelf"].append({"name": _clean(name), "field": _clean(field), "source": _key(source),
                         "tag": tag.strip("*` "), "note": _clean(note), "line": n})


def parse_ideas(text: str, file: str = "IDEAS.md") -> Dict[str, Any]:
    """A mutator's file: shelf entries, OBVIOUS and its FITS THE IDEA line, mutants, handover answers."""
    lines = _lines(text)
    out: Dict[str, Any] = {"file": file, "eof": len(lines), "sections": {}, "shelf": [], "bad_shelf": [],
                           "obvious": "", "obvious_first": "", "fits": "", "fits_why": "", "fits_line": 0,
                           "mutants": [], "handover": answers_section("\n".join(lines), "Handover answers")}
    section, cur, field = "", None, ""
    obvious: List[str] = []
    for n, ln in enumerate(lines, 1):
        head = _HEADING_RE.match(ln)
        if head:
            level, title = len(head.group(1)), head.group(2)
            mutant = _MUTANT_RE.match(title) if level > 1 else None
            if mutant:
                cur, field, section = _block(mutant.group(1), n, MUTANT_KEYS), "", "MUTANTS"
                out["mutants"].append(cur)
            elif level <= 2:
                section, cur = _key(title), None
                out["sections"].setdefault(section, n)
            continue
        if section == "SHELF":
            _shelf_line(out, ln, n)
        elif section == "OBVIOUS":
            fits = _FITS_RE.match(ln)
            if fits:
                out.update(fits=fits.group(1).upper(), fits_why=_clean(fits.group(2)), fits_line=n)
            elif _clean(ln) and not ln.lstrip().startswith("<!--"):
                obvious.append(_clean(ln))
        elif cur is not None:
            field = _field(cur, ln, n, MUTANT_KEYS, field)
    out.update(obvious=" ".join(obvious), obvious_first=obvious[0] if obvious else "")
    for m in out["mutants"]:
        m["parent"] = [p for p in (_clean(x) for x in m["parent"].split(";")) if p]
        m["operator"] = m["operator"].upper()
    return out


def parse_critique(text: str, file: str = "CRITIQUE.md") -> Dict[str, Any]:
    """The critic's file: its title's worker, one entry per mutant, RANKING, HYBRIDS, BUILD TARGETS."""
    lines = _lines(text)
    out: Dict[str, Any] = {"file": file, "eof": len(lines), "sections": {}, "title": "", "title_line": 0,
                           "entries": {}, "duplicates": [], "ranking": [], "ranking_lines": [], "hybrids": [],
                           "build_targets": []}
    section, cur, field = "", None, ""
    for n, ln in enumerate(lines, 1):
        head = _HEADING_RE.match(ln)
        if head:
            level, title = len(head.group(1)), head.group(2)
            entry = _ENTRY_RE.match(title) if 1 < level <= 3 else None
            if level == 1 and not out["title_line"]:
                who = re.search(r"([A-Za-z0-9_-]+)\W*$", title)
                out.update(title=who.group(1) if who and "CRITIQUE" in title.upper() else "", title_line=n)
            elif entry:
                cur, field, section = _block(entry.group(1), n, ENTRY_KEYS), "", "ENTRY"
                if approach_key(cur["family"]) in {approach_key(f) for f in out["entries"]}:
                    out["duplicates"].append(cur)
                else:
                    out["entries"][cur["family"]] = cur
            elif level <= 2:
                section, cur = _key(title), None
                out["sections"].setdefault(section, n)
            continue
        if cur is not None:
            field = _field(cur, ln, n, ENTRY_KEYS, field)
            continue
        item = _ITEM_RE.match(ln)
        value = _clean(item.group(1)) if item else ""
        if not value:
            continue
        if section == "RANKING":
            fam = re.match(r"[A-Za-z0-9_-]+", value)
            if fam:
                out["ranking"].append(fam.group(0))
                out["ranking_lines"].append(n)
        elif section == "HYBRIDS":
            out["hybrids"].append(value)
        elif section == "BUILDTARGETS":
            out["build_targets"].append(value)
    for e in [*out["entries"].values(), *out["duplicates"]]:
        word = re.match(r"[A-Za-z-]+", e["verdict"])
        if word and word.group(0).upper() in VERDICTS:
            e["verdict"] = word.group(0).upper()
    return out


# ---------------------------------------------------------------------------
# Checking them. Every problem reads `<file> line <n>: ...`.
# ---------------------------------------------------------------------------

def context_offers(context_text: str) -> Tuple[bool, bool]:
    """(PROJECT, USER): CONTEXT.md offers a PROJECT entry when a `## WHAT EXISTS` line has a value other than
    `not written`, and a USER entry when `## THE USER SAID` lists a `U-<digits>` directive."""
    exists = answers_section(context_text, "WHAT EXISTS")
    project = any(m.group(1).strip() != NOT_WRITTEN for m in re.finditer(r"^- [^:\n]+:[ \t]*(.*)$", exists, re.M))
    user = bool(re.search(r"^- U-\d+:", answers_section(context_text, "THE USER SAID"), re.M))
    return project, user


def citable(context_text: str, head: str) -> str:
    """The body of CONTEXT.md's `## <head>` section; "" when it is missing or holds only its empty-section text."""
    body = answers_section(context_text, head).strip()
    return "" if body == EMPTY_SECTIONS.get(head) else body


def _has_id(token: str, text: str) -> bool:
    return bool(re.search(rf"(?<![A-Za-z0-9-]){re.escape(token)}(?!\d)", text))


def _names_word(text: str, name: str) -> bool:
    """`name` appears in `text` as a whole family-name token (`tea` is not in `steam`)."""
    return bool(re.search(rf"(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])", text, re.IGNORECASE))


def _adder(parsed: Dict[str, Any], out: List[str]) -> Callable[[int, str], None]:
    return lambda line, msg: out.append(f"{parsed['file']} line {line}: {msg}")


def _shelf_entry_problem(e: Dict[str, Any]) -> str:
    if not e["name"]:
        return f"a shelf entry needs a real name as its first part: `{SHELF_FORMAT}`"
    if not e["field"]:
        return f"shelf entry `{e['name']}` has no field (its second part)"
    if e["source"] not in SOURCES:
        return f"shelf entry `{e['name']}`: its third part must be one of {', '.join(SOURCES)}"
    if not _TAG_RE.match(e["tag"]):
        return f"shelf entry `{e['name']}`: its fourth part `{e['tag']}` must be `[MEMORY]` or `[CHECKED: <source>]`"
    if not e["note"]:
        return f"shelf entry `{e['name']}` has no one-line description (its fifth part)"
    return ""


def _cross_field(m: Dict[str, Any], shelf: Dict[str, Dict[str, Any]]) -> bool:
    """A STEAL or MERGE whose two parents sit on the shelf under different fields."""
    if m["operator"] not in ("STEAL", "MERGE") or len(m["parent"]) != 2:
        return False
    a, b = (shelf.get(_norm(p)) for p in m["parent"])
    return bool(a and b and _norm(a["field"]) != _norm(b["field"]))


def ideas_problems(parsed: Dict[str, Any], pass_no: int, dead_names: List[str],
                   prior_shelf: Sequence[str] = (), kill_lines: Sequence[str] = ()) -> List[str]:
    """What is wrong with one parsed IDEAS file. Second pass: a PARENT may also be a first-pass dead mutant
    (dead_names) or first-pass shelf entry (prior_shelf), and AROUND must name a first-pass kill (kill_lines)."""
    out: List[str] = []
    add = _adder(parsed, out)
    secs, eof = parsed["sections"], parsed["eof"]
    shelf_at = secs.get("SHELF", eof)
    if "SHELF" not in secs:
        add(eof, "no `## SHELF` section")
    for bad in parsed["bad_shelf"]:
        add(bad["line"], f"`{bad['text']}` is not a shelf entry: a shelf line has five parts, `{SHELF_FORMAT}`")
    shelf = []
    for e in parsed["shelf"]:
        why = _shelf_entry_problem(e)
        if why:
            add(e["line"], why)
        else:
            shelf.append(e)
    if pass_no == 1:
        if len(shelf) < MIN_SHELF:
            add(shelf_at, f"the shelf has {len(shelf)} named entries; it needs at least {MIN_SHELF}")
        fields = sorted({_norm(e["field"]) for e in shelf})
        if len(fields) < MIN_FIELDS:
            add(shelf_at, f"the shelf's entries come from {len(fields)} field(s) ({', '.join(fields) or 'none'}); "
                          f"it needs at least {MIN_FIELDS} different fields")
    if "OBVIOUS" not in secs:
        add(eof, f"no `## OBVIOUS` section: the first answer that came to mind, then {FITS_FORMAT}")
    else:
        if not parsed["obvious"]:
            add(secs["OBVIOUS"], "OBVIOUS is empty: write the first answer that came to mind, in two lines")
        if parsed["fits"] not in ("YES", "NO") or not parsed["fits_why"]:
            add(parsed["fits_line"] or secs["OBVIOUS"], f"under OBVIOUS, one line {FITS_FORMAT}")

    muts, mut_at = parsed["mutants"], secs.get("MUTANTS", eof)
    need = MIN_MUTANTS if pass_no == 1 else MIN_MUTANTS_P2
    if len(muts) < need:
        add(mut_at, f"{len(muts)} mutants; a {'first' if pass_no == 1 else 'second'} pass needs at least {need} "
                    "mutants")
    by_name = {_norm(e["name"]): e for e in shelf}
    parents = set(by_name) | {_norm(x) for x in prior_shelf}
    dead = {approach_key(x) for x in dead_names} if pass_no == 2 else set()
    kills = [_flat(k) for k in kill_lines if k.strip()]
    dead_words = [d for d in dead_names if d.strip()]
    first = parsed["obvious_first"]
    obvious_names = {w for w in (_words(first), _words(re.split(r"[:.,;(]|\s[-\u2013\u2014]\s", first, 1)[0])) if w}
    seen: Dict[str, int] = {}
    for m in muts:
        fam, line = m["family"], m["line"]
        if not FAMILY_RE.match(fam):
            add(line, f"family name `{fam}` must match `[A-Za-z0-9_-]`: letters, digits, `_` and `-`, starting with a "
                      "letter or digit, at most 64 characters (it becomes an approach family name)")
        elif approach_key(fam) in seen:
            add(line, f"family `{fam}` is already a mutant at line {seen[approach_key(fam)]}; family names are "
                      "unique in a round")
        else:
            seen[approach_key(fam)] = line
        if _words(fam) in obvious_names or (m["mechanism"] and _flat(m["mechanism"]) == _flat(parsed["obvious"])):
            add(line, f"mutant `{fam}` is the OBVIOUS answer under a mutant's name: OBVIOUS may not be a mutant")
        for key in ("parent", "operator", "change", "mechanism", "predicts", *(("around",) if pass_no == 2 else ())):
            if not m[key]:
                add(line, f"mutant `{fam}` has no `- {key.upper()}:` line"
                          + (": the KILLED BY line it gets past, copied from the critique" if key == "around" else ""))
        at = m["lines"].get
        if len(m["parent"]) > 2:
            add(at("parent", line), f"PARENT of `{fam}` names {len(m['parent'])} parents; it takes one or two")
        for p in m["parent"]:
            if _norm(p) not in parents and approach_key(p) not in dead:
                where = ("this file's shelf" if pass_no == 1
                         else "a shelf of either pass, and is not a dead first-pass mutant")
                add(at("parent", line), f"PARENT `{p}` of `{fam}` is not on {where}: write it exactly as there")
        if m["operator"] and m["operator"] not in OPERATORS:
            add(at("operator", line), f"OPERATOR `{m['operator']}` of `{fam}` must be one of {', '.join(OPERATORS)}")
        named = (any(k in _flat(m["around"]) for k in kills)
                 or any(_names_word(m["around"], d) for d in dead_words))
        if pass_no == 2 and m["around"] and (kills or dead_words) and not named:
            add(at("around", line), f"AROUND of `{fam}` names no first-pass kill: copy its `KILLED BY` line from "
                                    "the critique, or name the dead mutant")
    if pass_no == 1 and muts:
        ops = sorted({m["operator"] for m in muts if m["operator"] in OPERATORS})
        if len(ops) < MIN_OPERATORS:
            add(mut_at, f"the mutants use {len(ops)} operator(s) ({', '.join(ops) or 'none'}); they need at least "
                        f"{MIN_OPERATORS} different operators")
        if not any(_cross_field(m, by_name) for m in muts):
            add(mut_at, "no `STEAL` or `MERGE` has two parents from different fields of the shelf; at least one must")
    if "HANDOVERANSWERS" not in secs:
        add(eof, "no `## Handover answers` section: answer the handover questions at the end of your brief")
    else:
        for p in check_answers(parsed["handover"], "idea-handover"):
            add(secs["HANDOVERANSWERS"], f"Handover answers {p}")
    return out


def shelf_context_problems(parsed: Dict[str, Any], context_text: str, pass_no: int) -> List[str]:
    """The shelf against CONTEXT.md: a USER entry carries a `U-` id from `## THE USER SAID`, and a first-pass shelf
    has a PROJECT or USER entry whenever context_offers() says CONTEXT.md has one to offer."""
    out: List[str] = []
    add = _adder(parsed, out)
    said = citable(context_text, "THE USER SAID")
    for e in parsed["shelf"]:
        if e["source"] != "USER":
            continue
        ids = re.findall(r"\bU-\d+", f"{e['name']} {e['note']}")
        missing = [i for i in ids if not _has_id(i, said)]
        if not ids:
            add(e["line"], f"USER entry `{e['name']}` carries no `U-` id: start its one line with the id from "
                           "`## THE USER SAID`")
        elif missing:
            add(e["line"], f"USER entry `{e['name']}` cites {', '.join(missing)}, which is not under "
                           "`## THE USER SAID` in CONTEXT.md")
    offered = context_offers(context_text)
    if pass_no == 1 and any(offered) and not any(e["source"] in ("PROJECT", "USER") for e in parsed["shelf"]):
        what = " and ".join(s for s, on in (("`## WHAT EXISTS`", offered[0]), ("`## THE USER SAID`", offered[1])) if on)
        add(parsed["sections"].get("SHELF", parsed["eof"]),
            f"the shelf has no `PROJECT` or `USER` entry, but CONTEXT.md offers {what}: add what the project built "
            "or what the user said")
    return out


def _kill_kind(killed_by: str) -> Tuple[str, str]:
    kind, sep, cite = killed_by.partition(":")
    return (KILL_KINDS.get(_key(kind), "") if sep else ""), cite.strip()


def _kill_problems(killed_by: str, context_text: str) -> List[str]:
    kind, cite = _kill_kind(killed_by)
    if not kind:
        return [f"KILLED BY `{killed_by}` does not cite anything: write `<KIND>: <citation>`, KIND one of "
                f"{', '.join(KILL_KINDS.values())}. \"Too strange\", \"unusual\" and \"not standard\" kill nothing; "
                "with nothing to cite, the verdict is NEEDS-TEST or SURVIVES"]
    if kind in KILL_IDS:
        head = KILL_SECTIONS[kind]
        section = citable(context_text, head)
        if not section:
            return [f"KILLED BY `{killed_by}` has nothing to cite: `## {head}` in CONTEXT.md is missing or empty. "
                    "Cite a named law, the twin or the swap; with nothing to cite, the verdict is NEEDS-TEST or "
                    "SURVIVES"]
        ids = [i.upper() for i in re.findall(rf"(?<![A-Za-z0-9-]){KILL_IDS[kind]}(?!\d)", cite, re.IGNORECASE)]
        quotes = [q for pair in re.findall(r'"([^"]*)"|\u201c([^\u201d]*)\u201d', cite) for q in pair if q]
        out = [f"KILLED BY cites {i}, which is not under `## {head}` in CONTEXT.md"
               for i in ids if not _has_id(i, section)]
        out += [f"KILLED BY quotes \"{q}\", which is not a phrase of at least {MIN_QUOTE} characters copied from "
                f"`## {head}` in CONTEXT.md" for q in quotes
                if len(q.strip()) < MIN_QUOTE or _flat(q) not in _flat(section)]
        if not ids and not quotes:
            example = KILL_IDS[kind].replace(r"\d+", "...")
            out.append(f"KILLED BY: {kind} cites an id (`{example}`) or a phrase quoted from `## {head}` in CONTEXT.md")
        return out
    what = "the law or proof" if kind == "LAW" else "what the mutant swapped the idea for"
    if kind in ("LAW", "SWAP") and _STRANGE_RE.search(cite):
        return [f"KILLED BY: {kind} `{cite}` gives strangeness as the reason, and strangeness kills nothing: "
                f"name {what}, or give the verdict NEEDS-TEST or SURVIVES"]
    if kind in ("LAW", "SWAP") and len(cite) < MIN_NAMING:
        return [f"KILLED BY: {kind} needs at least {MIN_NAMING} characters after `{kind}:` naming {what} "
                f"(got {len(cite)})"]
    if kind == "RENAMED" and not cite:
        return ["KILLED BY: RENAMED needs the twin's name after `RENAMED:`"]
    return []


def _entry_problems(parsed: Dict[str, Any], e: Dict[str, Any], context_text: str) -> List[str]:
    out: List[str] = []
    add = _adder(parsed, out)
    fam, verdict = e["family"], e["verdict"]

    def at(key: str) -> int:
        return e["lines"].get(key, e["line"])

    if verdict not in VERDICTS:
        add(at("verdict"), f"VERDICT `{verdict}` of `{fam}` must be exactly SURVIVES, NEEDS-TEST or DEAD" if verdict
            else f"`{fam}` has no `- VERDICT:` line (SURVIVES, NEEDS-TEST or DEAD)")
        return out
    no_difference = "NODIFFERENCE" in _key(e["twin"])
    if verdict in LIVE:
        for key in ("assumes", "kills", "test", "twin", "breaks"):
            if not e[key]:
                add(at(key), f"survivor `{fam}` has no `- {key.upper()}:` line: a survivor still carries its "
                             "ASSUMES, KILLS, TEST (the cheapest experiment that would kill it), TWIN and BREAKS")
        if e["breaks"] and not re.match(r"[\W_]*none\b", e["breaks"], re.IGNORECASE):
            add(at("breaks"), f"`{fam}` BREAKS `{e['breaks']}` yet is {verdict}: a mutant that breaks an invariant "
                              "or a user directive is DEAD, killed by that citation")
        if no_difference:
            add(at("twin"), f"TWIN of `{fam}` says NO DIFFERENCE, so it is DEAD with `KILLED BY: RENAMED: <the "
                            f"twin's name>`, not {verdict}")
        if e["killed_by"]:
            add(at("killed_by"), f"`{fam}` has a KILLED BY line but its verdict is {verdict}; only a DEAD is killed")
        return out
    kind = _kill_kind(e["killed_by"])[0]
    if not e["killed_by"]:
        add(at("verdict"), f"DEAD `{fam}` has no `- KILLED BY:` line: a kill cites an invariant, a user directive, "
                           "a dead end, a named law, its twin (RENAMED) or the swap (SWAP)")
    for msg in _kill_problems(e["killed_by"], context_text) if e["killed_by"] else []:
        add(at("killed_by"), msg)
    if no_difference and kind != "RENAMED":
        add(at("twin"), f"TWIN of `{fam}` says NO DIFFERENCE, so its kill is `KILLED BY: RENAMED: <the twin's name>`")
    if kind not in NO_NEEDS and _key(e["needs"]).lower() in BARE_NEEDS:
        add(at("needs"), f"DEAD `{fam}` needs a `- NEEDS:` line: what would have to exist for this route to work (a "
                         "new mechanism, a new piece, an assumption to drop), never \"nothing\"")
    return out


def critique_problems(parsed: Dict[str, Any], families: List[str], context_text: str) -> List[str]:
    """What is wrong with one parsed critique: one valid entry for each of `families` (this pass's mutants),
    none for anything else. The ranking and build targets are checked on the last critique only."""
    out: List[str] = []
    add = _adder(parsed, out)
    want = {approach_key(f): f for f in families}
    for e in parsed["entries"].values():
        if approach_key(e["family"]) not in want:
            add(e["line"], f"`{e['family']}` is not a mutant of this pass: attack the mutants in this pass's IDEAS "
                           "files, and add none of your own")
        else:
            out += _entry_problems(parsed, e, context_text)
    for e in parsed["duplicates"]:
        add(e["line"], f"`{e['family']}` has a second critique entry; one entry per mutant")
    done = {approach_key(f) for f in parsed["entries"]}
    for k, fam in want.items():
        if k not in done:
            add(parsed["sections"].get("RANKING", parsed["eof"]),
                f"no critique entry for mutant `{fam}`: add a `## M: {fam}` entry before the RANKING")
    return out


def ranking_problems(parsed: Dict[str, Any], live: List[str]) -> List[str]:
    """The last critique's RANKING lists every survivor of the round (both passes) once, and nothing else."""
    out: List[str] = []
    add = _adder(parsed, out)
    at = parsed["sections"].get("RANKING")
    if at is None:
        add(parsed["eof"], "no `## RANKING` section: every SURVIVES and NEEDS-TEST mutant, best first, one "
                           "`<n>. <family-name>` per line")
        return out
    want = {approach_key(f): f for f in live}
    seen = set()
    for fam, line in zip(parsed["ranking"], parsed["ranking_lines"]):
        k = approach_key(fam)
        if k in seen:
            add(line, f"`{fam}` is ranked twice")
        elif k not in want:
            add(line, f"`{fam}` is ranked but is not a survivor (SURVIVES or NEEDS-TEST)")
        seen.add(k)
    for k, fam in want.items():
        if k not in seen:
            add(at, f"survivor `{fam}` is missing from the RANKING")
    return out


def targets_problems(parsed: Dict[str, Any], live_count: int) -> List[str]:
    out: List[str] = []
    if live_count < WANTED_SURVIVORS and not parsed["build_targets"]:
        _adder(parsed, out)(parsed["sections"].get("BUILDTARGETS", parsed["eof"]),
                            f"{live_count} mutants survive, fewer than {WANTED_SURVIVORS}: `## BUILD TARGETS` needs "
                            "at least one `<n>. <family-name>: <what to build>` line")
    return out


def critic_problems(parsed: Dict[str, Any], critic: str, mutators: List[str], rid: str) -> List[str]:
    """The critique's title names the critic who wrote it: this pass's critic, never a mutator of the round."""
    out: List[str] = []
    add, who, line = _adder(parsed, out), parsed["title"], parsed["title_line"] or 1
    if not who:
        add(line, f"no `# CRITIQUE - {rid} - {critic}` title naming the critic who wrote it")
    elif who.lower() in {m.lower() for m in mutators}:
        add(line, f"written by `{who}`, a mutator of {rid}: the critic attacks ideas it did not make")
    elif who.lower() != critic.lower():
        add(line, f"names `{who}` as its critic, but this pass's critic is `{critic}`")
    return out

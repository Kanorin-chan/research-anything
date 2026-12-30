"""DIRECTIVES.md holds the user's lasting rules, not a log of everything they said."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ra_common as rc  # noqa: E402
from test_permissions import GATE, env_for, make_ws, run  # noqa: E402

RULE = ("--quote", "it has to run offline, on the phone", "--rule", "No part may need a network connection",
        "--source", "chat 2026-12-17")


def gate(ws, *args):
    return run(GATE, [args[0], "--workspace", str(ws), *args[1:]], env_for(ws.parent), ws.parent)


def recorded(ws):
    return rc.read_directives(ws)


@pytest.mark.parametrize("said", ["skip that one for now.", "Retire both", "i think thats some what correct",
                                  "do you get why i asked for letters first?"])
def test_chatter_without_a_rule_is_refused(tmp_path, said):
    ws = make_ws(tmp_path, env_for(tmp_path))
    code, out, err = gate(ws, "directive", "--quote", said, "--source", "chat 2026-12-17")
    assert code != 0 and "--rule" in err and "lasting rule" in err
    assert recorded(ws) == []


def test_filler_rule_and_whole_message_are_refused(tmp_path):
    ws = make_ws(tmp_path, env_for(tmp_path))
    assert gate(ws, "directive", "--quote", "yes do it", "--rule", "yes", "--source", "chat")[0] != 0
    code, out, err = gate(ws, "directive", "--quote", "it has to run offline. " * 20, *RULE[2:])
    assert code != 0 and "300" in err
    assert recorded(ws) == []


def test_the_printed_hint_is_refused_as_is(tmp_path):
    ws = make_ws(tmp_path, env_for(tmp_path))
    assert gate(ws, "directive", "--quote", "<the one sentence that is the rule>", *RULE[2:])[0] != 0
    assert gate(ws, "directive", *RULE[:2], "--rule", "<from now on, what must or must not happen>", *RULE[4:])[0] != 0
    assert recorded(ws) == []


def test_a_lasting_rule_is_recorded_with_what_it_binds(tmp_path):
    ws = make_ws(tmp_path, env_for(tmp_path))
    code, out, err = gate(ws, "directive", *RULE)
    assert code == 0, err
    assert [(d["id"], d["quote"], d["source"]) for d in recorded(ws)] == [("U-001", RULE[1], "chat 2026-12-17")]
    assert f"- **Rule**: {RULE[3]}" in (ws / "research" / "DIRECTIVES.md").read_text(encoding="utf-8")


def test_board_shows_the_rule_but_never_a_count(tmp_path):
    ws = make_ws(tmp_path, env_for(tmp_path))
    assert gate(ws, "directive", *RULE)[0] == 0
    full, summary = rc.render_board(ws, "full"), rc.render_board(ws, "summary")
    assert RULE[1] in full and "recorded or not" in full
    for board in (full, summary):
        assert "directive(s)" not in board and "the only rules" not in board
    assert "AI decision(s)" in summary


def test_nothing_tells_the_agent_that_only_recorded_words_count(tmp_path):
    ws = make_ws(tmp_path, env_for(tmp_path))
    resume = gate(ws, "resume")[1]
    assert "--rule" in resume and "record the real ones" not in resume
    listed = gate(ws, "directive", "--list")[1]
    assert "unless it is quoted here" not in listed and "--rule" in listed
    decided = gate(ws, "decide", "--what", "use a flat file for the cache", "--why", "the data fits in memory today")[1]
    assert "record it with `directive`" not in decided


def test_docs_say_what_a_directive_is():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "lasting rules" in skill and "Record the user's directives verbatim" not in skill
    for doc in ("SKILL.md", "README.md", "docs/REFERENCE.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for line in text.splitlines():
            assert "directive --" not in line or "--rule" in line, line[:120]

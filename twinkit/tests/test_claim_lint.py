"""``tools/claim_lint.py``: the list of ordering sentences that carry no claim.

The lint is a report, not a gate, for the repo as a whole. For the two physics
twins whose claims are attached (DCI-100) it is a gate on the map's text: every
ordering sentence in their ``anatomy.py`` carries a claim or sits on the
allowlist with a reason.
"""

from __future__ import annotations

import importlib.util
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("claim_lint", REPO / "tools" / "claim_lint.py")
assert _spec is not None and _spec.loader is not None
lint = importlib.util.module_from_spec(_spec)
import sys as _sys
_sys.modules["claim_lint"] = lint          # dataclasses looks its module up here
_spec.loader.exec_module(lint)

CLAIMED_TWINS = ["PhysicsCompute", "PhysicsMX7000"]


def _backend(tmp_path: pathlib.Path, name: str, anatomy: str) -> None:
    app = tmp_path / name / "backend" / "app"
    app.mkdir(parents=True)
    (app / "anatomy.py").write_text(anatomy, encoding="utf-8")


TOY = '''"""The hottest docstring is not prose."""
REGION = dict(
    description=(
        "The first seat gets the coolest air and is the "
        "last to throttle. The last seat is the hottest."
    ),
    note=f"Seat {1 + 1} throttles first.",
)
CLAIMS = (
    Claim(kind="coolest", subject="a", among=("a", "b"), scenario="s",
          window=(0, 1), text_ref="a", quote="coolest air"),
)
KNOWN_FALSE_CLAIMS = (
    (Claim(kind="hottest", subject="b", among=("a", "b"), scenario="s",
           window=(0, 1), text_ref="b", quote="The last seat is the hottest"),
     "the hottest seat is the first one in this toy"),
)
'''


def test_adjacent_literals_are_one_string_and_docstrings_and_markup_are_skipped():
    found = [text for _, text in lint.strings(TOY)]
    assert (
        "The first seat gets the coolest air and is the last to throttle. "
        "The last seat is the hottest."
    ) in found
    assert "Seat {} throttles first." in found
    assert not any("docstring" in text for text in found)
    assert not any("in this toy" in text or text == "coolest air" for text in found)


def test_each_phrase_is_claimed_known_false_allowed_or_unclaimed(tmp_path):
    _backend(tmp_path, "Toy", TOY)
    allow = [{"component": "Toy", "file": "anatomy.py",
              "contains": "Seat {} throttles first", "reason": "a caption"}]
    hits, stale = lint.scan(["Toy"], repo=tmp_path, allow=allow)
    assert {(h.phrase, h.status) for h in hits} == {
        ("coolest", "claimed"),
        ("last to throttle", "unclaimed"),
        ("hottest", "known-false"),
        ("throttles first", "allowed"),
    }
    assert not stale
    unclaimed = next(h for h in hits if h.status == "unclaimed")
    assert unclaimed.sentence == "The first seat gets the coolest air and is the last to throttle."


def test_an_allowlist_entry_that_matches_nothing_is_reported(tmp_path):
    _backend(tmp_path, "Toy", TOY)
    allow = [{"component": "Toy", "file": "anatomy.py",
              "contains": "a sentence that was deleted", "reason": "was a caption"}]
    _, stale = lint.scan(["Toy"], repo=tmp_path, allow=allow)
    assert stale == allow


def test_the_lint_finds_the_known_sentences():
    hits, _ = lint.scan(CLAIMED_TWINS)
    by_sentence = {(h.component, h.phrase, h.sentence): h.status for h in hits}
    assert by_sentence[(
        "PhysicsCompute", "coolest",
        "An early seat in the airstream — coolest air, last to throttle.",
    )] == "known-false"
    assert by_sentence[(
        "PhysicsCompute", "coolest",
        "These run coolest — position matters in a liquid loop too, just milder than in air.",
    )] == "claimed"
    assert any(
        h.component == "PhysicsMX7000" and h.phrase == "sets the speed" and h.status == "claimed"
        for h in hits
    )


def test_the_claimed_twins_have_no_unclaimed_sentence_on_the_map(capsys):
    assert lint.main(["--check", *CLAIMED_TWINS]) == 0, capsys.readouterr().err


def test_every_allowlist_entry_has_a_reason_and_still_matches():
    allow = lint.load_allowlist()
    assert allow, "the allowlist is empty; the two instrument sentences belong on it"
    _, stale = lint.scan()
    assert not stale, stale


def test_the_repo_wide_run_reports_and_does_not_gate(capsys):
    """Unclaimed sentences elsewhere are listed, counted and not an error."""
    assert lint.main([]) == 0
    out = capsys.readouterr().out
    last = out.strip().splitlines()[-1]
    assert last.startswith("claim_lint: ") and "unclaimed" in last
    print(last)   # shown with -s, and in the CI log on failure

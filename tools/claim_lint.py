#!/usr/bin/env python3
"""List the sentences that say how a run will order things and carry no claim.

A twin's map, tour, use cases and guided scenarios say things like "coolest
air, last to throttle" or "the hottest sled sets the speed". DCI-100 lets such
a sentence carry a ``twinkit.testing.Claim`` that a test checks on the trace.
This lint finds the ordering words in every backend's prose and reports the
ones no claim quotes.

    python3 tools/claim_lint.py                    # every backend, a count and a list
    python3 tools/claim_lint.py PhysicsCompute     # one component
    python3 tools/claim_lint.py --check PhysicsCompute PhysicsMX7000
    python3 tools/claim_lint.py --json

It is a report, not a gate: the exit status is 0 however many sentences are
unclaimed. Two things do fail it: ``--check`` names components that must have
no unclaimed sentence in their anatomy text, and an allowlist entry that no
longer matches anything is always an error, so the allowlist cannot go stale.

How a sentence counts as claimed: some ``Claim(..., quote="...")`` in the same
backend's ``app/`` or ``tests/test_claims.py`` quotes words that sit in the same string and overlap the
ordering word. A claim written in a ``KNOWN_FALSE...`` list is reported as
known false: the sentence is backed by a claim, and the trace contradicts it. How it counts as allowed: an entry of
``tools/claim_lint_allow.json`` names the component, the file and words that
overlap the ordering word, with a reason. The allowlist is for sentences that
quote a manual, define an instrument or state a rule, where there is no trace
to check; it is not for claims the trace contradicts. Those stay claims, in the
component's known-false list.

The prose is read from the source with ``ast``, so adjacent string literals
are one string, as Python sees them, and nothing is imported or run.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys
from dataclasses import asdict, dataclass

REPO = pathlib.Path(__file__).resolve().parents[1]
ALLOWLIST = pathlib.Path(__file__).with_name("claim_lint_allow.json")

#: The files whose strings are prose a reader sees on or beside the map.
PROSE_FILES = ("anatomy.py", "tour.py", "usecases.py", "presets.py")

#: Words that assert an order on the trace. Kept narrow on purpose: every
#: pattern here is one a ``Claim`` kind can back.
ORDERING = re.compile(
    r"\b(?:"
    r"coolest|coldest|hottest|warmest"
    r"|(?:first|last) to (?:throttle|slow down|slow|trip)"
    r"|(?:throttles?|throttled|slows? down|slows?|trips?) (?:first|last)"
    r"|sets? the (?:fan speed|fans|speed|rpm)"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Hit:
    component: str
    file: str           # file name under backend/app
    line: int           # where the string starts
    phrase: str         # the ordering words found
    sentence: str       # the sentence around them
    status: str         # "claimed" | "known-false" | "allowed" | "unclaimed"
    reason: str = ""    # the allowlist's reason, when allowed


def _docstrings(tree: ast.AST) -> set[int]:
    """ids of the Constant nodes that are docstrings."""
    out: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                out.add(id(body[0].value))
    return out


def _is_claim_markup(node: ast.AST) -> bool:
    """Claims are about the prose, not part of it: a call that takes
    ``quote=``, and the ``CLAIMS`` / ``KNOWN_FALSE...`` lists with their
    reasons, are not read as sentences."""
    if isinstance(node, ast.Call):
        return any(kw.arg == "quote" for kw in node.keywords)
    if isinstance(node, (ast.Assign, ast.AnnAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        return any(
            getattr(t, "id", "") == "CLAIMS" or getattr(t, "id", "").startswith("KNOWN_FALSE")
            for t in targets
        )
    return False


def strings(source: str) -> list[tuple[int, str]]:
    """Every string in a module as ``(line, text)``, docstrings left out. An
    f-string is one string with ``{}`` where a value is interpolated."""
    tree = ast.parse(source)
    skip = _docstrings(tree)
    found: list[tuple[int, str]] = []

    def walk(node: ast.AST) -> None:
        if _is_claim_markup(node):
            return
        if isinstance(node, ast.JoinedStr):
            parts = [
                v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "{}"
                for v in node.values
            ]
            found.append((node.lineno, "".join(parts)))
            return
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str) and id(node) not in skip:
                found.append((node.lineno, node.value))
            return
        for child in ast.iter_child_nodes(node):
            walk(child)

    walk(tree)
    return found


def quotes(app_dir: pathlib.Path) -> list[tuple[str, bool]]:
    """Every ``quote="..."`` passed in a backend's ``app/`` and in its
    ``tests/test_claims.py`` (where a claim lives when its sentence's module
    is not to be edited), as ``(words, known_false)``. ``Claim(...)`` takes it, and so may a local helper that
    builds claims. A quote is known false when it is written inside the
    assignment of a name that starts with ``KNOWN_FALSE``: the component's
    list of claims the trace contradicts."""
    out: list[tuple[str, bool]] = []

    def walk(node: ast.AST, known_false: bool) -> None:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(getattr(t, "id", "").startswith("KNOWN_FALSE") for t in targets):
                known_false = True
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "quote" and isinstance(kw.value, ast.Constant) \
                        and isinstance(kw.value.value, str) and kw.value.value.strip():
                    out.append((kw.value.value, known_false))
        for child in ast.iter_child_nodes(node):
            walk(child, known_false)

    tests = app_dir.parent / "tests" / "test_claims.py"
    for path in [*sorted(app_dir.glob("*.py")), *([tests] if tests.exists() else [])]:
        try:
            walk(ast.parse(path.read_text(encoding="utf-8")), False)
        except SyntaxError:
            continue
    return out


def _covers(words: str, text: str, start: int, end: int) -> bool:
    """Do ``words`` occur in ``text`` somewhere that overlaps ``[start, end)``?"""
    at = text.find(words)
    while at != -1:
        if at < end and at + len(words) > start:
            return True
        at = text.find(words, at + 1)
    return False


def _sentence(text: str, start: int, end: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind("? ", 0, start), text.rfind("! ", 0, start))
    left = 0 if left == -1 else left + 2
    stops = [i for i in (text.find(". ", end), text.find("? ", end), text.find("! ", end)) if i != -1]
    right = min(stops) + 1 if stops else len(text)
    return " ".join(text[left:right].split())


def load_allowlist(path: pathlib.Path = ALLOWLIST) -> list[dict[str, str]]:
    if not path.exists():
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))["allow"]
    for entry in entries:
        for key in ("component", "file", "contains", "reason"):
            if not str(entry.get(key, "")).strip():
                raise SystemExit(f"claim_lint: allowlist entry {entry!r} has no {key!r}")
    return entries


def components(repo: pathlib.Path = REPO) -> list[str]:
    return sorted(
        p.parent.parent.name for p in repo.glob("*/backend/app")
        if any((p / name).exists() for name in PROSE_FILES)
    )


def scan(
    names: list[str] | None = None,
    repo: pathlib.Path = REPO,
    allow: list[dict[str, str]] | None = None,
) -> tuple[list[Hit], list[dict[str, str]]]:
    """Every ordering phrase in the named components' prose, and the allowlist
    entries (of those components) that matched nothing."""
    allow = load_allowlist() if allow is None else allow
    names = components(repo) if names is None else names
    used: set[int] = set()
    hits: list[Hit] = []
    for component in names:
        app_dir = repo / component / "backend" / "app"
        claimed = quotes(app_dir)
        for file in PROSE_FILES:
            path = app_dir / file
            if not path.exists():
                continue
            for line, text in strings(path.read_text(encoding="utf-8")):
                for match in ORDERING.finditer(text):
                    start, end = match.span()
                    status, reason = "unclaimed", ""
                    backing = [bad for q, bad in claimed if _covers(q, text, start, end)]
                    if backing:
                        # One string can serve several regions (two seats
                        # share a description); false for any is known false.
                        status = "known-false" if any(backing) else "claimed"
                    else:
                        for i, entry in enumerate(allow):
                            if entry["component"] == component and entry["file"] == file \
                                    and _covers(entry["contains"], text, start, end):
                                status, reason = "allowed", entry["reason"]
                                used.add(i)
                                break
                    hits.append(Hit(
                        component, file, line, match.group(0),
                        _sentence(text, start, end), status, reason,
                    ))
    stale = [
        entry for i, entry in enumerate(allow)
        if i not in used and entry["component"] in names
    ]
    return hits, stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("components", nargs="*", help="components to read (default: all)")
    parser.add_argument("--check", nargs="+", metavar="COMPONENT", default=[],
                        help="fail if these components have an unclaimed sentence in anatomy.py")
    parser.add_argument("--json", action="store_true", help="print the hits as JSON")
    parser.add_argument("--all", action="store_true", help="list claimed and allowed sentences too")
    args = parser.parse_args(argv)

    names = sorted(set(args.components) | set(args.check)) or None
    known = set(components())
    for name in names or []:
        if name not in known:
            print(f"claim_lint: no prose files under {name}/backend/app", file=sys.stderr)
            return 2
    hits, stale = scan(names)

    if args.json:
        print(json.dumps([asdict(h) for h in hits], indent=2, ensure_ascii=False))
    else:
        shown = hits if args.all else [h for h in hits if h.status in ("unclaimed", "known-false")]
        for h in shown:
            tag = "" if h.status == "unclaimed" else f" [{h.status}]"
            print(f"{h.component}/backend/app/{h.file}:{h.line}{tag}  \"{h.phrase}\"  {h.sentence}")
        count = {
            s: sum(1 for h in hits if h.status == s)
            for s in ("claimed", "known-false", "allowed", "unclaimed")
        }
        backends = len({h.component for h in hits})
        print(
            f"claim_lint: {len(hits)} ordering phrases in {backends} backends: "
            f"{count['claimed']} claimed, {count['known-false']} claimed and known false, "
            f"{count['allowed']} allowed, {count['unclaimed']} unclaimed"
        )

    status = 0
    for entry in stale:
        print(
            f"claim_lint: stale allowlist entry, matches nothing: "
            f"{entry['component']}/{entry['file']}: {entry['contains']!r}",
            file=sys.stderr,
        )
        status = 1
    gated = [
        h for h in hits
        if h.component in args.check and h.file == "anatomy.py" and h.status == "unclaimed"
    ]
    for h in gated:
        print(
            f"claim_lint: {h.component}/backend/app/{h.file}:{h.line}: "
            f"\"{h.phrase}\" carries no claim and is not on the allowlist",
            file=sys.stderr,
        )
        status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())

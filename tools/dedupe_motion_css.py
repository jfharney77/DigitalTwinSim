#!/usr/bin/env python3
"""Remove the copied motion rules from every twin's styles.css (DCI-115).

The lit-region pulse and the fan/pump dash lines are defined once, in
``packages/twin-ui/src/styles/motion.css``, with the reduced-motion rule that
stops them. Before that they were copied into each twin's
``frontend/src/styles.css``. This tool deletes exactly the known copies and
refuses anything else:

- ``.region-active rect { animation: region-pulse 1.4s ease-in-out infinite; }``
  with its one-line comment, and the canonical ``@keyframes region-pulse``;
- ``.flow-slow|mid|fast line|path { animation: flowdash <3s|1.5s|0.6s> linear
  infinite; }`` and the canonical ``@keyframes flowdash``.

What it refuses (exit 1, and that file is left untouched): a
``@keyframes region-pulse`` or ``@keyframes flowdash`` whose body is not the
canonical one, and a ``.region-active rect`` or ``.flow-*`` rule that starts
one of those animations with other timing. Those are local variations: a
person decides whether the twin takes the shared pulse or keeps its own under
its own keyframe name (``animation-name`` on ``.region-active rect``; see
motion.css).

Other selectors that *use* the shared keyframes by name (DellAlienware's
power-path blocks) are left alone: the name resolves to the shared keyframes.

    python3 tools/dedupe_motion_css.py            # rewrite, report, exit 1 on a refusal
    python3 tools/dedupe_motion_css.py --check    # write nothing; exit 1 if any copy or variation is left
    python3 tools/dedupe_motion_css.py --repo /path/to/checkout [--check]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = "packages/twin-ui/src/styles/motion.css"

#: The keyframes motion.css owns, and their canonical bodies with whitespace removed.
CANONICAL_KEYFRAMES = {
    "region-pulse": "0%,100%{opacity:1;}50%{opacity:0.72;}",
    "flowdash": "to{stroke-dashoffset:-9;}",
}

_WS = r"\s*"
_COMMENTS = (
    r"/\* Regions carrying power/activity in the current trace step\. \*/",
    r"/\* LoopView draws the flow lines as <path>s\. \*/",
)
_LEAD = r"(?:(?:" + "|".join(_COMMENTS) + r")\s*)?"


def _rule(selector: str, body: str) -> str:
    return _LEAD + selector + _WS + r"\{" + _WS + body + _WS + r"\}[ \t]*\n?"


#: Exactly the copies that are deleted. Whitespace between tokens is free.
REMOVABLE = [
    re.compile(_rule(r"\.region-active rect", r"animation:\s*region-pulse 1\.4s ease-in-out infinite;")),
    re.compile(_rule(r"\.flow-slow (?:line|path)", r"(?:stroke-dashoffset:\s*0;\s*)?animation:\s*flowdash 3s linear infinite;")),
    re.compile(_rule(r"\.flow-mid (?:line|path)", r"animation:\s*flowdash 1\.5s linear infinite;")),
    re.compile(_rule(r"\.flow-fast (?:line|path)", r"animation:\s*flowdash 0\.6s linear infinite;")),
]

_KEYFRAMES = re.compile(r"@keyframes\s+([A-Za-z0-9_-]+)\s*\{((?:[^{}]*\{[^{}]*\})*[^{}]*)\}[ \t]*\n?")
_ANY_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_OWNED_SELECTOR = re.compile(r"\.region-active\s+rect\s*$|\.flow-(?:slow|mid|fast)\s+(?:line|path)\s*$")
_STARTS_SHARED = re.compile(r"animation(?:-name)?\s*:[^;]*\b(?:region-pulse|flowdash)\b")


def dedupe(text: str) -> tuple[str, int, list[str]]:
    """Return (new text, blocks removed, refusals) for one stylesheet."""
    removed = 0
    refusals: list[str] = []

    def drop_keyframes(m: re.Match[str]) -> str:
        nonlocal removed
        name = m.group(1)
        if name not in CANONICAL_KEYFRAMES:
            return m.group(0)
        if re.sub(r"\s+", "", m.group(2)) != CANONICAL_KEYFRAMES[name]:
            refusals.append(f"@keyframes {name} differs from the shared one: " + " ".join(m.group(2).split()))
            return m.group(0)
        removed += 1
        return ""

    out = _KEYFRAMES.sub(drop_keyframes, text)
    for pattern in REMOVABLE:
        out, n = pattern.subn("", out)
        removed += n
    # What is left on the selectors motion.css owns must not restart its animations.
    for m in _ANY_RULE.finditer(re.sub(r"/\*.*?\*/", "", out, flags=re.S)):
        selector = " ".join(m.group(1).split())
        if _OWNED_SELECTOR.search(selector) and _STARTS_SHARED.search(m.group(2)):
            refusals.append(f"{selector} {{ {' '.join(m.group(2).split())} }} is not the shared rule")
    return out, removed, refusals


def stylesheets(repo: Path) -> list[Path]:
    return sorted(repo.glob("*/frontend/src/styles.css"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if a copy or a variation is left")
    ap.add_argument("--repo", type=Path, default=ROOT)
    args = ap.parse_args(argv)

    changed: list[tuple[str, int]] = []
    refused: list[tuple[str, list[str]]] = []
    sheets = stylesheets(args.repo)
    for path in sheets:
        text = path.read_text()
        new, removed, refusals = dedupe(text)
        rel = path.relative_to(args.repo).as_posix()
        if refusals:
            refused.append((rel, refusals))
            continue
        if removed:
            changed.append((rel, removed))
            if not args.check:
                path.write_text(new)

    verb = "would remove" if args.check else "removed"
    for rel, n in changed:
        print(f"{rel}: {verb} {n} block(s)")
    for rel, why in refused:
        print(f"{rel}: REFUSED, left untouched")
        for line in why:
            print(f"    {line}")
    shared = args.repo / SHARED
    if not shared.exists():
        print(f"{SHARED} is missing: the rules would be deleted with nothing to replace them")
        return 1
    print(
        f"{len(sheets)} stylesheets: {len(changed)} {'with copies' if args.check else 'rewritten'}, "
        f"{len(refused)} refused, {len(sheets) - len(changed) - len(refused)} already clean"
    )
    if refused or (args.check and changed):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

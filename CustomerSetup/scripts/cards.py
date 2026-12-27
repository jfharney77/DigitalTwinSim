#!/usr/bin/env python3
"""Write the twin lists on the gallery cards and in the README (DCI-334).

A setup page links its twins through ``data-twin-start="<Directory>"``. This
script copies that set, in the order the page first links each twin, into:

* ``index.html``: the card's chips, between ``<!-- twins:<Folder> -->`` and
  ``<!-- /twins:<Folder> -->``;
* ``README.md``: the last column of the table between ``<!-- twins-table -->``
  and ``<!-- /twins-table -->``.

Labels come from ``twin_names.json``: ``cards`` names every twin, and
``readme`` holds the few that the README spells differently.

    python3 CustomerSetup/scripts/cards.py            # rewrite both files
    python3 CustomerSetup/scripts/cards.py --check    # fail if anything would change
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

SETUP_DIR = Path(__file__).resolve().parents[1]
NAMES = Path(__file__).with_name("twin_names.json")
TABLE_RE = re.compile(r"(<!-- twins-table -->\n)(.*?)(<!-- /twins-table -->)", re.S)
ROW_RE = re.compile(r"^\| `([^`/]+)/` \|.*\|$")


def page_twins(page_html: str) -> list[str]:
    """The twin directories a page links, in first-link order."""
    return list(dict.fromkeys(re.findall(r'data-twin-start="([^"]+)"', page_html)))


def _labels(twins: list[str], names: dict, where: str) -> list[str]:
    missing = [t for t in twins if t not in names["cards"]]
    if missing:
        raise ValueError(f"twin_names.json has no label for {', '.join(missing)}")
    overrides = names["readme"] if where == "readme" else {}
    return [overrides.get(t, names["cards"][t]) for t in twins]


def render_index(text: str, pages: dict[str, list[str]], names: dict) -> str:
    """``index.html`` with every card's chips taken from its page."""
    marked = re.findall(r"<!-- twins:([^ ]+) -->", text)
    if sorted(marked) != sorted(pages):
        odd = sorted(set(marked) ^ set(pages)) or "a repeated marker"
        raise ValueError(f"index.html: card markers and setup folders differ: {odd}")
    for folder, twins in pages.items():
        chips = "".join(f"<span>{html.escape(n)}</span>" for n in _labels(twins, names, "cards"))
        start, end = f"<!-- twins:{folder} -->", f"<!-- /twins:{folder} -->"
        block = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
        new = f'{start}<div class="twins">{chips}</div>{end}'
        text, count = block.subn(lambda _: new, text)
        if count != 1:
            raise ValueError(f"index.html: no closing marker for {folder}")
    return text


def render_readme(text: str, pages: dict[str, list[str]], names: dict) -> str:
    """``README.md`` with the table's last column taken from the pages."""
    table = TABLE_RE.search(text)
    if not table:
        raise ValueError("README.md: twins-table markers missing")
    seen, lines = [], []
    for line in table[2].splitlines():
        row = ROW_RE.match(line)
        if row and row[1] in pages:
            seen.append(row[1])
            kept = line[:-1].rstrip().rsplit(" | ", 1)[0]
            line = f"{kept} | {', '.join(_labels(pages[row[1]], names, 'readme'))} |"
        lines.append(line)
    if sorted(seen) != sorted(pages):
        raise ValueError("README.md: the table needs exactly one row for each setup folder")
    return text[: table.start(2)] + "\n".join(lines) + "\n" + text[table.end(2):]


def main(argv: list[str]) -> int:
    check = "--check" in argv
    names = json.loads(NAMES.read_text(encoding="utf-8"))
    pages = {
        p.parent.name: page_twins(p.read_text(encoding="utf-8"))
        for p in sorted(SETUP_DIR.glob("*/setup.html"))
    }
    stale = False
    for name, render in (("index.html", render_index), ("README.md", render_readme)):
        path = SETUP_DIR / name
        before = path.read_text(encoding="utf-8")
        try:
            after = render(before, pages, names)
        except ValueError as e:
            print(e)
            return 1
        if after == before:
            continue
        stale = True
        if check:
            print(f"{name}: twin lists differ from the setup pages")
        else:
            path.write_text(after, encoding="utf-8")
            print(f"wrote {name}")
    return 1 if check and stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

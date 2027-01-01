#!/usr/bin/env python3
"""Write link-preview tags into every component frontend's index.html.

A link to a twin pasted into a chat or a slide showed a bare URL. This gives
each frontend an ``og:title``, ``og:description`` and ``og:image`` (plus the
Twitter card equivalents), taken from ``components.json`` so the preview says
what the registry says.

    python3 scripts/gen_og_tags.py            # write the block into each index.html
    python3 scripts/gen_og_tags.py --check    # fail if any is missing or stale

The block sits between two marker comments and is replaced whole; nothing else
in the file is touched. The image is ``og.png`` beside the page: a 1200x630
render of the component's map thumbnail that ``scripts/gen_og_images.mjs``
draws when the hosted site is built (``scripts/build_site.sh``). It is not in
the repository, so in development the tag names a file that is not there,
which only a link-preview crawler would ever ask for.

The path is relative because the site is built to be served from any prefix.
Some crawlers want an absolute URL: set ``SITE_BASE_URL`` when building the
site and ``build_site.sh`` rewrites the tags in its copies.
"""

from __future__ import annotations

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
START = "<!-- og:start (scripts/gen_og_tags.py) -->"
END = "<!-- og:end -->"
IMAGE = "og.png"
WIDTH, HEIGHT = 1200, 630
_BLOCK = re.compile(r"[ \t]*" + re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)


def components() -> list[dict]:
    """Every component with a frontend page to tag."""
    out = []
    for c in json.loads((ROOT / "components.json").read_text())["components"]:
        if (ROOT / c["directory"] / "frontend" / "index.html").is_file():
            out.append(c)
    return out


def block(c: dict, indent: str = "    ") -> str:
    def meta(key: str, value: str, attr: str = "property") -> str:
        return f'{indent}<meta {attr}="{key}" content="{html.escape(value, quote=True)}" />'

    title = f"{c['displayName']}: a digital twin"
    lines = [
        indent + START,
        meta("og:type", "website"),
        meta("og:title", title),
        meta("og:description", c["description"]),
        meta("og:image", IMAGE),
        meta("og:image:width", str(WIDTH)),
        meta("og:image:height", str(HEIGHT)),
        meta("og:image:alt", f"The anatomy map of the {c['displayName']} twin, drawn as coloured blocks."),
        meta("twitter:card", "summary_large_image", "name"),
        indent + END,
    ]
    return "\n".join(lines) + "\n"


def tagged(text: str, c: dict) -> str:
    """``text`` with the component's block in place, inserted before </head> if new."""
    new = block(c)
    if _BLOCK.search(text):
        return _BLOCK.sub(lambda _: new, text, count=1)
    head_end = re.search(r"^[ \t]*</head>", text, re.M | re.I)
    if not head_end:
        raise ValueError("no </head>")
    return text[: head_end.start()] + new + text[head_end.start():]


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for c in components():
        path = ROOT / c["directory"] / "frontend" / "index.html"
        text = path.read_text(encoding="utf-8")
        want = tagged(text, c)
        if want != text:
            stale.append(c["directory"])
            if not check:
                path.write_text(want, encoding="utf-8")
    if check and stale:
        print(f"{len(stale)} index.html file(s) lack current link-preview tags: {', '.join(stale[:8])}"
              f"{' …' if len(stale) > 8 else ''}\nrun python3 scripts/gen_og_tags.py")
        return 1
    print("link-preview tags are current" if check or not stale else f"wrote tags into {len(stale)} index.html file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

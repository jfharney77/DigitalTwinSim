#!/usr/bin/env python3
"""Write a machine-readable sources.json beside every component's README.

Each twin cites its sources in two places: `SourceLink(label=..., url=...)`
entries in its backend data, and URLs in its README. Whether a source was
opened, read through a summary, or only seen in a search excerpt is said in
prose, so it could not be counted or checked. This collects every cited URL
into `<Component>/sources.json`:

    url          the address as cited
    label        the citation text the twin shows (from the SourceLink)
    publisher    the host, as a first guess; edit by hand
    howRead      opened | summarised | search-excerpt | mirror | not-opened |
                 unrecorded
    dateAccessed ISO date, or null when the twin did not record one
    supports     the claims this source carries; filled by hand
    citedIn      the files that cite it

`howRead` is read from the twin's own wording (a label that says "not opened"
or "search excerpt") and is `unrecorded` otherwise: the script never upgrades a
source to "opened" on its own. Fields edited by hand are kept on the next run;
only `url`, `label` and `citedIn` are rescanned.

    python3 scripts/gen_sources.py            # write or refresh every file
    python3 scripts/gen_sources.py --check     # fail if a cited URL is missing
    python3 scripts/gen_sources.py --report    # how the repo's sources were read
"""

from __future__ import annotations

import ast
import json
import pathlib
import re
import sys
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOW_READ = ["opened", "summarised", "search-excerpt", "mirror", "not-opened", "unrecorded"]
URL = re.compile(r"https?://[^\s\"'<>)\]`]+")
LOCAL = re.compile(r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0)")
HAND_FIELDS = ("publisher", "howRead", "dateAccessed", "supports", "note")

#: The twin's own words for how a source was read, most cautious first.
WORDING = [
    ("not-opened", re.compile(r"not opened|could not be opened|unopened|never opened|returned (403|404)|HTTP 40[34]", re.I)),
    ("search-excerpt", re.compile(r"search (excerpt|summar|extract|result)|second-hand|secondhand", re.I)),
    ("mirror", re.compile(r"\bmirror", re.I)),
    ("summarised", re.compile(r"summari[sz]", re.I)),
]


def components() -> list[dict]:
    data = json.loads((ROOT / "components.json").read_text())
    return [c for c in data["components"] if (ROOT / c["directory"] / "backend" / "app").is_dir()]


def clean(url: str) -> str:
    return url.rstrip(".,;:")


def labelled_urls(path: pathlib.Path) -> dict[str, str | None]:
    """URL -> citation label, from calls like SourceLink(label=..., url=...)."""
    found: dict[str, str | None] = {}
    text = path.read_text()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            url = kw.get("url")
            if isinstance(url, ast.Constant) and isinstance(url.value, str) and url.value.startswith("http"):
                label = next(
                    (kw[k].value for k in ("label", "title", "name", "credit")
                     if isinstance(kw.get(k), ast.Constant) and isinstance(kw[k].value, str)),
                    None,
                )
                found[clean(url.value)] = label
    for m in URL.finditer(text):
        found.setdefault(clean(m.group(0)), None)
    return {u: l for u, l in found.items() if not LOCAL.match(u)}


def how_read(label: str | None, context: str) -> str:
    for verdict, pattern in WORDING:
        if label and pattern.search(label):
            return verdict
    for verdict, pattern in WORDING:
        if pattern.search(context):
            return verdict
    return "unrecorded"


def scan(component: dict) -> list[dict]:
    base = ROOT / component["directory"]
    cited: dict[str, dict] = {}
    for path in sorted((base / "backend" / "app").glob("*.py")):
        for url, label in labelled_urls(path).items():
            e = cited.setdefault(url, {"label": None, "citedIn": [], "context": ""})
            e["label"] = e["label"] or label
            e["citedIn"].append(str(path.relative_to(base)))
    readme = base / "README.md"
    if readme.exists():
        for line in readme.read_text().splitlines():
            for m in URL.finditer(line):
                url = clean(m.group(0))
                if LOCAL.match(url):
                    continue
                e = cited.setdefault(url, {"label": None, "citedIn": [], "context": ""})
                e["context"] += " " + line
                if "README.md" not in e["citedIn"]:
                    e["citedIn"].append("README.md")
    out = []
    for url in sorted(cited):
        e = cited[url]
        out.append({
            "url": url,
            "label": e["label"],
            "publisher": urlparse(url).netloc.removeprefix("www."),
            "howRead": how_read(e["label"], e["context"]),
            "dateAccessed": None,
            "supports": [],
            "citedIn": sorted(set(e["citedIn"])),
        })
    return out


def merged(component: dict) -> list[dict]:
    """The rescanned entries, keeping whatever was edited by hand."""
    path = ROOT / component["directory"] / "sources.json"
    old = {e["url"]: e for e in json.loads(path.read_text())} if path.exists() else {}
    entries = scan(component)
    for e in entries:
        for field in HAND_FIELDS:
            if e["url"] in old and field in old[e["url"]]:
                e[field] = old[e["url"]][field]
        # A label or note someone wrote by hand survives when the scan finds
        # nothing to put in its place (it reads whole URL literals only).
        for field, value in old.get(e["url"], {}).items():
            if value and not e.get(field):
                e[field] = value
    return entries


def problems(component: dict) -> list[str]:
    name = component["name"]
    path = ROOT / component["directory"] / "sources.json"
    if not path.exists():
        return [f"{name}: no sources.json"]
    have = {e["url"]: e for e in json.loads(path.read_text())}
    out = []
    for e in scan(component):
        if e["url"] not in have:
            out.append(f"{name}: cites {e['url']} ({', '.join(e['citedIn'])}) but sources.json does not list it")
    cited = {e["url"] for e in scan(component)}
    for url, e in have.items():
        if url not in cited:
            out.append(f"{name}: sources.json lists {url}, which nothing cites any more")
        if e.get("howRead") not in HOW_READ:
            out.append(f"{name}: {url} has howRead {e.get('howRead')!r}")
        if not isinstance(e.get("supports"), list):
            out.append(f"{name}: {url} has no supports list")
    return out


def report() -> str:
    counts = {h: 0 for h in HOW_READ}
    thin: list[str] = []
    twins = 0
    for c in components():
        path = ROOT / c["directory"] / "sources.json"
        if not path.exists():
            continue
        twins += 1
        for e in json.loads(path.read_text()):
            counts[e["howRead"]] += 1
            if e["howRead"] in ("search-excerpt", "not-opened"):
                thin.append(f"  {c['name']}  [{e['howRead']}]  {e['url']}")
    total = sum(counts.values())
    lines = [f"{total} cited sources across {twins} components", ""]
    lines += [f"  {h:<15} {counts[h]:>4}" for h in HOW_READ]
    lines += ["", "Read from a search excerpt, or not opened:"] + (thin or ["  none"])
    return "\n".join(lines)


def main() -> int:
    known = {"--check", "--report"}
    if set(sys.argv[1:]) - known:
        # An unknown flag (or --help) must never fall through to a write.
        print(__doc__)
        return 0 if {"-h", "--help"} & set(sys.argv[1:]) else 2
    if "--report" in sys.argv:
        print(report())
        return 0
    if "--check" in sys.argv:
        found = [p for c in components() for p in problems(c)]
        for p in found:
            print(p, file=sys.stderr)
        if found:
            print("\nrun: python3 scripts/gen_sources.py", file=sys.stderr)
        return 1 if found else 0
    written = 0
    for c in components():
        path = ROOT / c["directory"] / "sources.json"
        text = json.dumps(merged(c), indent=1, ensure_ascii=False) + "\n"
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            written += 1
    print(f"wrote {written} sources.json files")
    return 0


if __name__ == "__main__":
    sys.exit(main())

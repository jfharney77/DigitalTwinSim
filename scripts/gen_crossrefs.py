#!/usr/bin/env python3
"""Find how the components refer to each other and write ``crossrefs.json``.

Every README names the twins it argues with or completes, and the backends'
prose does the same. This scans for those references, keeps the sentence that
makes each one, lays the components out by family, and writes one JSON file
that ``crossrefs.html`` draws.

    python3 scripts/gen_crossrefs.py            # write crossrefs.json
    python3 scripts/gen_crossrefs.py --check    # fail if it is stale
    python3 scripts/gen_crossrefs.py --report   # print the counts and the isolated components

**What counts as a reference.** A component's ``README.md`` or a string in its
``backend/app/*.py`` (docstrings and data, not identifiers or comments) that
contains another component's directory name as a whole word, in a sentence.
Former directory names (``aliases`` in ``components.json``) count for the
component they now name. A name that is also an ordinary word (``GPU``,
``compose``) counts only when written as a path or in backticks (``GPU/``,
`` `compose` ``), since otherwise every mention of a GPU would be an edge.
Product names without the vendor prefix ("the IR7000") are **not** matched:
they would catch too much. The scan therefore misses references written only
that way, and the page says so.

**Relations.** ``feeds`` when ``compose/catalog.py`` declares a coupling from
one to the other (asserted, tested) or the sentence says one feeds the other;
``argues with`` and ``completes`` from the sentence's own words; ``mentions``
for everything else. The last three are keyword classifications of a sentence,
not judgements, and each edge carries the sentence so a reader can check it.

**Layout.** One column per family in the landing page's order, components
stacked in each column, ordered by a fixed number of barycentre sweeps so
linked components sit near each other. No randomness, so the file is stable
between runs.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "crossrefs.json"

FAMILY_ORDER = ["accelerator", "server", "rack", "storage", "network", "facility", "platform",
                "management", "resilience", "client", "edge", "lifecycle", "composition"]
RELATIONS = ["feeds", "argues with", "completes", "mentions"]

#: Directory names that are also ordinary words: matched only as a path or in backticks.
PLAIN_WORDS = {"GPU", "compose"}

_FEEDS = re.compile(r"\b(feeds?|fed by|is the input|becomes? (the|its|a) |supplies|hands? (it|its|the)|"
                    r"consumes|drives the)\b", re.I)
_ARGUES = re.compile(r"\b(unlike|whereas|instead of|the opposite|opposite of|versus|vs\.?|argues?|argument|"
                     r"by contrast|in contrast|contrast with|rather than|other side|the counter)\b", re.I)
_COMPLETES = re.compile(r"\b(completes?|companion|pairs? with|paired with|read it with|run them together|"
                        r"together with|waits? for|the same .{0,40} from|sibling|successor|predecessor|"
                        r"picks up where|carries .{0,30} past|next to it|other half)\b", re.I)

#: After a name in a list of cross-references: optional slash and backtick, then its parenthesis.
_CLAUSE = re.compile(r"/?`?\s*\(((?:[^()]|\([^()]*\))*)\)")

# Layout, in the page's SVG units.
COL_W, ROW_H, PAD_X, PAD_Y, NODE_W, NODE_H = 250, 22, 30, 60, 210, 16
SWEEPS = 8
MAX_SENTENCE = 420


def _components() -> list[dict]:
    return json.loads((ROOT / "components.json").read_text())["components"]


def _pattern(name: str) -> re.Pattern[str]:
    if name in PLAIN_WORDS:
        return re.compile(r"`" + re.escape(name) + r"/?`|(?<![A-Za-z0-9_/])" + re.escape(name) + r"/")
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")


def _strings(path: pathlib.Path) -> list[str]:
    """The prose of one file: a README whole, a Python file's string constants."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix != ".py":
        return [text]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and len(n.value) > 20]


def _sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n", text):
        flat = re.sub(r"\s+", " ", para).strip()
        if not flat or flat.startswith("|") or flat.startswith("```"):
            continue                                  # tables and code blocks are not sentences
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z`(\[])", flat) if s.strip()]
    return out


def _trim(sentence: str, name: str) -> str:
    """At most MAX_SENTENCE characters, and always the part that has the name in it."""
    if len(sentence) <= MAX_SENTENCE:
        return sentence
    at = max(sentence.find(name), 0)
    start = 0 if at + len(name) < MAX_SENTENCE - 1 else max(0, at - MAX_SENTENCE // 2)
    cut = sentence[start: start + MAX_SENTENCE - 2].strip()
    return ("…" if start else "") + cut + ("…" if start + MAX_SENTENCE - 2 < len(sentence) else "")


def _relation(sentence: str) -> str:
    if _ARGUES.search(sentence):
        return "argues with"
    if _FEEDS.search(sentence):
        return "feeds"
    if _COMPLETES.search(sentence):
        return "completes"
    return "mentions"


def _coupling_edges(names: set[str]) -> list[dict]:
    """Couplings ``compose/catalog.py`` declares between two single components."""
    path = ROOT / "compose" / "catalog.py"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    edges = []
    for m in re.finditer(r'CouplingInfo\(\s*id="([^"]+)",\s*title="([^"]+)",\s*source="([^"]+)",\s*target="([^"]+)"', text):
        cid, title, src, dst = m.groups()
        if src in names and dst in names:
            edges.append({"from": src, "to": dst, "relation": "feeds", "asserted": True,
                          "sentence": f"Coupling {cid}: {title}. One engine's trace becomes the other's "
                                      f"scenario, with an identity asserted across the seam.",
                          "source": "compose/catalog.py"})
    return edges


def scan() -> list[dict]:
    comps = _components()
    names = {c["directory"] for c in comps}
    # One alternation finds every ordinary name in a pass; the plain words
    # (GPU, compose) keep their own stricter patterns.
    owner: dict[str, str] = {}
    for c in comps:
        owner[c["directory"]] = c["directory"]
        for alias in c.get("aliases", []) or []:
            owner.setdefault(alias, c["directory"])
    ordinary = sorted((n for n in owner if n not in PLAIN_WORDS), key=len, reverse=True)
    any_name = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(map(re.escape, ordinary)) + r")(?![A-Za-z0-9_])")
    plain = [(_pattern(n), n) for n in owner if n in PLAIN_WORDS]

    def mentions(sentence: str) -> list[tuple[str, int]]:
        """``(written name, end offset)`` of each component named in the sentence."""
        hits = [(m.group(1), m.end()) for m in any_name.finditer(sentence)]
        for pattern, name in plain:
            hits += [(name, m.end()) for m in pattern.finditer(sentence)]
        return hits

    found: dict[tuple[str, str], dict] = {}
    for c in comps:
        here = c["directory"]
        base = ROOT / here
        files = [base / "README.md"] + sorted((base / "backend" / "app").glob("*.py"))
        for path in files:
            if not path.is_file():
                continue
            for text in _strings(path):
                if not any_name.search(text) and not any(p.search(text) for p, _ in plain):
                    continue
                for sentence in _sentences(text):
                    hits = [(w, end) for w, end in mentions(sentence) if owner[w] != here]
                    listed = len({owner[w] for w, _ in hits}) >= 3
                    for written, end in hits:
                        there = owner[written]
                        said = sentence
                        if listed:
                            # A list of cross-references: each entry's own words are the
                            # parenthesis after its name, not the whole list.
                            m = _CLAUSE.match(sentence, end)
                            said = f"{written} ({m.group(1).strip()})" if m else sentence
                        key = (here, there)
                        edge = {"from": here, "to": there, "relation": _relation(said),
                                "asserted": False,
                                "sentence": _trim(said, written),
                                "source": str(path.relative_to(ROOT))}
                        old = found.get(key)
                        # Keep the most specific sentence: a named relation beats a bare
                        # mention, a README beats a backend string, then first found.
                        rank = (RELATIONS.index(edge["relation"]), 0 if path.name == "README.md" else 1)
                        if old is None or rank < old["_rank"]:
                            found[key] = {**edge, "_rank": rank}
    edges = [{k: v for k, v in e.items() if k != "_rank"} for e in found.values()]
    declared = _coupling_edges(names)
    taken = {(e["from"], e["to"]) for e in declared}
    edges = declared + [e for e in edges if (e["from"], e["to"]) not in taken]
    edges.sort(key=lambda e: (e["from"], e["to"]))
    return edges


def layout(comps: list[dict], edges: list[dict]) -> dict[str, dict]:
    """A column per family; rows ordered by barycentre sweeps. Deterministic."""
    families = [f for f in FAMILY_ORDER if any(c["family"] == f for c in comps)]
    families += sorted({c["family"] for c in comps} - set(families))
    columns = {f: sorted(c["directory"] for c in comps if c["family"] == f) for f in families}
    neighbours: dict[str, set[str]] = {c["directory"]: set() for c in comps}
    for e in edges:
        neighbours[e["from"]].add(e["to"])
        neighbours[e["to"]].add(e["from"])
    row = {name: i for col in columns.values() for i, name in enumerate(col)}
    for _ in range(SWEEPS):
        for f in families:
            def bary(name: str) -> tuple[float, str]:
                other = [row[n] for n in neighbours[name] if n not in columns[f]]
                return (sum(other) / len(other) if other else row[name], name)
            columns[f].sort(key=bary)
            for i, name in enumerate(columns[f]):
                row[name] = i
    pos = {}
    for ci, f in enumerate(families):
        for ri, name in enumerate(columns[f]):
            pos[name] = {"x": PAD_X + ci * COL_W, "y": PAD_Y + ri * ROW_H, "column": ci, "row": ri}
    return pos


def build() -> dict:
    comps = _components()
    edges = scan()
    pos = layout(comps, edges)
    linked = {e["from"] for e in edges} | {e["to"] for e in edges}
    families = [f for f in FAMILY_ORDER if any(c["family"] == f for c in comps)]
    families += sorted({c["family"] for c in comps} - set(families))
    nodes = [{"id": c["directory"], "name": c["displayName"], "family": c["family"], "status": c["status"],
              "frontendPort": c.get("frontendPort"), "description": c["description"],
              **pos[c["directory"]]} for c in sorted(comps, key=lambda c: c["directory"])]
    counts = {r: sum(1 for e in edges if e["relation"] == r) for r in RELATIONS}
    return {
        "generatedBy": "scripts/gen_crossrefs.py",
        "families": families,
        "relations": RELATIONS,
        "size": {"width": PAD_X * 2 + (len(families) - 1) * COL_W + NODE_W,
                 "height": PAD_Y + ROW_H * max(n["row"] + 1 for n in nodes) + 20,
                 "nodeWidth": NODE_W, "nodeHeight": NODE_H},
        "counts": counts,
        "nodes": nodes,
        "edges": edges,
        "isolated": sorted(n["id"] for n in nodes if n["id"] not in linked),
    }


def render() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    if "--report" in argv:
        data = json.loads(text)
        print(f"{len(data['nodes'])} components, {len(data['edges'])} references: "
              + ", ".join(f"{n} {r}" for r, n in data["counts"].items()))
        print(f"isolated ({len(data['isolated'])}): {', '.join(data['isolated']) or 'none'}")
        return 0
    if "--check" in argv:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print("crossrefs.json is stale — run python3 scripts/gen_crossrefs.py")
            return 1
        print("crossrefs.json is current")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

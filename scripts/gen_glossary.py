#!/usr/bin/env python3
"""Build the glossary and the search index from the twins' own text.

    python3 scripts/gen_glossary.py             # write glossary.json and glossary-index.json
    python3 scripts/gen_glossary.py --check     # fail if either file is stale
    python3 scripts/gen_glossary.py --report    # counts, conflicts, and what the harvest found
    python3 scripts/gen_glossary.py --conflicts # marked terms defined two ways; writes nothing
    python3 scripts/gen_glossary.py --out DIR   # write somewhere else (a site build)
    python3 scripts/gen_glossary.py DellIR7000  # print what one twin contributes; write nothing

``glossary.html`` at the repository root reads both files in the browser. No
server is involved (future_enhancements/28).

**How the twins are read.** Every live component's backend is imported
in-process, one at a time, the way ``scripts/gen_posters.py`` and
``scripts/gen_thumbnails.py`` do it, and its content routes are called as
plain functions through ``twinkit.static_dispatch`` at all five reading
levels: ``/api/anatomy``, the trace endpoint ``components.json`` names,
``/api/catalog`` and ``/api/tour``. What comes back is cut into *passages*:

    overview   the anatomy's overview                      -> #anatomy
    step       one trace step's description                -> #step=N
    catalog    one catalog category with its options       -> #components
    tour       one tour step's script                      -> #tour/<id>

A link carries a hash only when the twin's ``App.tsx`` handles that route;
otherwise it opens the twin's first page. Anatomy region descriptions
(``#anatomy``) and use cases (``/api/usecases``, ``#usecases``) are read as
well, so that a definition written there has a place to link to, but they are
not in the search index.

**Where terms come from.** Two places, kept apart in the output:

* ``marked``: the twin wrapped the definition in ``twinkit.glossary.term(name,
  text)``. The registry is cleared before each twin is imported and read after
  its routes have run. Two twins that define one marked term in different
  words are a *conflict*: listed under ``conflicts``, printed by ``--check``
  and ``--report``, and failed by ``twinkit/tests/test_glossary.py``.
* ``harvested``: no one marked it. The text already spells it out and a
  pattern found it. Three patterns, chosen because each can be checked:

      expansion   "CDU (coolant distribution unit)", "coolant distribution
                  unit (CDU)": kept only when the initials of the long form
                  spell the short one.
      short-for   "BMC, short for baseboard management controller",
                  "RDMA stands for remote direct memory access".
      called      "a regular signal, called a heartbeat": the term is the
                  words after "called", and the definition is the twin's whole
                  sentence, quoted, not a rewrite of it.

  A harvested entry is the generator's reading of a sentence, so it is
  labelled as such and shows where the sentence is. Harvested expansions that
  differ between twins are counted and shown, and do not fail anything.

**The search index** covers the standard reading level (3) of every passage:
a sorted token list with a delta-coded posting list per token (the words of
each passage and of its title), plus the passages themselves for the result
snippets. Deterministic: the same tree
gives the same two files, byte for byte.
"""

from __future__ import annotations

import importlib
import json
import pathlib
import re
import sys
import warnings
from typing import Any, Iterable

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from twinkit import glossary as marks  # noqa: E402

GLOSSARY = "glossary.json"
INDEX = "glossary-index.json"

LEVELS = (1, 2, 3, 4, 5)
#: Where a harvested definition is looked for first. The standard register is
#: what a reader lands on; the plainer levels open more jargon up.
HARVEST_ORDER = (3, 2, 1, 4, 5)
KINDS = ("overview", "step", "catalog", "tour")
#: Read so that a definition written there can be found and linked, but not
#: part of the search index: anatomy region descriptions and use cases.
LOCATED_ONLY = ("region", "usecase")
KIND_LABEL = {"overview": "Overview", "step": "Trace step", "catalog": "Catalog", "tour": "Tour",
              "region": "Anatomy", "usecase": "Use case"}
#: Links kept per twin in a term's list of appearances; the count is kept whole.
LINKS_PER_TWIN = 2
MAX_SENTENCE = 360

#: Words too common to be worth a posting list. A query drops them too.
STOPWORDS = frozenset(
    "a an and are as at be but by for from has have if in into is it its of on or so than that the "
    "their then there these they this to was were which will with".split()
)

_TOKEN = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    """The index's words: lower-case runs of letters and digits, stopwords dropped.

    ``glossary.html`` cuts a query the same way; the two must agree.
    """
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


# --- reading one twin ---------------------------------------------------------


def components(only: Iterable[str] | None = None) -> list[dict[str, Any]]:
    comps = json.loads((ROOT / "components.json").read_text())["components"]
    live = [c for c in comps if c["status"] in ("reference", "built", "partial")
            and (ROOT / c["directory"] / "backend" / "app" / "main.py").is_file()]
    if only:
        only = list(only)
        unknown = sorted(set(only) - {c["name"] for c in live})
        if unknown:
            raise SystemExit("no live component called: " + ", ".join(unknown))
        live = [c for c in live if c["name"] in only]
    return sorted(live, key=lambda c: c["name"])


def _routes(directory: pathlib.Path) -> dict[str, str]:
    """The hash each kind of passage links to, from the routes ``App.tsx`` handles."""
    path = directory / "frontend" / "src" / "App.tsx"
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    catalog = next((h for h in ("#components", "#capabilities") if f'"{h}' in text), "")
    return {
        "overview": "#anatomy" if '"#anatomy' in text else "",
        "step": "#step=" if "#step=" in text else "",
        "catalog": catalog,
        "tour": "#tour" if '"#tour' in text else "",
        "region": "#anatomy" if '"#anatomy' in text else "",
        "usecase": "#usecases" if '"#usecases' in text else "",
    }


def _steps(trace: Any) -> list[dict[str, Any]]:
    if isinstance(trace, dict):
        trace = trace.get("trace")
    if isinstance(trace, list):
        return [s for s in trace if isinstance(s, dict)]
    return []


def _join(*parts: Any) -> str:
    return " ".join(p.strip() for p in parts if isinstance(p, str) and p.strip())


def passages(bodies: dict[str, Any], routes: dict[str, str]) -> list[dict[str, Any]]:
    """One level's passages from one twin's four responses. Pure.

    ``bodies`` is ``{"anatomy": ..., "trace": ..., "catalog": ..., "tour": ...,
    "usecases": ...}`` with ``None`` for a route the twin does not have.
    """
    routes = {**dict.fromkeys(KINDS + LOCATED_ONLY, ""), **routes}
    out: list[dict[str, Any]] = []

    anatomy = bodies.get("anatomy")
    maps = anatomy if isinstance(anatomy, list) else [anatomy]
    for m in maps:
        if isinstance(m, dict) and isinstance(m.get("overview"), str) and m["overview"].strip():
            name = str(m.get("name") or "").strip()
            out.append({"kind": "overview", "id": str(m.get("id") or "") if len(maps) > 1 else "",
                        "title": name if len(maps) > 1 and name else "Overview",
                        "text": m["overview"].strip(), "hash": routes["overview"]})

    for m in maps:
        for r in (m.get("regions") or []) if isinstance(m, dict) else []:
            if isinstance(r, dict) and isinstance(r.get("description"), str) and r["description"].strip():
                rid = str(r.get("id") or "")
                out.append({"kind": "region", "id": (str(m.get("id") or "") + "/" if len(maps) > 1 else "") + rid,
                            "title": str(r.get("label") or rid).strip(),
                            "text": r["description"].strip(), "hash": routes["region"]})

    usecases = bodies.get("usecases")
    for u in usecases if isinstance(usecases, list) else []:
        if not isinstance(u, dict):
            continue
        parts = [u.get("summary")] + [n for n in (u.get("narrative") or []) if isinstance(n, str)]
        parts += [c.get("rationale") for c in (u.get("config") or []) if isinstance(c, dict)]
        text = _join(*parts)
        if text:
            out.append({"kind": "usecase", "id": str(u.get("id") or ""),
                        "title": str(u.get("title") or u.get("id") or "Use case").strip(),
                        "text": text, "hash": routes["usecase"]})

    for i, s in enumerate(_steps(bodies.get("trace"))):
        if not isinstance(s.get("description"), str) or not s["description"].strip():
            continue  # a physics tick carries numbers, not prose
        n = s.get("step") if isinstance(s.get("step"), int) and not isinstance(s.get("step"), bool) else i
        label = str(s.get("label") or "").strip()
        out.append({"kind": "step", "id": str(n), "title": label or f"Step {n}",
                    "text": s["description"].strip(),
                    "hash": f"{routes['step']}{n}" if routes["step"] else ""})

    catalog = bodies.get("catalog")
    for cat in catalog if isinstance(catalog, list) else []:
        if not isinstance(cat, dict):
            continue
        parts = [cat.get("name"), cat.get("blurb"), cat.get("description"), cat.get("limits")]
        for opt in cat.get("options") or []:
            if isinstance(opt, dict):
                parts += [opt.get("name"), opt.get("summary"), opt.get("details"), opt.get("description")]
        text = _join(*parts)
        if text:
            out.append({"kind": "catalog", "id": str(cat.get("id") or ""),
                        "title": str(cat.get("name") or cat.get("id") or "Catalog").strip(),
                        "text": text, "hash": routes["catalog"]})

    tour = bodies.get("tour")
    if isinstance(tour, dict):
        inner = tour["tour"] if isinstance(tour.get("tour"), dict) else tour
        if isinstance(inner.get("intro"), str) and inner["intro"].strip():
            out.append({"kind": "tour", "id": "", "title": str(inner.get("title") or "Guided tour").strip(),
                        "text": inner["intro"].strip(), "hash": routes["tour"]})
        for s in inner.get("steps") or []:
            if isinstance(s, dict) and isinstance(s.get("script"), str) and s["script"].strip():
                sid = str(s.get("id") or "")
                out.append({"kind": "tour", "id": sid, "title": str(s.get("title") or sid).strip(),
                            "text": s["script"].strip(),
                            "hash": f"{routes['tour']}/{sid}" if routes["tour"] and sid else routes["tour"]})
    return out


def read_twin(component: dict[str, Any]) -> dict[str, Any]:
    """One twin's passages at every level, and the terms it marked."""
    import gen_thumbnails as thumbs
    from twinkit.static_dispatch import dispatch

    directory = ROOT / component["directory"]
    routes = _routes(directory)
    by_level: dict[int, list[dict[str, Any]]] = {}
    note = ""
    marks.reset()
    with thumbs._holding_app(directory / "backend"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            app = importlib.import_module("app.main").app
        except Exception as exc:  # stated, not hidden: the twin contributes nothing
            app, note = None, f"backend did not import ({type(exc).__name__}: {exc})"

        def get(path: str | None, level: int) -> Any:
            if app is None or not path:
                return None
            try:
                status, body = dispatch(app, "GET", path, {"level": str(level)}, None)
            except Exception:
                return None
            return body if status == 200 else None

        for level in LEVELS:
            by_level[level] = passages({
                "anatomy": get("/api/anatomy", level),
                "trace": get(component.get("traceEndpoint"), level),
                "catalog": get("/api/catalog", level),
                "tour": get("/api/tour", level),
                "usecases": get("/api/usecases", level),
            }, routes)
        marked = marks.registered()
    marks.reset()
    return assemble_twin(component, by_level, marked, note)


def assemble_twin(component: dict[str, Any], by_level: dict[int, list[dict[str, Any]]],
                  marked: list[tuple[str, str]], note: str = "") -> dict[str, Any]:
    """Fold the five levels' passages into one list, each with its text per level. Pure."""
    docs: dict[tuple[str, str], dict[str, Any]] = {}
    for doc in by_level.get(3, []):
        docs[(doc["kind"], doc["id"])] = {**{k: doc[k] for k in ("kind", "id", "title", "hash")},
                                          "texts": {3: doc["text"]}}
    for level, found in by_level.items():
        for doc in found:
            slot = docs.get((doc["kind"], doc["id"]))
            if slot is not None:
                slot["texts"].setdefault(level, doc["text"])
    return {"name": component["name"], "directory": component["directory"],
            "family": component.get("family") or "", "port": component.get("frontendPort"),
            "docs": list(docs.values()), "marked": list(marked), "note": note}


# --- harvesting definitions the text already gives -----------------------------

_SKIP = frozenset("of and for the to in a an on over per with by or".split())
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’/+.]*")
_ABBR = r"[A-Za-z][A-Za-z0-9/-]{0,11}"
_ABBR_LONG = re.compile(r"(?<![\w-])(" + _ABBR + r")\s+\(([A-Za-z][^()]{3,160})\)")
_IN_PARENS = re.compile(r"\((" + _ABBR + r")\)")
#: How far back from "(CDU)" its long form is looked for.
_BEFORE = 110
_SHORT_FOR = re.compile(
    r"(?<![\w-])(" + _ABBR + r"),?\s+(?:(?:is|are|which is)\s+)?(?:short for|stands for)\s+([^.;:()]{3,120})")
_CALLED = re.compile(r"(?<![\w-])called\s+(?:(?:a|an|the|its)\s+)?(?=[A-Za-z0-9])")
#: A name ends at punctuation, at the end of the sentence, or at one of these.
#: A fourth word with none of them means the sentence ran on, and the match is
#: dropped rather than guessed at.
_CALLED_STOP = frozenset("that which because and or so when where".split())
#: A word that shows the sentence ran on inside three words ("called the
#: busbar carries it"): the match is dropped.
_CALLED_NOT_A_NAME = frozenset(
    "wakes runs carries checks takes manages does switched keeps stays holds lets reads backs hides adds "
    "uses compares shows joins connects measured would still up out off until depending difficult is are "
    "was were has have it this to for on in by from with".split()
)
#: "Dell called its rack the densest" is a verb with a subject, not a naming.
_CALLED_SUBJECT = frozenset("has have had he she they we who you i be been only ever".split())
CALLED_WORDS = 3


def _letters(abbr: str) -> str:
    """The letters an expansion has to account for: ``GPUs`` -> GPU, ``HBM3e`` -> HBM."""
    plain = re.sub(r"[^A-Za-z0-9]", "", abbr)
    plain = re.sub(r"(?<=[A-Z0-9])s$", "", plain)
    plain = re.sub(r"\d+[a-z]?$", "", plain)
    return re.sub(r"\d", "", plain)


def _is_abbreviation(abbr: str) -> bool:
    return sum(1 for ch in abbr if ch.isupper()) >= 2 and len(_letters(abbr)) >= 2


def _parts(text: str) -> list[tuple[str, int, int, bool]]:
    """``(word part, start, end, optional)``: hyphenated words split, the tail optional."""
    out = []
    for m in _WORD.finditer(text):
        word = m.group(0).rstrip(".'’")
        offset = m.start()
        for j, piece in enumerate(re.split(r"(?<=[A-Za-z0-9])[-/](?=[A-Za-z0-9])", word)):
            start = text.index(piece, offset)
            out.append((piece, start, start + len(piece), j > 0 or piece.lower() in _SKIP))
            offset = start + len(piece)
    return out


def _gives(piece: str) -> list[str]:
    """The letter runs one word part may stand for."""
    alnum = re.sub(r"[^A-Za-z0-9]", "", piece)
    if not alnum:
        return []
    runs = [alnum[0]]
    if alnum.isupper() and 1 < len(alnum) <= 6:
        runs.append(alnum)                                   # NFS in "parallel NFS"
    caps = alnum[0] + "".join(ch for ch in alnum[1:] if ch.isupper())
    if 1 < len(caps) < len(alnum):
        runs.append(caps)                                    # PowerEdge -> PE
    if alnum.lower().startswith("ex"):
        runs.append("x")                                     # heat exchanger -> Hx
    return [r.lower() for r in runs]


def _spell(letters: str, parts: list[tuple[str, int, int, bool]], start: int, whole: bool) -> int | None:
    """Index after the last part used when ``parts[start:]`` spell ``letters``, else None.

    The first part must contribute. With ``whole``, every remaining part must be
    used or optional (the long form sits just before its abbreviation).
    """
    want = letters.lower()

    def go(i: int, at: int, first: bool) -> int | None:
        if at == len(want):
            if not whole or all(p[3] for p in parts[i:]):
                return i
            return None
        if i >= len(parts) or i - start > 12:
            return None
        for run in _gives(parts[i][0]):
            if want.startswith(run, at):
                done = go(i + 1, at + len(run), False)
                if done is not None:
                    return done
        if parts[i][3] and not first:
            return go(i + 1, at, False)
        return None

    return go(start, 0, True)


def expansion_after(abbr: str, text: str) -> str | None:
    """The words at the start of ``text`` whose initials spell ``abbr``."""
    parts = _parts(text)
    if not parts:
        return None
    end = _spell(_letters(abbr), parts, 0, whole=False)
    if end is None or end < 2:
        return None
    if abbr[-1].isdigit() and end < len(parts) and parts[end][0] == abbr[-1]:
        end += 1                                             # ORv3 (Open Rack version 3)
    return text[parts[0][1]: parts[end - 1][2]]


def expansion_before(abbr: str, text: str) -> str | None:
    """The shortest run of words at the end of ``text`` whose initials spell ``abbr``."""
    parts = _parts(text)
    for start in range(len(parts) - 2, -1, -1):
        if parts[start][3] and parts[start][0].lower() in _SKIP:
            continue
        if _spell(_letters(abbr), parts, start, whole=True) is not None:
            return text[parts[start][1]: parts[-1][2]]
    return None


def _singular(abbr: str) -> str:
    return re.sub(r"(?<=[A-Z0-9])s$", "", abbr)


def sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“(\[])", flat) if s.strip()]


def harvest(text: str) -> list[dict[str, str]]:
    """Definitions one passage spells out. Pure; each is ``{term, text, how}``.

    ``how`` is ``expansion`` (initials checked), ``short-for`` or ``called``.
    For the first two ``text`` is the long form; for ``called`` it is the whole
    sentence, as written.
    """
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(term: str, definition: str, how: str) -> None:
        term, definition = term.strip(), re.sub(r"\s+", " ", definition).strip(" ,")
        key = (marks.term_key(term), how)
        if term and definition and key not in seen and marks.term_key(term) != marks.term_key(definition):
            seen.add(key)
            found.append({"term": term, "text": definition, "how": how})

    for m in _ABBR_LONG.finditer(text):
        abbr = m.group(1)
        if _is_abbreviation(abbr):
            long_form = expansion_after(abbr, m.group(2))
            if long_form:
                add(_singular(abbr), long_form, "expansion")
    for m in _IN_PARENS.finditer(text):
        abbr = m.group(1)
        if _is_abbreviation(abbr):
            # The words before the parenthesis, back to the start of their clause.
            before = re.split(r"[.;:!?()]", text[max(0, m.start() - _BEFORE): m.start()])[-1]
            long_form = expansion_before(abbr, before)
            if long_form:
                add(_singular(abbr), long_form, "expansion")
    for m in _SHORT_FOR.finditer(text):
        abbr = m.group(1)
        if not _is_abbreviation(abbr):
            continue
        long_form = expansion_after(abbr, m.group(2))
        if not long_form:
            clause = re.split(r",| - | – | — ", m.group(2))[0].strip()
            long_form = clause if 1 < len(clause.split()) <= 8 else None
        if long_form:
            add(_singular(abbr), long_form, "short-for")
    for sentence in sentences(text) if "called" in text else ():
        if len(sentence) > MAX_SENTENCE:
            continue
        for m in _CALLED.finditer(sentence):
            before = sentence[: m.start()].rstrip()
            last = re.findall(r"[\w'’-]+$", before)
            if before.endswith("so-") or not before:
                continue
            if last and (last[0].lower() in _CALLED_SUBJECT or (last[0][:1].isupper() and before != last[0])):
                continue  # "NVIDIA called it ...", "they called the ..."
            words, closed = [], False
            for w in re.findall(r"[A-Za-z0-9][\w'’/-]*|[^\w\s]", sentence[m.end():]):
                if not w[0].isalnum() or w.lower() in _CALLED_STOP:
                    closed = True
                    break
                if len(words) == CALLED_WORDS or w.lower() in _CALLED_NOT_A_NAME:
                    break
                words.append(w)
            else:
                closed = True  # the sentence ended on the name
            if words and len(words[-1]) == 1:
                continue       # "called phases A, B and C"
            name = " ".join(words).strip("'’-/")
            if closed and len(name) >= 3 and not name.isdigit():
                add(name, sentence, "called")
    return found


# --- building the two files ----------------------------------------------------


def _where(doc: dict[str, Any]) -> str:
    label = KIND_LABEL[doc["kind"]]
    if doc["kind"] == "overview":
        return label if doc["title"] == "Overview" else f"{label}: {doc['title']}"
    if doc["kind"] == "step":
        return f"{label} {doc['id']}: {doc['title']}"
    return f"{label}: {doc['title']}"


def _harvest_key(text: str) -> str:
    """Two long forms that differ only in a plural, a hyphen, a comma or a small word are one."""
    key = marks.definition_key(text).replace("-", " ").replace(",", " ").replace("/", " ").replace("version ", "v")
    words = [w for w in key.split() if w not in _SKIP]
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words)


def group_key(name: str) -> str:
    """One entry for ``chunk`` and ``chunks``, ``DIMM`` and ``DIMMs``."""
    key = marks.term_key(name)
    if len(key) > 3 and name[-1] == "s" and name[-2].isalpha() and name[-2] not in "suiSUI":
        key = key[:-1]
    return key


def _term_pattern(name: str) -> re.Pattern[str]:
    body = re.escape(name)
    if any(ch.isupper() for ch in name[1:]) or name.isupper():
        return re.compile(r"(?<![A-Za-z0-9])" + body + r"s?(?![A-Za-z0-9])")
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?:e?s)?(?![A-Za-z0-9])", re.I)


def build(twins: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(glossary, index)`` from what :func:`read_twin` returned for each twin. Pure."""
    twins = sorted(twins, key=lambda t: t["name"])
    twin_no = {t["name"]: i for i, t in enumerate(twins)}

    # The passages, in one fixed order, with their standard-level text.
    flat: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for t in twins:
        indexed = [d for d in t["docs"] if d["kind"] in KINDS]
        for doc in sorted(indexed, key=lambda d: (KINDS.index(d["kind"]), _natural(d["id"]))):
            flat.append((t, doc))

    # --- definitions: marked first, then what the text already spells out.
    # term key -> {"names": {spelling: n}, "defs": {(how, key): {...}}}
    terms: dict[str, dict[str, Any]] = {}

    def place(t: dict[str, Any], needle: str) -> dict[str, Any]:
        """Where in the twin the reader finds ``needle``: the first passage, lowest level first."""
        for level in HARVEST_ORDER:
            for doc in t["docs"]:
                if needle in doc["texts"].get(level, ""):
                    return {"twin": t["name"], "level": level, "hash": doc["hash"], "where": _where(doc)}
        return {"twin": t["name"], "level": 3, "hash": "", "where": ""}

    def record(name: str, text: str, how: str, key: str, at: dict[str, Any]) -> None:
        entry = terms.setdefault(group_key(name), {"names": {}, "defs": {}})
        entry["names"][name] = entry["names"].get(name, 0) + 1
        slot = entry["defs"].setdefault((how, key), {"text": text, "how": how, "twins": []})
        if all(x["twin"] != at["twin"] for x in slot["twins"]):
            slot["twins"].append(at)

    marked_triples: list[tuple[str, str, str]] = []
    for t in twins:
        for name, text in t["marked"]:
            marked_triples.append((name, text, t["name"]))
            record(name, text, "marked", marks.definition_key(text), place(t, text))
    marked_keys = set(terms)

    for t in twins:
        got: dict[tuple[str, str], bool] = {}
        for level in HARVEST_ORDER:
            for doc in t["docs"]:
                text = doc["texts"].get(level)
                if not text or (level != 3 and text == doc["texts"].get(3)):
                    continue
                for found in harvest(text):
                    once = (marks.term_key(found["term"]), found["how"])
                    if once in got:
                        continue
                    got[once] = True
                    how = "called" if found["how"] == "called" else "expansion"
                    key = (marks.definition_key(found["text"]) if how == "called"
                           else _harvest_key(found["text"]))
                    record(found["term"], found["text"], how, key,
                           {"twin": t["name"], "level": level, "hash": doc["hash"], "where": _where(doc)})

    # --- appearances, counted in the standard-level text the index holds.
    folded = [doc["texts"][3].casefold() for _, doc in flat]
    out_terms = []
    for key in sorted(terms, key=lambda k: (k.lstrip("'\"").casefold(), k)):
        entry = terms[key]
        name = sorted(entry["names"], key=lambda n: (-entry["names"][n], len(n), n))[0]
        pattern = _term_pattern(name)
        needle = name.casefold()
        per_twin: dict[str, dict[str, Any]] = {}
        for n, (t, doc) in enumerate(flat):
            if needle in folded[n] and pattern.search(doc["texts"][3]):
                slot = per_twin.setdefault(t["name"], {"twin": t["name"], "count": 0, "links": []})
                slot["count"] += 1
                if len(slot["links"]) < LINKS_PER_TWIN:
                    slot["links"].append({"hash": doc["hash"], "where": _where(doc)})
        order = {"marked": 0, "expansion": 1, "called": 2}
        definitions = sorted(entry["defs"].values(),
                             key=lambda d: (order[d["how"]], -len(d["twins"]), len(d["text"]), d["text"]))
        for d in definitions:
            d["twins"].sort(key=lambda x: x["twin"])
        # "Defined differently": two marked wordings (a conflict), or two long
        # forms the harvest found. A marked phrase beside a harvested long form
        # is one term said two useful ways, not a disagreement.
        differs = any(sum(1 for d in definitions if d["how"] == how) > 1 for how in ("marked", "expansion"))
        out_terms.append({
            "term": name,
            "origin": "marked" if key in marked_keys else "harvested",
            "differs": differs,
            "definitions": definitions,
            "appears": [per_twin[n] for n in sorted(per_twin)],
        })

    found_conflicts = [{"term": c.term, "definitions": [{"text": text, "twins": list(names)}
                                                        for text, names in c.definitions]}
                       for c in marks.conflicts(marked_triples)]

    # --- the search index over the standard level.
    posting: dict[str, list[int]] = {}
    docs_out = []
    for n, (t, doc) in enumerate(flat):
        docs_out.append([twin_no[t["name"]], KINDS.index(doc["kind"]), doc["hash"], doc["title"], doc["texts"][3]])
        for tok in sorted(set(tokens(doc["title"] + " " + doc["texts"][3]))):
            posting.setdefault(tok, []).append(n)
    words = sorted(posting)

    def delta(ids: list[int]) -> list[int]:
        return [ids[0]] + [b - a for a, b in zip(ids, ids[1:])]

    twin_rows = [{"name": t["name"], "directory": t["directory"], "family": t["family"], "port": t["port"]}
                 for t in twins]
    glossary = {
        "generatedBy": "scripts/gen_glossary.py",
        "counts": {
            "terms": len(out_terms),
            "marked": sum(1 for e in out_terms if e["origin"] == "marked"),
            "harvested": sum(1 for e in out_terms if e["origin"] == "harvested"),
            "harvestedThatDiffer": sum(1 for e in out_terms if e["origin"] == "harvested" and e["differs"]),
            "conflicts": len(found_conflicts),
            "twins": len(twins),
            "passages": len(flat),
        },
        "levels": {"1": "Novice", "2": "Plain", "3": "Standard", "4": "Technical", "5": "Expert"},
        "twins": twin_rows,
        "conflicts": found_conflicts,
        "notes": [f"{t['name']}: {t['note']}" for t in twins if t.get("note")],
        "terms": out_terms,
    }
    index = {
        "generatedBy": "scripts/gen_glossary.py",
        "level": 3,
        "kinds": list(KINDS),
        "kindLabels": [KIND_LABEL[k] for k in KINDS],
        "stopwords": sorted(STOPWORDS),
        "twins": twin_rows,
        "docs": docs_out,
        "tokens": words,
        "postings": [delta(posting[w]) for w in words],
    }
    return glossary, index


def _natural(text: str) -> tuple[int, int, str]:
    return (0, int(text), "") if text.isdigit() else (1, 0, text)


def search(index: dict[str, Any], query: str, limit: int = 50) -> list[int]:
    """Passage numbers matching every word of ``query``; the last word may be a prefix.

    The reference for the search in ``glossary.html``, which does the same
    thing in the browser. Kept here so the index format has one reader a test
    can call without a browser.
    """
    import bisect

    wanted = tokens(query)
    if not wanted:
        return []
    words = index["tokens"]
    hit: set[int] | None = None
    for n, tok in enumerate(wanted):
        ids: set[int] = set()
        lo = bisect.bisect_left(words, tok)
        hi = lo
        if n == len(wanted) - 1:
            while hi < len(words) and words[hi].startswith(tok):
                hi += 1
        elif hi < len(words) and words[hi] == tok:
            hi += 1
        for at in range(lo, hi):
            total = 0
            for step in index["postings"][at]:
                total += step
                ids.add(total)
        hit = ids if hit is None else hit & ids
        if not hit:
            return []
    return sorted(hit or ())[:limit]


# --- writing -------------------------------------------------------------------


def _dump_rows(data: dict[str, Any], rows_keys: tuple[str, ...]) -> str:
    """JSON with one row per line under ``rows_keys``, so a diff shows what changed."""
    head = {k: v for k, v in data.items() if k not in rows_keys}
    text = json.dumps(head, indent=1, ensure_ascii=False)
    assert text.endswith("\n}")
    text = text[:-2]
    for key in rows_keys:
        rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in data[key])
        text += f',\n "{key}": [\n{rows}\n ]'
    return text + "\n}\n"


def render(only: Iterable[str] | None = None) -> tuple[str, str, dict[str, Any]]:
    glossary, index = build([read_twin(c) for c in components(only)])
    return (_dump_rows(glossary, ("terms",)), _dump_rows(index, ("docs", "tokens", "postings")), glossary)


def report(glossary: dict[str, Any]) -> str:
    c = glossary["counts"]
    lines = [f"{c['terms']} terms ({c['marked']} marked with term(), {c['harvested']} harvested from the text) "
             f"across {c['twins']} twins and {c['passages']} passages",
             f"{c['harvestedThatDiffer']} harvested terms are expanded differently in different twins"]
    lines += glossary["notes"]
    if glossary["conflicts"]:
        lines.append(f"{c['conflicts']} marked term(s) defined differently:")
        for conflict in glossary["conflicts"]:
            lines.append(f"  '{conflict['term']}'")
            for d in conflict["definitions"]:
                lines.append(f"    {', '.join(d['twins'])}: {d['text']}")
    else:
        lines.append("no marked term is defined two ways")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    args = list(argv)
    out = ROOT
    check = show = only_conflicts = False
    names: list[str] = []
    while args:
        a = args.pop(0)
        if a == "--check":
            check = True
        elif a == "--report":
            show = True
        elif a == "--conflicts":
            only_conflicts = True
        elif a == "--out":
            out = pathlib.Path(args.pop(0)).resolve()
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-"):
            raise SystemExit(f"unknown option {a}")
        else:
            names.append(a)

    if names:  # a look at what some twins contribute; the files hold every twin, so nothing is written
        glossary_text, _, glossary = render(names)
        print(report(glossary))
        for e in glossary["terms"]:
            for d in e["definitions"]:
                print(f"  [{d['how']}] {e['term']}: {d['text'][:110]}")
        return 1 if glossary["conflicts"] else 0

    glossary_text, index_text, glossary = render()
    if only_conflicts:
        print("\n".join(report(glossary).splitlines()[2:]))
        return 1 if glossary["conflicts"] else 0
    if show:
        print(report(glossary))
        for e in glossary["terms"]:
            if e["differs"]:
                print(f"  {e['term']}: " + " | ".join(
                    f"[{d['how']}] {d['text']}" for d in e["definitions"] if d["how"] != "called"))
        return 0
    if check:
        stale = [name for name, text in ((GLOSSARY, glossary_text), (INDEX, index_text))
                 if not (out / name).is_file() or (out / name).read_text(encoding="utf-8") != text]
        for conflict in glossary["conflicts"]:
            print(f"conflict: '{conflict['term']}' is defined differently by "
                  + " and by ".join(", ".join(d["twins"]) for d in conflict["definitions"]))
        if stale:
            print(f"{' and '.join(stale)} stale: run python3 scripts/gen_glossary.py")
            return 1
        print(f"{GLOSSARY} and {INDEX} are current")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    (out / GLOSSARY).write_text(glossary_text, encoding="utf-8")
    (out / INDEX).write_text(index_text, encoding="utf-8")
    print(f"wrote {GLOSSARY} and {INDEX}: " + report(glossary).splitlines()[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

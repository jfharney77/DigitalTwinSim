"""The glossary and the search across every twin (future_enhancements/28).

Three things are checked. ``twinkit.glossary.term`` is a no-op on the text and
safe in a pure module. Two twins that mark one term with different definitions
are reported, by the helper and by the generator. And the generated files are
current, link only to routes the twins handle, and answer a search for every
term, both in the generator's own reader and in the code ``glossary.html``
runs in the browser.
"""

from __future__ import annotations

import importlib
import atexit
import functools
import tempfile
import json
import pathlib
import re
import shutil
import subprocess
import sys
import textwrap

import pytest

from twinkit import glossary
from twinkit.testing import assert_engine_is_pure

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import gen_glossary as gen
finally:
    sys.path.pop(0)

COMPONENTS = {c["name"]: c for c in json.loads((ROOT / "components.json").read_text())["components"]}


@functools.lru_cache(maxsize=1)
def _written() -> pathlib.Path:
    """The two files as the generator writes them now. They are built, not stored
    (IMP-281), so the tests make their own copy, once, and never read the checkout's."""
    out = pathlib.Path(tempfile.mkdtemp(prefix="glossary-"))
    atexit.register(shutil.rmtree, out, ignore_errors=True)
    run = subprocess.run([sys.executable, "scripts/gen_glossary.py", "--out", str(out)], cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    return out


@functools.lru_cache(maxsize=1)
def _files() -> tuple[dict, dict]:
    return tuple(json.loads((_written() / name).read_text(encoding="utf-8")) for name in ("glossary.json", "glossary-index.json"))


# --- term() ------------------------------------------------------------------


def test_term_returns_the_text_unchanged_and_registers_it():
    book = glossary.Glossary()
    text = "a solid copper bar that carries the rack's current"
    assert book.term("busbar", text) is text
    assert book.term("busbar", text) is text, "registering twice is not an error"
    assert book.registered() == [("busbar", text)]
    book.reset()
    assert book.registered() == []


def test_term_composes_with_a_sentence_and_leaves_it_byte_identical():
    book = glossary.Glossary()
    plain = "The busbar, a solid copper bar that carries the rack's current, goes live last."
    marked = "The busbar, " + book.term("busbar", "a solid copper bar that carries the rack's current") + ", goes live last."
    assert marked == plain


def test_term_refuses_what_cannot_be_a_definition():
    book = glossary.Glossary()
    with pytest.raises(ValueError):
        book.term("busbar", "  ")
    with pytest.raises(ValueError):
        book.term("", "a bar")
    with pytest.raises(TypeError):
        book.term("busbar", None)  # type: ignore[arg-type]


def test_the_registry_is_bounded_and_still_returns_the_text():
    book = glossary.Glossary(max_registered=2)
    for n in range(5):
        assert book.term(f"t{n}", f"definition {n}") == f"definition {n}"
    assert len(book.registered()) == 2


def test_the_module_is_pure_and_so_is_a_module_that_uses_it(tmp_path, monkeypatch):
    """``engine.py`` and ``tour.py`` are AST-checked; importing ``term`` must not fail them."""
    assert_engine_is_pure(glossary)
    tree = __import__("ast").parse(pathlib.Path(glossary.__file__).read_text())
    imported = {n.module if isinstance(n, __import__("ast").ImportFrom) else n.names[0].name
                for n in __import__("ast").walk(tree)
                if isinstance(n, (__import__("ast").Import, __import__("ast").ImportFrom))}
    assert imported == {"__future__", "typing"}, f"twinkit.glossary imports {sorted(imported)}"

    (tmp_path / "pure_prose_fixture.py").write_text(textwrap.dedent('''
        from twinkit.glossary import term
        SCRIPT = "This box is the CDU, " + term("CDU", "a coolant distribution unit") + "."
    '''))
    monkeypatch.syspath_prepend(str(tmp_path))
    glossary.reset()
    module = importlib.import_module("pure_prose_fixture")
    try:
        assert_engine_is_pure(module)
        assert module.SCRIPT == "This box is the CDU, a coolant distribution unit."
        assert glossary.registered() == [("CDU", "a coolant distribution unit")]
    finally:
        glossary.reset()
        sys.modules.pop("pure_prose_fixture", None)


# --- two twins, one term, two definitions -------------------------------------


def test_two_twins_defining_one_term_differently_is_reported():
    found = glossary.conflicts([
        ("busbar", "a solid copper bar that carries the rack's current", "DellIR7000"),
        ("Busbar", "the cable that joins two servers", "NvidiaKyber800VDC"),
        ("CDU", "a coolant distribution unit", "DellIR7000"),
    ])
    assert [c.term for c in found] == ["busbar"]
    assert {twins for _, twins in found[0].definitions} == {("DellIR7000",), ("NvidiaKyber800VDC",)}
    said = found[0].describe()
    assert "DellIR7000" in said and "NvidiaKyber800VDC" in said and "the cable that joins two servers" in said


def test_the_same_definition_in_two_twins_is_not_a_conflict():
    assert glossary.conflicts([
        ("busbar", "a solid copper bar that carries the rack's current", "DellIR7000"),
        ("Busbar", "A solid copper bar that carries the rack’s  current.", "NvidiaKyber800VDC"),
        ("CDU", "the coolant distribution unit", "A"),
        ("CDU", "coolant distribution unit", "B"),
    ]) == []


def test_one_twin_defining_a_term_two_ways_is_reported_too():
    found = glossary.conflicts([("credit", "permission to send one frame", "A"),
                                ("credit", "a refund", "A")])
    assert len(found) == 1 and len(found[0].definitions) == 2


def _twin(name: str, text: str, marked: list[tuple[str, str]]) -> dict:
    doc = {"kind": "step", "id": "2", "title": "Power", "text": text, "hash": "#step=2"}
    component = {"name": name, "directory": name, "family": "rack", "frontendPort": 5000}
    return gen.assemble_twin(component, {3: [doc]}, marked)


def test_the_generator_reports_the_conflict_and_where_each_definition_is():
    a = "a solid copper bar that carries the rack's current"
    b = "the cable that joins two servers"
    built, _ = gen.build([_twin("TwinA", f"The busbar, {a}, goes live.", [("busbar", a)]),
                          _twin("TwinB", f"A busbar is {b}.", [("busbar", b)])])
    assert built["counts"]["conflicts"] == 1
    assert built["conflicts"] == [{"term": "busbar", "definitions": [
        {"text": a, "twins": ["TwinA"]}, {"text": b, "twins": ["TwinB"]}]}]
    entry = next(e for e in built["terms"] if e["term"] == "busbar")
    assert entry["origin"] == "marked" and entry["differs"]
    assert [d["twins"][0]["hash"] for d in entry["definitions"]] == ["#step=2", "#step=2"]
    assert "'busbar'" in gen.report(built) and "TwinB" in gen.report(built)

    agreed, _ = gen.build([_twin("TwinA", f"The busbar, {a}, goes live.", [("busbar", a)]),
                           _twin("TwinB", f"Here the busbar is {a}.", [("busbar", a)])])
    assert agreed["conflicts"] == []
    entry = next(e for e in agreed["terms"] if e["term"] == "busbar")
    assert not entry["differs"] and [t["twin"] for t in entry["definitions"][0]["twins"]] == ["TwinA", "TwinB"]


def test_no_marked_term_in_the_repository_is_defined_two_ways():
    built, _ = _files()
    said = "\n".join(
        f"'{c['term']}': " + " | ".join(f"{', '.join(d['twins'])}: {d['text']}" for d in c["definitions"])
        for c in built["conflicts"])
    assert not built["conflicts"], (
        "two twins mark one term with different definitions. Use the same words in both, "
        "or qualify one name (\"domain (NVLink)\"):\n" + said)


# --- a real backend, read the way the generator reads the twins ----------------


def test_a_marked_term_in_a_backend_becomes_an_entry_with_a_deep_link(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    app_dir = tmp_path / "FakeTwin" / "backend" / "app"
    app_dir.mkdir(parents=True)
    (app_dir / "__init__.py").write_text("")
    (app_dir / "tour.py").write_text(textwrap.dedent('''
        from twinkit.glossary import term
        SCRIPT = ("This box is the CDU, "
                  + term("CDU", "the pump and heat exchanger that move heat from the rack's loop to the building's")
                  + ". Nothing else in the rack touches facility water.")
    '''))
    (app_dir / "main.py").write_text(textwrap.dedent('''
        from fastapi import FastAPI
        from .tour import SCRIPT
        app = FastAPI()

        @app.get("/api/anatomy")
        def anatomy(level: int = 3):
            return {"id": "fake", "name": "Fake twin", "overview": "A rack with a CDU in it."}

        @app.get("/api/tour")
        def tour(level: int = 3):
            return {"tour": {"title": "Tour", "intro": "", "steps": [
                {"id": "the-cdu", "title": "The CDU", "script": SCRIPT}]}}
    '''))
    ui = tmp_path / "FakeTwin" / "frontend" / "src"
    ui.mkdir(parents=True)
    (ui / "App.tsx").write_text('if (h.startsWith("#anatomy")) {} if (h.startsWith("#tour")) {}')
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    twin = gen.read_twin({"name": "FakeTwin", "directory": "FakeTwin", "family": "rack",
                          "frontendPort": 5999, "traceEndpoint": None})
    assert not twin["note"], twin["note"]
    assert [m[0] for m in twin["marked"]] == ["CDU"]
    built, index = gen.build([twin])
    entry = next(e for e in built["terms"] if e["term"] == "CDU")
    assert entry["origin"] == "marked"
    place = entry["definitions"][0]["twins"][0]
    assert (place["twin"], place["hash"], place["level"]) == ("FakeTwin", "#tour/the-cdu", 3)
    assert {a["twin"] for a in entry["appears"]} == {"FakeTwin"} and entry["appears"][0]["count"] == 2
    assert [index["docs"][n][2] for n in gen.search(index, "facility wat")] == ["#tour/the-cdu"]
    assert glossary.registered() == [], "the generator leaves the registry empty for the next twin"


# --- harvesting ---------------------------------------------------------------


@pytest.mark.parametrize("text, term, definition", [
    ("An in-rack coolant distribution unit (CDU) pumps the loop.", "CDU", "coolant distribution unit"),
    ("The iDRAC9 (integrated Dell Remote Access Controller) wakes first.", "iDRAC9",
     "integrated Dell Remote Access Controller"),
    ("It trains thousands of graphics processing units (GPUs) at once.", "GPU", "graphics processing units"),
    ("WWPNs (World Wide Port Names, a Fibre Channel port's address) are zoned.", "WWPN", "World Wide Port Names"),
    ("HBM3e (high-bandwidth memory, the DRAM stacked beside each GPU) fills.", "HBM3e", "high-bandwidth memory"),
    ("The rear door is an RDHx (rear-door heat exchanger).", "RDHx", "rear-door heat exchanger"),
    ("Dell calls it PERC, short for PowerEdge RAID Controller.", "PERC", "PowerEdge RAID Controller"),
    ("KVM stands for keyboard, video, mouse.", "KVM", "keyboard, video, mouse"),
    ("NVMe, short for Non-Volatile Memory Express, is the fast way.", "NVMe", "Non-Volatile Memory Express"),
    ("This is ORv3 (Open Rack version 3) power.", "ORv3", "Open Rack version 3"),
])
def test_harvest_finds_an_abbreviation_beside_its_long_form(text, term, definition):
    assert {"term": term, "text": definition} in [{k: f[k] for k in ("term", "text")} for f in gen.harvest(text)]


@pytest.mark.parametrize("text", [
    "The rack takes 132 kW (Dell) at full load.",                 # a source, not an abbreviation
    "Each sled has a SoC (to 72 cores) and two fans.",            # the initials do not spell it
    "DRAM (separate from host RAM) holds the model.",
    "One network card (NIC) per sled.",                           # true, but not checkable by initials
    "The site stands for hundreds like it.",                      # "stands for" with no abbreviation
    "Dell called its 96 GPUs per rack the industry's highest density.",   # a verb with a subject
    "A copper rail called the busbar carries it to every position.",      # the name does not end
    "The vault only ever called out, never listened.",
    "The so-called air gap is a schedule.",
])
def test_harvest_leaves_alone_what_it_cannot_check(text):
    assert gen.harvest(text) == []


def test_harvest_quotes_the_whole_sentence_for_a_called_term():
    text = "The fans slow down. A regular signal the program sends, called a heartbeat, is no longer arriving. So it stops."
    assert gen.harvest(text) == [{"term": "heartbeat", "how": "called",
                                  "text": "A regular signal the program sends, called a heartbeat, is no longer arriving."}]


def test_harvested_and_marked_entries_are_labelled_apart():
    text = "The CDU (coolant distribution unit) fills the loop through the busbar's neighbour, the manifold."
    built, _ = gen.build([_twin("TwinA", text, [("manifold", "the manifold")])])
    origin = {e["term"]: e["origin"] for e in built["terms"]}
    assert origin == {"CDU": "harvested", "manifold": "marked"}
    assert built["counts"]["marked"] == 1 and built["counts"]["harvested"] == 1
    how = {e["term"]: [d["how"] for d in e["definitions"]] for e in built["terms"]}
    assert how == {"CDU": ["expansion"], "manifold": ["marked"]}


def test_a_marked_phrase_beside_a_harvested_long_form_is_not_a_disagreement():
    text = "The CDU (coolant distribution unit) is the pump and heat exchanger between two loops."
    built, _ = gen.build([_twin("TwinA", text, [("CDU", "the pump and heat exchanger between two loops")])])
    entry = built["terms"][0]
    assert [d["how"] for d in entry["definitions"]] == ["marked", "expansion"]
    assert entry["origin"] == "marked" and not entry["differs"] and built["conflicts"] == []

    two = gen.build([_twin("TwinA", "A SoC (system-on-chip) runs it.", []),
                     _twin("TwinB", "The SOC (security operations centre) is paged.", [])])[0]
    assert two["terms"][0]["differs"] and two["counts"]["harvestedThatDiffer"] == 1 and two["conflicts"] == []


def test_a_definition_in_a_region_or_a_use_case_is_located_but_not_indexed():
    component = {"name": "TwinA", "directory": "TwinA", "family": "rack", "frontendPort": 5000}
    routes = {"overview": "#anatomy", "region": "#anatomy", "usecase": "#usecases"}
    docs = gen.passages({
        "anatomy": {"id": "a", "name": "A", "overview": "A rack.", "regions": [
            {"id": "vault", "label": "Vault", "description": "Holds the clean room, isolated compute for rehearsals."}]},
        "usecases": [{"id": "u", "title": "Recovery", "summary": "Restore from the vault.", "narrative": ["Step one."]}],
    }, routes)
    assert [(d["kind"], d["hash"]) for d in docs] == [("overview", "#anatomy"), ("region", "#anatomy"), ("usecase", "#usecases")]
    twin = gen.assemble_twin(component, {3: docs}, [("clean room", "isolated compute for rehearsals")])
    built, index = gen.build([twin])
    place = built["terms"][0]["definitions"][0]["twins"][0]
    assert (place["hash"], place["where"]) == ("#anatomy", "Anatomy: Vault")
    assert [index["kinds"][d[1]] for d in index["docs"]] == ["overview"]


# --- the generated files -------------------------------------------------------


def test_the_files_made_from_every_twins_text_are_built_and_never_stored():
    """Two branches that each change a twin's text would both rewrite them, and every merge would conflict (IMP-281)."""
    made = ["glossary.json", "glossary-index.json", "crossrefs.json"]
    stored = subprocess.run(["git", "ls-files", *made], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert stored == []
    ignored = (ROOT / ".gitignore").read_text().splitlines()
    assert all(f"/{name}" in ignored for name in made)
    build = (ROOT / "scripts" / "build_site.sh").read_text()
    assert "gen_glossary.py" in build and "gen_crossrefs.py" in build, "the hosted site has to make them itself"


def test_every_entry_has_a_definition_a_twin_and_a_label():
    built, index = _files()
    assert built["notes"] == [], "a twin's backend did not import when the glossary was written: " + "; ".join(built["notes"])
    live = {c["name"] for c in gen.components()}
    assert {t["name"] for t in built["twins"]} == live == {t["name"] for t in index["twins"]}
    assert built["counts"]["terms"] == len(built["terms"]) > 100, "the harvest found almost nothing"
    assert built["counts"]["marked"] + built["counts"]["harvested"] == len(built["terms"])
    assert built["counts"]["passages"] == len(index["docs"]) > 1000
    names = [e["term"] for e in built["terms"]]
    assert len({gen.group_key(n) for n in names}) == len(names), "one term is listed twice"
    for e in built["terms"]:
        assert e["origin"] in ("marked", "harvested"), e["term"]
        assert e["definitions"], e["term"]
        hows = {d["how"] for d in e["definitions"]}
        assert hows <= {"marked", "expansion", "called"}
        assert ("marked" in hows) == (e["origin"] == "marked"), e["term"]
        for d in e["definitions"]:
            assert d["text"].strip() and d["twins"], e["term"]
            for place in d["twins"]:
                assert place["twin"] in COMPONENTS and place["level"] in (1, 2, 3, 4, 5)
        for a in e["appears"]:
            assert a["twin"] in COMPONENTS and 1 <= len(a["links"]) <= a["count"]


def test_every_deep_link_is_a_route_the_twin_handles():
    built, index = _files()
    app = {name: (ROOT / c["directory"] / "frontend" / "src" / "App.tsx") for name, c in COMPONENTS.items()}
    source = {name: path.read_text(encoding="utf-8", errors="replace") for name, path in app.items() if path.is_file()}
    links = [(index["twins"][d[0]]["name"], d[2]) for d in index["docs"]]
    for e in built["terms"]:
        links += [(p["twin"], p["hash"]) for d in e["definitions"] for p in d["twins"]]
        links += [(a["twin"], link["hash"]) for a in e["appears"] for link in a["links"]]
    assert any(h.startswith("#step=") for _, h in links) and any(h.startswith("#tour/") for _, h in links)
    for twin, link in set(links):
        if not link:
            continue  # opens the twin's first page
        route = re.match(r"#[a-z]+=?", link).group(0)
        assert route in source[twin], f"{twin} has no {route} route, but the glossary links {link}"


def test_a_harvested_sentence_is_still_in_the_twin_it_is_quoted_from():
    """A sample, re-read from the backend: the quote is the twin's text, not the generator's."""
    built, _ = _files()
    quoted = [(e["term"], d) for e in built["terms"] for d in e["definitions"] if d["how"] == "called"]
    assert quoted
    by_twin: dict[str, list[tuple[str, dict]]] = {}
    for term, d in quoted:
        by_twin.setdefault(d["twins"][0]["twin"], []).append((term, d))
    for twin in sorted(by_twin)[:3]:
        read = gen.read_twin(COMPONENTS[twin])
        everything = " ".join(re.sub(r"\s+", " ", t) for doc in read["docs"] for t in doc["texts"].values())
        for term, d in by_twin[twin]:
            assert d["text"] in everything, f"{twin} no longer says: {d['text']}"
            # One entry holds "cold plate" and "cold plates"; the sentence has either.
            assert gen.group_key(term) in d["text"].casefold(), (term, d["text"])


# --- search --------------------------------------------------------------------


def test_search_returns_a_result_for_every_glossary_term():
    """The generator's reader: every term used in a passage is found there."""
    built, index = _files()
    for e in built["terms"]:
        used = sum(a["count"] for a in e["appears"])
        places = [p for d in e["definitions"] for p in d["twins"]]
        assert places, f"{e['term']} has no twin to open"
        if not gen.tokens(e["term"]):
            continue
        hits = gen.search(index, e["term"], limit=10 ** 6)
        if used:
            assert hits, f"'{e['term']}' is used in {used} passages and the search finds none"
            assert len(hits) >= used, f"'{e['term']}': {used} uses, {len(hits)} hits"


def test_the_page_search_returns_every_term_and_agrees_with_the_generator(tmp_path):
    """The code ``glossary.html`` runs, under node, against the generated files."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to run the search in glossary.html")
    page = (ROOT / "glossary.html").read_text(encoding="utf-8")
    core = re.search(r"/\* search-core:start.*?\*/(.*?)/\* search-core:end \*/", page, re.S)
    assert core, "glossary.html lost its search-core markers"
    (tmp_path / "core.js").write_text(core.group(1), encoding="utf-8")
    (tmp_path / "run.js").write_text(textwrap.dedent('''
        const S = require("./core.js");
        const fs = require("fs");
        const glossary = JSON.parse(fs.readFileSync(process.argv[2]));
        const ready = S.prepare(JSON.parse(fs.readFileSync(process.argv[3])));
        const out = glossary.terms.map((e) => {
          const terms = S.searchTerms(glossary, e.term);
          return { term: e.term, first: terms.length ? glossary.terms[terms[0]].term : null,
                   docs: S.searchDocs(ready, e.term, null).map((x) => x.doc).sort((a, b) => a - b) };
        });
        const extra = ["coolant distr", "the of and", "heat exchanger loop", "zzzzqq"].map(
          (q) => ({ q, docs: S.searchDocs(ready, q, null).map((x) => x.doc).sort((a, b) => a - b) }));
        const only = S.searchDocs(ready, "coolant", { tour: true }).every((x) => ready.index.kinds[ready.index.docs[x.doc][1]] === "tour");
        process.stdout.write(JSON.stringify({ out, extra, only, snippet: S.snippet("a b c coolant d e f", ["coolant"], 12) }));
    '''), encoding="utf-8")
    run = subprocess.run([node, "run.js", str(_written() / "glossary.json"), str(_written() / "glossary-index.json")],
                         cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    got = json.loads(run.stdout)
    built, index = _files()
    assert len(got["out"]) == len(built["terms"])
    for row, entry in zip(got["out"], built["terms"]):
        assert row["first"] == entry["term"], f"searching '{entry['term']}' lists '{row['first']}' first"
        assert row["docs"] == gen.search(index, entry["term"], limit=10 ** 6), (
            f"the page and the generator disagree about '{entry['term']}'")
        if entry["appears"]:
            assert row["docs"], f"the page finds no passage for '{entry['term']}'"
    for row in got["extra"]:
        assert row["docs"] == gen.search(index, row["q"], limit=10 ** 6), row["q"]
    assert got["extra"][0]["docs"], "a prefix of a word finds passages"
    assert got["extra"][1]["docs"] == [] and got["extra"][3]["docs"] == []
    assert got["only"], "the kind filter lets another kind through"
    assert "coolant" in got["snippet"]


def test_the_index_is_sorted_and_points_at_real_passages():
    _, index = _files()
    assert index["tokens"] == sorted(set(index["tokens"])) and len(index["tokens"]) == len(index["postings"])
    assert not set(index["tokens"]) & set(index["stopwords"])
    for row in index["postings"][:: max(1, len(index["postings"]) // 500)]:
        assert row and all(step > 0 for step in row[1:]) and 0 <= sum(row) < len(index["docs"])
    for twin, kind, link, title, text in index["docs"]:
        assert 0 <= twin < len(index["twins"]) and 0 <= kind < len(index["kinds"]) and title and text


# --- the page and its wiring ----------------------------------------------------


def test_the_page_is_linked_copied_to_the_site_and_has_both_themes():
    page = (ROOT / "glossary.html").read_text(encoding="utf-8")
    assert 'href="glossary.html"' in (ROOT / "index.html").read_text(encoding="utf-8")
    assert "glossary.html glossary.json glossary-index.json" in (ROOT / "scripts" / "build_site.sh").read_text()
    for needle in ('role="search"', 'aria-live="polite"', "twin-theme", "prefers-color-scheme: dark",
                   ':root[data-theme="dark"]', "data-twin-start", "ArrowDown"):
        assert needle in page, f"glossary.html lost {needle}"
    dark = re.findall(r'(?:data-theme="light"\]\)|data-theme="dark"\])\s*\{([^}]*)\}', page)
    assert len(dark) == 2 and re.sub(r"\s+", " ", dark[0]) == re.sub(r"\s+", " ", dark[1]), (
        "the two copies of the dark tokens differ")
    assert "http://" not in re.sub(r"http://localhost:", "", page) and "https://" not in page, (
        "the page loads nothing from the network")

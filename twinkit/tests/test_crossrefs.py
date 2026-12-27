"""The cross-reference map (future_enhancements/18): every edge is real and can be checked."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / "crossrefs.json").read_text(encoding="utf-8"))
COMPONENTS = {c["directory"]: c for c in json.loads((ROOT / "components.json").read_text())["components"]}


def test_crossrefs_json_is_current():
    run = subprocess.run([sys.executable, "scripts/gen_crossrefs.py", "--check"],
                         cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr


def test_every_component_is_a_node_and_every_edge_joins_two_of_them():
    ids = {n["id"] for n in DATA["nodes"]}
    assert ids == set(COMPONENTS)
    assert len(DATA["edges"]) > 100, "the scan found almost nothing; it is probably broken"
    seen = set()
    for e in DATA["edges"]:
        assert e["from"] in ids and e["to"] in ids, e
        assert e["from"] != e["to"], e
        assert e["relation"] in DATA["relations"], e
        assert (e["from"], e["to"]) not in seen, f"two edges for {e['from']} -> {e['to']}"
        seen.add((e["from"], e["to"]))


def test_every_edge_carries_the_sentence_that_makes_it_and_the_file_it_is_in():
    """An edge is a claim about a file; the file must exist and still name the target."""
    for e in DATA["edges"]:
        assert e["sentence"].strip(), e
        source = ROOT / e["source"]
        assert source.is_file(), e
        if e["asserted"]:
            continue
        assert e["source"].startswith(e["from"] + "/"), "a reference is found in the referring component's own files"
        names = [e["to"]] + list(COMPONENTS[e["to"]].get("aliases") or [])
        text = source.read_text(encoding="utf-8", errors="replace")
        assert any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])", text) for n in names), (
            f"{e['source']} no longer names {e['to']}")
        assert any(n in e["sentence"] for n in names), f"the sentence kept for {e['from']} -> {e['to']} does not name it"


def test_asserted_feeds_edges_are_couplings_compose_declares():
    catalog = (ROOT / "compose" / "catalog.py").read_text(encoding="utf-8")
    asserted = [e for e in DATA["edges"] if e["asserted"]]
    assert asserted, "compose's couplings should appear as asserted edges"
    for e in asserted:
        assert e["relation"] == "feeds" and e["source"] == "compose/catalog.py"
        assert re.search(rf'source="{re.escape(e["from"])}",\s*target="{re.escape(e["to"])}"', catalog), e


def test_isolated_is_exactly_the_components_with_no_edge():
    linked = {e["from"] for e in DATA["edges"]} | {e["to"] for e in DATA["edges"]}
    assert DATA["isolated"] == sorted(set(COMPONENTS) - linked)


def test_counts_and_layout_agree_with_the_edges_and_nodes():
    for relation in DATA["relations"]:
        assert DATA["counts"][relation] == sum(1 for e in DATA["edges"] if e["relation"] == relation)
    places = set()
    for n in DATA["nodes"]:
        assert n["family"] == COMPONENTS[n["id"]]["family"]
        assert DATA["families"][n["column"]] == n["family"], "a column is one family"
        assert (n["x"], n["y"]) not in places, "two components drawn in the same place"
        places.add((n["x"], n["y"]))
        assert 0 <= n["x"] <= DATA["size"]["width"] and 0 <= n["y"] <= DATA["size"]["height"]


def test_a_plain_word_is_not_a_reference():
    """`GPU` and `compose` are directory names and ordinary words: only a path or backticks count."""
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import gen_crossrefs
    finally:
        sys.path.pop(0)
    gpu = gen_crossrefs._pattern("GPU")
    assert not gpu.search("Eight GPUs share one GPU board.")
    assert gpu.search("See `GPU/` for the die.") and gpu.search("the `GPU` twin")
    ordinary = gen_crossrefs._pattern("DellIR7000")
    assert ordinary.search("Read it with DellIR7000.") and not ordinary.search("DellIR7000Thermal")

"""The R740 to R770 layout page (DCI-406): the data closes, and the page reads it.

``scripts/gen_server_layouts.py`` writes ``server_layouts.json`` from picks off
Dell's figures; ``server-layouts.html`` draws it. These tests hold the data to
the checks the spec asks for, recompute the gaps from the part positions
rather than trusting the generator's own gap code, and check that the page
takes every figure from the JSON.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / "server_layouts.json").read_text(encoding="utf-8"))
SERVERS = {s["name"]: s for s in DATA["servers"]}
PAGE = (ROOT / "server-layouts.html").read_text(encoding="utf-8")
BASES = {"published", "standard", "measured", "estimate"}


def parts(s, kind):
    return [p for p in s["parts"] if p["kind"] == kind]


def test_json_is_current_and_every_check_passes():
    run = subprocess.run([sys.executable, "scripts/gen_server_layouts.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr


def test_four_servers_in_generation_order():
    assert list(SERVERS) == ["R740", "R750", "R760", "R770"]


def test_the_chains_add_up():
    for s in SERVERS.values():
        depth = sum(q[3] - q[2] for q in s["depth"])
        assert depth == round(s["Za"]) + round(s["Zb"]), s["name"]
        assert abs(depth - (s["Za"] + s["Zb"])) <= 1, s["name"]
        assert sum(q[3] - q[2] for q in s["width"]) == s["Xb"] == 434, s["name"]
        # each chain is contiguous: one stretch ends where the next begins
        for chain in (s["depth"], s["width"]):
            for a, b in zip(chain, chain[1:]):
                assert a[3] == b[2], (s["name"], a, b)


def test_no_negative_gap_no_part_outside_and_no_overlap():
    for s in SERVERS.values():
        for q in s["depth"] + s["width"]:
            assert q[3] >= q[2], (s["name"], q)
        half = s["Xb"] / 2
        for p in s["parts"]:
            assert -half - 2 <= p["x0"] < p["x1"] <= half + 2, (s["name"], p["id"])
            assert -round(s["Za"]) <= p["y0"] < p["y1"] <= round(s["Zb"]), (s["name"], p["id"])
        for kind in ("fans", "cpus", "memory", "psus"):
            row = sorted(parts(s, kind), key=lambda p: p["x0"])
            for a, b in zip(row, row[1:]):
                assert b["x0"] >= a["x1"], (s["name"], kind, a["id"], b["id"])


def test_memory_slots_total_24_32_32_32():
    assert [sum(p["n"] for p in parts(s, "memory")) for s in SERVERS.values()] == [24, 32, 32, 32]
    assert [s["dimms"] for s in SERVERS.values()] == [24, 32, 32, 32]


def test_every_width_and_length_has_one_of_the_four_bases():
    for s in SERVERS.values():
        for p in s["parts"]:
            assert p["bw"] in BASES and p["bl"] in BASES, (s["name"], p["id"])
        for q in s["depth"] + s["width"]:
            assert q[4] in BASES, (s["name"], q)


def test_the_two_scales_agree_and_the_processor_spacings_agree():
    for s in SERVERS.values():
        c = s["checks"]
        assert abs(c["across_vs_along_pct"]) <= 1.5, s["name"]
        assert abs(c["cpu_spacing_chassis"] - c["cpu_spacing_board"]) <= 3, s["name"]
        # the scale ratio the check reports is the one its two scales give
        assert abs(100 * (c["sx"] / c["sy"] - 1) - c["across_vs_along_pct"]) < 0.06, s["name"]
    assert [s["checks"]["board_scale_from"] for s in SERVERS.values()] == ["socket", "socket", "chassis figure", "socket"]


def test_gaps_recomputed_from_the_part_positions():
    """The generator's gap block is not trusted: each gap is rebuilt from where the parts sit."""
    for s in SERVERS.values():
        g, n = s["gaps"], s["name"]
        bay, fan, mem, psu = parts(s, "drives")[0], parts(s, "fans")[0], parts(s, "memory"), parts(s, "psus")
        assert g["drives_fans"] == fan["y0"] - bay["y1"], n
        assert g["fans_mem"] == mem[0]["y0"] - fan["y1"], n
        assert g["mem_psu"] == psu[0]["y0"] - mem[0]["y1"], n
        assert g["psu_psu"] == psu[1]["x0"] - psu[0]["x1"], n
        assert g["psu_handle"] == round(s["Zc"] - s["Zb"], 1), n
        left = mem[0]["x0"] - (-s["Xb"] / 2)
        right = s["Xb"] / 2 - mem[2]["x1"]
        assert abs(g["side"] - (left + right) / 2) <= 0.5, n
        cpus = parts(s, "cpus")
        centres = [(p["x0"] + p["x1"]) / 2 for p in cpus]
        assert abs(g["cpu_cpu"] - (centres[1] - centres[0])) <= 2, n   # parts are rounded to the mm
        # slot pitch times slots stays inside the bank (a gross-error check on the pitch)
        assert g["mem_pitch"] * (mem[1]["n"] - 1) < mem[1]["w"], n


def test_the_spec_figures_hold():
    """The numbers DCI-406 quotes, recomputed from the data."""
    g = {n: s["gaps"] for n, s in SERVERS.items()}
    assert (g["R740"]["psu_psu"], g["R750"]["psu_psu"], g["R770"]["psu_psu"]) == (5, 242, 271)
    assert (g["R740"]["mem_pitch"], g["R770"]["mem_pitch"]) == (9.2, 7.5)
    assert (g["R740"]["side"], g["R770"]["side"]) == (23.0, 16.0)
    r740, r750, r770 = SERVERS["R740"], SERVERS["R750"], SERVERS["R770"]
    assert round(r740["Za"] + r740["Zc"], 2) == 737.5 and round(r770["Za"] + r770["Zc"], 2) == 801.51
    assert round(r750["Zb"] - r740["Zb"], 1) == 21.9
    assert round(g["R770"]["psu_handle"] - g["R740"]["psu_handle"], 1) == 34.2
    assert (parts(r740, "fans")[0]["l"], parts(r770, "fans")[0]["l"]) == (42, 61)
    assert (parts(r740, "psus")[0]["w"], parts(r770, "psus")[0]["w"]) == (86, 73.5)


def test_basis_counts_match_the_size_table():
    counts = {b: 0 for b in BASES}
    for kind, i, _ in DATA["table"]:
        for s in SERVERS.values():
            if kind == "pkg":
                counts["standard"] += 2
                continue
            row = parts(s, kind)
            if i < len(row):
                counts[row[i]["bw"]] += 1
                counts[row[i]["bl"]] += 1
    assert counts == DATA["counts"] == {"published": 7, "standard": 23, "measured": 80, "estimate": 6}
    assert DATA["chassis_values"] == 28


def test_every_source_says_whether_it_was_reread():
    assert DATA["sources"]
    for src in DATA["sources"]:
        assert src["url"].startswith("https://") and src["title"] and src["settles"], src
        assert re.match(r"(read|refused|not found)", src["status"]), src
    read = [s["title"] for s in DATA["sources"] if s["status"].startswith("read")]
    assert any("R750 technical guide" in t for t in read)
    for s in SERVERS.values():
        assert isinstance(s["chassis_reread"], bool)
    assert SERVERS["R750"]["chassis_reread"]


# --- the page ---------------------------------------------------------------------

def _markup_outside_scripts() -> str:
    return re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", PAGE, flags=re.S)


def test_the_page_loads_this_json():
    assert 'fetch("server_layouts.json")' in PAGE


def test_no_figure_is_typed_into_the_markup():
    """Nothing numeric is typed twice: the markup carries no measurement."""
    text = re.sub(r"<[^>]+>", " ", _markup_outside_scripts())
    hits = re.findall(r"\d+(?:\.\d+)?\s*(?:mm|in\b|%|×)", text)
    assert hits == [], hits


def test_the_page_can_pick_every_part_kind_in_the_data():
    kinds = {p["kind"] for s in SERVERS.values() for p in s["parts"]}
    m = re.search(r"var KIND = \{(.*?)\};", PAGE, flags=re.S)
    assert m
    page_kinds = set(re.findall(r"(\w+):", m.group(1)))
    assert page_kinds == kinds and len(page_kinds) == 12


def test_the_page_states_configurations_tolerance_and_what_dell_does_not_publish():
    text = _markup_outside_scripts()
    assert "The four drawings show different configurations" in text
    assert "Dell does not publish the size or position of the parts inside" in text
    assert "Trust a measured size to about" in PAGE
    for s in SERVERS.values():
        assert s["fit"].endswith("as Dell draws it"), s["name"]


def test_the_page_links_no_twin_that_does_not_exist():
    """Twin links are built from components.json at run time, for the R7x0s that exist."""
    comps = {c["directory"] for c in json.loads((ROOT / "components.json").read_text())["components"]}
    assert "DellPowerEdgeR760" in comps and "DellPowerEdgeR770" in comps
    for name in re.findall(r"DellPowerEdge\w+", PAGE):
        assert name in comps, name


def test_the_root_index_links_the_page_and_the_site_build_copies_it():
    assert 'href="server-layouts.html"' in (ROOT / "index.html").read_text(encoding="utf-8")
    build = (ROOT / "scripts" / "build_site.sh").read_text(encoding="utf-8")
    assert re.search(r"cp server-layouts\.html server_layouts\.json ", build)
    assert "/server-layouts.html" in (ROOT / "e2e" / "static_pages.check.mjs").read_text(encoding="utf-8")


# --- the generator's own checks can fail ------------------------------------------


def _generator():
    spec = importlib.util.spec_from_file_location("gen_server_layouts", ROOT / "scripts" / "gen_server_layouts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GEN = _generator()


def _broken(mutate) -> list[str]:
    servers = copy.deepcopy(GEN.SERVERS)
    mutate({s["name"]: s for s in servers})
    return GEN.problems(servers)


def _wrong_scale(s):
    s["R770"]["checks"]["across_vs_along_pct"] = 5.0


def _overlap(s):
    parts(s["R740"], "psus")[1]["x0"] = parts(s["R740"], "psus")[0]["x0"] + 1


def _slots(s):
    parts(s["R750"], "memory")[1]["n"] = 12


def _spacing(s):
    s["R750"]["checks"]["cpu_spacing_board"] += 10


def _outside(s):
    parts(s["R760"], "psus")[1]["x1"] = 240


def _depth_chain(s):
    s["R740"]["depth"][1][3] += 3


def _width_chain(s):
    s["R760"]["width"][0][3] += 2


@pytest.mark.parametrize("mutate, says", [
    (_wrong_scale, "scales differ"), (_overlap, "psus overlap"), (_slots, "DIMM count"),
    (_spacing, "CPU spacing"), (_outside, "outside chassis"), (_depth_chain, "depth chain"),
    (_width_chain, "width chain"),
])
def test_broken_data_is_caught(mutate, says):
    # the chains hold tuples in memory; make them editable for the test
    for s in GEN.SERVERS:
        s["depth"], s["width"] = [list(q) for q in s["depth"]], [list(q) for q in s["width"]]
    assert GEN.problems(GEN.SERVERS) == []
    assert any(says in p for p in _broken(mutate))


def test_the_generator_refuses_to_write_when_a_check_fails(tmp_path, monkeypatch):
    out = tmp_path / "server_layouts.json"
    bad = copy.deepcopy(GEN.SERVERS)
    bad[3]["checks"]["across_vs_along_pct"] = 5.0
    monkeypatch.setattr(GEN, "OUT", out)
    monkeypatch.setattr(GEN, "SERVERS", bad)
    assert GEN.main([]) == 1 and not out.exists()


def test_the_site_smoke_run_checks_the_page():
    assert "e2e/server_layouts.check.mjs" in (ROOT / "scripts" / "smoke_static.sh").read_text(encoding="utf-8")

"""The numbers the lesson rests on are pinned to ``sources.json``, and every
URL the twin shows is recorded there with how it was read."""

from __future__ import annotations

import json
import pathlib
import re

from app.anatomy import ANATOMY
from app.presets import ACCELERATOR_SLOTS, DIMM_SLOTS, POWER, PROCESSORS

TWIN = pathlib.Path(__file__).resolve().parents[2]
SOURCES = json.loads((TWIN / "sources.json").read_text())
CLAIMS = [claim for entry in SOURCES for claim in entry["supports"]]


def _claim(pattern: str) -> re.Match:
    hits = [m for m in (re.search(pattern, c) for c in CLAIMS) if m]
    assert hits, f"no sources.json claim matches {pattern!r}"
    return hits[0]


def test_every_source_shown_is_recorded_with_how_it_was_read():
    recorded = {e["url"]: e for e in SOURCES}
    for s in ANATOMY.sources:
        assert s.url in recorded, s.url
    for e in SOURCES:
        assert e["howRead"] in {"opened", "summarised"}, e["url"]
        assert e["dateAccessed"] == "2026-12-05", e["url"]
        assert e["supports"], f"{e['url']} supports no claim"
        assert e["publisher"] == "dell.com"


def test_the_memory_ceilings_are_the_manuals():
    """1 TB with an E-core processor and 4 TB with a P-core processor."""
    for core_type, word in (("e-core", "E-core"), ("p-core", "P-core")):
        m = _claim(rf"Memory ceiling with an? {word} processor: (\d+) TB \((\d+) x (\d+) GB RDIMM\)")
        tb, slots, dimm = (int(g) for g in m.groups())
        assert slots == DIMM_SLOTS and slots * dimm == tb * 1024
        for p in PROCESSORS.values():
            if p.core_type == core_type:
                assert p.memory_ceiling_gb == tb * 1024, p.id
                assert p.largest_dimm_gb == dimm, p.id


def test_the_core_counts_are_the_configurators():
    for p in PROCESSORS.values():
        model = p.name.split()[2].rstrip(",")
        m = _claim(rf"{model}: (\d+)C/(\d+)T")
        assert (int(m.group(1)), int(m.group(2))) == (p.cores, p.threads), p.id
    assert int(_claim(r"E-core processor with up to (\d+) cores").group(1)) == max(
        p.cores for p in PROCESSORS.values() if p.core_type == "e-core"
    )
    assert int(_claim(r"P-core processor with up to (\d+) cores").group(1)) == max(
        p.cores for p in PROCESSORS.values() if p.core_type == "p-core"
    )


def test_the_supplies_and_the_default_are_the_configurators():
    m = _claim(r"Default power supply: Single, Non-Redundant \(1\+0\), (\d+) W")
    assert POWER["single-800"].rated_watts == int(m.group(1))
    assert POWER["single-800"].supplies == 1 and not POWER["single-800"].redundant
    ratings = {int(x) for x in re.findall(r"(\d+) W", _claim(r"PSU ratings listed: (.+)").group(1))}
    for w in POWER.values():
        assert w.rated_watts in ratings, w.id
    assert _claim(r"up to two AC or DC power supply units")


def test_the_accelerator_positions_and_card_are_the_manuals():
    m = _claim(r"Up to (\w+) NVIDIA L40S 48 GB (\d+) W double-width GPUs")
    assert {"three": 3}[m.group(1)] == ACCELERATOR_SLOTS
    assert int(m.group(2)) == 350

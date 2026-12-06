"""DCI-020: the default trace is held to the recorded trace decision.

``trace_decision.json`` at the twin's root is this twin's row of
``docs/NVIDIA_TRACE_DECISIONS.md``: the verdict (rebuild), the primary source
(NVIDIA's MGX 1.2 specification at the Open Compute Project) and the headline
figures the rebuilt trace must show. This test reads the file and asserts the
trace and the anatomy agree with it, so the decision cannot drift from the
engine without a failure here."""

from __future__ import annotations

import json
import re
from pathlib import Path

from app.anatomy import (
    ANATOMY,
    BAY_WIDTH_MM,
    FRONT_BAY_IDS,
    INTERNAL,
    MODULE_IDS,
    SUPERCHIP_IDS,
)
from app.engine import simulate

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "trace_decision.json").read_text()
)
WHERE = re.compile(r"^trace\[phase=(?P<phase>[a-z-]+)\]\.(?P<field>\w+)$")


def _served() -> dict[str, dict]:
    """Each phase's state as it goes over the wire (camelCase)."""
    return {s.phase: s.model_dump(by_alias=True) for s in simulate()}


def test_the_decision_row_is_complete():
    assert DECISION["twin"] == "NvidiaVeraRubinNVL72" and DECISION["spec"] == "DCI-020"
    assert DECISION["verdict"] == "rebuild"
    assert DECISION["decided"] == "2026-12-05"
    assert "awaiting the owner's confirmation" in DECISION["decidedBy"]
    source = DECISION["source"]
    assert source["url"].startswith("https://www.opencompute.org/")
    assert source["dateRead"] and source["howRead"]
    assert source["url"] in {s.url for s in ANATOMY.sources}
    assert DECISION["headline"] and DECISION["was"]
    assert isinstance(DECISION["signatureClaimHolds"], bool)


def test_every_headline_figure_is_what_the_default_trace_shows():
    served = _served()
    for row in DECISION["headline"]:
        m = WHERE.match(row["where"])
        assert m, row["where"]
        assert served[m["phase"]][m["field"]] == row["value"], row["what"]


def test_the_anatomy_is_the_specifications_example_tray():
    """Two HPMs, one manifold and midplane assembly, front bays B, C, B at
    130, 164 and 130 mm, and per module an IO mate carrying data and
    management plus one liquid mate."""
    layout = DECISION["sourcedLayout"]
    kinds = [r.kind for r in ANATOMY.regions]
    assert kinds.count("compute") == len(SUPERCHIP_IDS) == layout["processorModules"]
    assert kinds.count("midplane") == layout["manifoldAndMidplaneAssemblies"]
    assert len(FRONT_BAY_IDS) == len(layout["frontBays"])
    assert [BAY_WIDTH_MM[b] for b in FRONT_BAY_IDS] == layout["frontBayWidthsMm"]
    for module in MODULE_IDS:
        mine = [c for c in INTERNAL if c.source == module]
        io = [c for c in mine if c.carrier == "electrical"]
        liquid = [c for c in mine if c.carrier == "fluid"]
        assert len(io) == 1 and io[0].media == layout["ioMediaPerModule"], module
        assert len(liquid) == layout["liquidJoinsPerModule"], module


def test_the_old_figures_are_gone_from_the_default_trace():
    """The figures the specification contradicted must not come back."""
    run = _served()["run"]
    was = {row["what"]: row["value"] for row in DECISION["was"]}
    assert run["partsSeated"] != was["parts seated in the finished tray"]
    assert run["internalMates"] != was["internal blind mates in the finished tray"]
    assert run["cfInternalCables"] != was["same modules cabled: cables"]
    assert len(simulate()) != was["trace steps"]
    regions = {r.id for r in ANATOMY.regions}
    assert not any(r.startswith("nic-") for r in regions)
    assert not regions & {"power-board", "ssd", "bmc", "liquid-rail"}


def test_the_signature_claim_is_recorded_as_holding_and_does():
    """`tray-without-cables`: zero cables and zero hoses inside the tray on
    every step of the rebuilt trace, and the screen says what is not
    counted."""
    assert DECISION["signatureClaimHolds"] is True
    for s in simulate():
        assert s.internal_cables_in_tray == 0 and s.internal_hoses_in_tray == 0
    run = next(s for s in simulate() if s.phase == "run")
    assert "power path" in run.description
    assert "does not name Vera Rubin" in ANATOMY.overview

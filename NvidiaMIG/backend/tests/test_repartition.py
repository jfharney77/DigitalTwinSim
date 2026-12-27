"""Repartition or wait (duet_claw_improvements/DCI-134): the option table
pinned on the engine's own ``saturate`` demands, the enumeration checked
against brute force, and the HTTP edge.

Nothing here may move the trace: ``engine.py`` does not import the module,
and ``tests/test_golden.py`` pins every trace route by digest.
"""

from __future__ import annotations

import ast
import itertools
import pathlib
from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

import app.engine as engine_module
import app.repartition as repartition_module
import app.repartition_view as view_module
from app.anatomy import LAYOUT, PLACEMENTS, PROFILES
from app.engine import SIZES, UNITS_PER_SLICE, simulate
from app.main import app
from app.planner import fits
from app.repartition import (
    AFFECTED,
    DRAIN_MINUTES,
    GPU,
    REPARTITION,
    WAIT,
    advice,
    affected,
    assignments,
    delivered,
    option,
    options,
    shortlist,
)
from app.repartition_view import BACKLOG_MINUTES, REPARTITION_RESPONSE
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

CURRENT = {t: (v["profile"], v["start"]) for t, v in LAYOUT.items()}
TRACE = simulate()
SATURATE = next(s for s in TRACE if s.phase == "saturate")
RUNNING = TRACE[SATURATE.step - 1]
DEMAND = dict(zip(sorted(CURRENT), SATURATE.demand_units))
AFTER = dict(zip(sorted(CURRENT), RUNNING.demand_units))

#: The spec's two layouts.
A = {2: ("4g.40gb", 0), 3: ("2g.20gb", 4), 4: ("1g.20gb", 6)}
B = {1: ("2g.20gb", 0), 3: ("2g.20gb", 2), 2: ("3g.40gb", 4)}


def _options(**kw):
    return options(CURRENT, DEMAND, demand_after=AFTER, **kw)


# --- purity -------------------------------------------------------------------


def test_the_repartition_modules_are_pure():
    assert_engine_is_pure(repartition_module)
    assert_engine_is_pure(view_module)


def test_the_engine_does_not_import_repartition():
    """The trace cannot depend on it."""
    tree = ast.parse(pathlib.Path(engine_module.__file__).read_text(encoding="utf-8"))
    imported = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    }
    assert not {"repartition", "repartition_view"} & imported


# --- the inputs are the engine's ----------------------------------------------


def test_the_inputs_are_read_from_the_trace():
    assert SATURATE.demand_units == [122, 500, 140, 28]
    assert SATURATE.delivered_units == [122, 200, 140, 28]
    assert RUNNING.phase == "running" and RUNNING.demand_units == [122, 150, 140, 28]
    assert SATURATE.elapsed_seconds - RUNNING.elapsed_seconds == 1800
    assert BACKLOG_MINUTES == 30
    r = REPARTITION_RESPONSE
    assert r.demand_units == SATURATE.demand_units
    assert r.demand_after_units == RUNNING.demand_units
    assert r.delivered_units == SATURATE.delivered_total == 490
    assert r.queued_units == sum(SATURATE.demand_units) - 490 == 300


def test_delivered_is_the_engines_rule():
    assert delivered(CURRENT, DEMAND) == sum(SATURATE.delivered_units)
    assert delivered(CURRENT, AFTER) == sum(RUNNING.delivered_units)
    assert [repartition_module.size(CURRENT[t][0]) for t in sorted(CURRENT)] == SIZES
    assert delivered({1: ("7g.80gb", 0)}, {1: 9999}) == 7 * UNITS_PER_SLICE
    assert delivered({}, DEMAND) == 0


# --- affected -----------------------------------------------------------------


def test_affected_on_the_two_layouts():
    assert affected(CURRENT, A) == [1, 2]
    assert affected(CURRENT, B) == [2, 3, 4]
    assert affected(CURRENT, CURRENT) == []


def test_a_tenant_keeps_its_instance_only_when_profile_and_start_are_equal():
    """In B tenant 3 holds the same profile at another start, and tenant 2's
    old (profile, start) still exists but belongs to tenant 3."""
    assert B[3][0] == CURRENT[3][0] and B[3][1] != CURRENT[3][1]
    assert B[3] == CURRENT[2]
    assert {2, 3} <= set(affected(CURRENT, B))
    assert 1 not in affected(CURRENT, B)


# --- the pinned table ---------------------------------------------------------


def test_the_pinned_table():
    a = option(CURRENT, A, DEMAND, AFTER)
    assert (a["evicted"], a["drained"]) == ([1], [1, 2])
    assert a["delivered"] == 400 + 140 + 28 == 568
    assert a["gain"] == 78
    assert a["drain_loss"] == 122 + 200 == 322
    assert a["return_loss"] == 150
    assert a["break_even"] == Fraction(322, 78)
    assert a["round_trip"] == Fraction(472, 78)
    assert round(float(a["break_even"]), 2) == 4.13
    assert round(float(a["round_trip"]), 2) == 6.05

    b = option(CURRENT, B, DEMAND, AFTER)
    assert (b["evicted"], b["drained"]) == ([4], [2, 3, 4])
    assert b["delivered"] == 122 + 140 + 300 == 562
    assert b["gain"] == 72
    assert b["drain_loss"] == 200 + 140 + 28 == 368
    assert round(float(b["break_even"]), 2) == 5.11
    assert b["round_trip"] > a["round_trip"]

    assert delivered(CURRENT, DEMAND) == 490


def test_the_shortlist_is_the_spec_table_and_a_wins():
    listed = shortlist(_options())
    assert [o["layout"] for o in listed] == [dict(sorted(A.items())), dict(sorted(B.items()))]
    assert [o["kept"] for o in listed] == [[3, 4], [1]]


def test_the_served_table_is_the_pinned_one():
    served = client.get("/api/repartition").json()
    table = next(v for v in served["variants"] if v["id"] == "affected")
    rows = [
        (o["id"], o["layoutText"], o["drained"], o["deliveredUnits"], o["gainUnits"],
         o["drainLossUnits"], o["breakEvenDrains"], o["roundTripDrains"])
        for o in table["options"]
    ]
    assert rows == [
        ("A", "4g.40gb at 0 (tenant 2), 2g.20gb at 4 (tenant 3), 1g.20gb at 6 (tenant 4); tenant 1 evicted",
         [1, 2], 568, 78, 322, 4.13, 6.05),
        ("B", "2g.20gb at 0 (tenant 1), 2g.20gb at 2 (tenant 3), 3g.40gb at 4 (tenant 2); tenant 4 evicted",
         [2, 3, 4], 562, 72, 368, 5.11, 9.14),
    ]
    assert served["deliveredUnits"] == 490


# --- advice -------------------------------------------------------------------


def test_advice_is_wait_at_a_ten_minute_drain_and_thirty_minute_backlog():
    assert DRAIN_MINUTES == 10
    a = advice(CURRENT, DEMAND, 10, 30, demand_after=AFTER)
    assert a["verdict"] == WAIT
    assert a["option"]["layout"] == dict(sorted(A.items()))
    assert round(float(a["needed_min"]), 1) == 60.5
    assert round(float(a["one_way_min"]), 1) == 41.3


@pytest.mark.parametrize("drain", [1, 5, 10, 17])
def test_advice_turns_to_repartition_when_the_horizon_passes_the_round_trip(drain):
    edge = Fraction(472, 78) * drain
    below = advice(CURRENT, DEMAND, drain, edge, demand_after=AFTER)
    above = advice(CURRENT, DEMAND, drain, edge + Fraction(1, 100), demand_after=AFTER)
    assert below["verdict"] == WAIT
    assert above["verdict"] == REPARTITION
    assert above["option"]["layout"] == dict(sorted(A.items()))
    assert advice(CURRENT, DEMAND, drain, 6.06 * drain, demand_after=AFTER)["verdict"] == REPARTITION
    assert advice(CURRENT, DEMAND, drain, 6.05 * drain, demand_after=AFTER)["verdict"] == WAIT


def test_advice_is_wait_when_nothing_gains():
    quiet = advice(CURRENT, AFTER, 10, 10_000)
    assert quiet == {"verdict": WAIT, "option": None, "needed_min": None, "one_way_min": None}
    assert options(CURRENT, AFTER) == []


def test_the_panels_advice_charges_the_drain_against_the_backlog():
    """The backlog runs from the moment demand rises, so the new layout
    serves what the drain leaves of it."""
    table = REPARTITION_RESPONSE.variants[0]
    assert [a.drain_minutes for a in table.advice] == list(range(1, 31))
    for a in table.advice:
        assert a.served_minutes == 30 - a.drain_minutes
        needed = Fraction(472, 78) * a.drain_minutes
        assert a.needed_minutes == round(float(needed), 1)
        assert a.verdict == (REPARTITION if a.served_minutes > needed else WAIT)
        assert a.text.startswith("Repartition to option A" if a.verdict == REPARTITION else "Wait")
    assert [a.drain_minutes for a in table.advice if a.verdict == REPARTITION] == [1, 2, 3, 4]
    at_default = table.advice[DRAIN_MINUTES - 1]
    assert at_default.verdict == WAIT and "60.5" in at_default.text


# --- the enumeration ----------------------------------------------------------


def _brute(max_evict: int, shrink: bool):
    """Every assignment, written without the depth-first pruning."""
    tenants = sorted(CURRENT)
    every = [(p, s) for p in PROFILES for s in PLACEMENTS[p]]
    out = []
    for combo in itertools.product([None, *every], repeat=len(tenants)):
        if sum(c is None for c in combo) > max_evict:
            continue
        new = {t: c for t, c in zip(tenants, combo) if c is not None}
        if not shrink and any(
            PROFILES[p]["sm"] < PROFILES[CURRENT[t][0]]["sm"]
            or PROFILES[p]["mem"] < PROFILES[CURRENT[t][0]]["mem"]
            for t, (p, _) in new.items()
        ):
            continue
        if fits(list(new.values())):
            out.append(new)
    return out


@pytest.mark.parametrize("max_evict,shrink", [(0, False), (1, False), (1, True), (2, False)])
def test_assignments_match_brute_force(max_evict, shrink):
    key = lambda new: sorted(new.items())
    got = sorted(assignments(CURRENT, max_evict, shrink), key=key)
    assert got == sorted(_brute(max_evict, shrink), key=key)
    assert len({tuple(key(g)) for g in got}) == len(got)


@pytest.mark.parametrize("scope", [AFFECTED, GPU])
@pytest.mark.parametrize("shrink", [False, True])
def test_every_option_fits_and_no_tenant_is_dropped_silently(scope, shrink):
    found = _options(scope=scope, shrink=shrink)
    assert found
    for o in found:
        assert fits(list(o["layout"].values()))
        assert o["gain"] > 0
        assert sorted([*o["layout"], *o["evicted"]]) == sorted(CURRENT)
        assert len(o["evicted"]) <= 1
        assert set(o["evicted"]) <= set(o["drained"])
        assert set(o["kept"]).isdisjoint(o["drained"]) or scope == GPU
        if not shrink:
            assert o["shrunk"] == []
    order = [(o["round_trip"], o["break_even"]) for o in found]
    assert order == sorted(order)


def test_every_served_option_fits_and_names_whom_it_evicts():
    for variant in REPARTITION_RESPONSE.variants:
        assert variant.options and variant.other_options >= 0
        for o in variant.options:
            layout = [(p.profile, p.start) for p in o.placements]
            assert fits(layout)
            held = {p.tenant for p in o.placements}
            assert sorted([*held, *o.evicted]) == [1, 2, 3, 4]
            for t in o.evicted:
                assert f"tenant {t}" in o.layout_text.split(";")[-1]
                assert "evicted" in o.layout_text
            if not variant.shrink:
                assert o.shrunk == []
            if variant.scope == GPU:
                assert o.drained == [1, 2, 3, 4]


def test_no_layout_helps_without_an_eviction_unless_a_tenant_shrinks():
    assert _options(max_evict=0) == []
    assert _options(max_evict=0, shrink=True)


def test_the_whole_gpu_drain_costs_every_tenant():
    """What the GPU Operator's MIG Manager does: all four stop."""
    best = _options(scope=GPU)[0]
    assert best["layout"] == dict(sorted(A.items()))
    assert best["drained"] == [1, 2, 3, 4]
    assert best["drain_loss"] == 490
    assert best["return_loss"] == 150 + 140 + 28
    assert round(float(best["break_even"]), 2) == 6.28
    assert round(float(best["round_trip"]), 2) == 10.36


def test_shrinking_a_tenant_finds_a_layout_the_default_rule_excludes():
    """Recorded because it beats the spec's option A: tenant 1 asks for 122
    of its 200 units, so a 1g instance for it frees the room for tenant 3 to
    stay, and tenant 4 is the one evicted."""
    best = _options(shrink=True)[0]
    assert best["layout"] == {1: ("1g.20gb", 6), 2: ("4g.40gb", 0), 3: ("2g.20gb", 4)}
    assert (best["evicted"], best["drained"], best["shrunk"]) == ([4], [1, 2, 4], [1])
    assert (best["delivered"], best["gain"], best["drain_loss"]) == (640, 150, 350)
    assert best["break_even"] == Fraction(350, 150)
    assert best["round_trip"] == 4
    # Still not worth it for the trace's own backlog at the estimated drain.
    assert advice(
        CURRENT, DEMAND, DRAIN_MINUTES, BACKLOG_MINUTES - DRAIN_MINUTES,
        demand_after=AFTER, shrink=True,
    )["verdict"] == WAIT


# --- the HTTP edge ------------------------------------------------------------


def test_the_route_serves_every_level_with_the_same_numbers():
    base = client.get("/api/repartition").json()
    assert base == client.get("/api/repartition?level=3").json()
    for level in (1, 2, 4, 5):
        got = client.get(f"/api/repartition?level={level}").json()
        assert got["variants"] == base["variants"]
        assert got["saturateNote"]
    assert client.get("/api/repartition?level=1").json()["intro"] != base["intro"]
    assert client.get("/api/repartition?level=5").json()["saturateNote"] != base["saturateNote"]


def test_the_saturate_note_quotes_the_computed_figures():
    note = client.get("/api/repartition").json()["saturateNote"]
    for figure in ("568", "490", "4g.40gb", "10-minute", "60.5", "30", "wait"):
        assert figure in note
    assert all(note not in s.description for s in TRACE)


def test_the_explain_entry_is_served_with_the_table():
    served = client.get("/api/repartition").json()["explain"]
    entry = next(e for e in client.get("/api/explain").json() if e["id"] == "repartition-break-even")
    assert served == entry


def test_the_static_dispatcher_answers_the_route_as_fastapi_does():
    from twinkit.static_dispatch import dispatch

    for level in ("1", "3", "5"):
        status, payload = dispatch(app, "GET", "/api/repartition", {"level": level})
        assert status == 200
        assert payload == client.get(f"/api/repartition?level={level}").json()


def test_the_sources_are_ones_the_twin_already_lists():
    import json

    listed = {
        s["url"]
        for s in json.loads(
            (pathlib.Path(__file__).resolve().parents[2] / "sources.json").read_text(encoding="utf-8")
        )
    }
    assert {s.url for s in REPARTITION_RESPONSE.sources} <= listed

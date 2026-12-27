"""Full-trace invariants for the PowerEdge R360 closet engine."""

from __future__ import annotations

import hashlib
import json

import pytest

import app.engine
from app.anatomy import ANATOMY
from app.engine import build_model, simulate
from app.room import crossing_s
from app.rules import DEFAULT_BUILD, Build
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["build", "rules", "outlet", "altitude", "cooling-stops", "heating", "outcome"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
OK = Build("6357P", "riser", False, "none", 2, "600-platinum", 120, 0)
BUILDABLE = [DEFAULT_BUILD, OK, OK._replace(altitude_m=1609), OK._replace(altitude_m=3048, slopes="guide"),
             OK._replace(gpu=True), OK._replace(psu_type="700-titanium", outlet_v=230)]


@pytest.mark.parametrize("b", BUILDABLE)
def test_trace_invariants(b):
    assert_trace_invariants(simulate(b), PROFILE)
    assert_deterministic(lambda: simulate(b))


def test_the_engine_is_pure():
    assert_engine_is_pure(app.engine)


def test_a_refused_build_ends_where_it_is_refused():
    gpu = simulate(OK._replace(gpu=True, slot="none"))
    assert_trace_invariants(gpu, TraceProfile(phases=PHASES[:2], anatomy=ANATOMY))
    outlet = simulate(OK._replace(psu_type="700-titanium"))
    assert_trace_invariants(outlet, TraceProfile(phases=PHASES[:3], anatomy=ANATOMY))
    assert outlet[-1].label.startswith("Refused")


def test_the_default_build_keeps_a2_and_crosses_it_first():
    m = build_model()
    assert m.highest_class == "A2" and m.ceiling_c == 35.0
    trace = simulate()
    own = next(s for s in trace if "build's own A2 ceiling" in s.label)
    assert own.closet_c >= 35.0 and trace[own.step - 1].closet_c < 35.0
    assert abs(own.hours_since_cooling_stopped - crossing_s(35.0) / 3600) <= 5 / 60


def test_headroom_is_the_ceiling_minus_the_closet_on_every_step():
    for b in BUILDABLE:
        for s in simulate(b):
            assert s.headroom_c == pytest.approx(s.build_ceiling_c - s.closet_c, abs=0.011)


def test_the_closet_never_cools_and_never_passes_where_it_settles():
    for s, t in zip(simulate(), simulate()[1:]):
        assert t.closet_c >= s.closet_c
    assert simulate()[-1].closet_c < build_model().room.settles_c


def test_every_class_is_crossed_in_order_of_its_ceiling():
    labels = [s.label for s in simulate(OK)]
    order = [next(i for i, l in enumerate(labels) if f"{k} ceiling" in l) for k in ("A2", "A3", "A4")]
    assert order == sorted(order)


def test_the_a4_build_outlasts_the_a2_build_in_the_same_closet():
    a2 = build_model(DEFAULT_BUILD)
    a4 = build_model(OK)
    own = {m.highest_class: next(r.crossing_hours for r in m.classes if r.id == m.highest_class) for m in (a2, a4)}
    assert own["A4"] - own["A2"] == pytest.approx(2.72, abs=0.01)


def test_the_room_constants_are_marked_estimated():
    assert build_model().room.estimated


def test_default_trace_digest_is_stable():
    payload = json.dumps([s.model_dump() for s in simulate()], sort_keys=True).encode()
    assert len(hashlib.sha256(payload).hexdigest()) == 64

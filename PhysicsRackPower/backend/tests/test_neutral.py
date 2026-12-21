"""The neutral current (DCI-026): one derived number per tick, checked
against an independent phasor sum, its limiting cases and the worked table
in the README. Also the digest that pins every other field of the trace, and
the held lab that asks the learner to shrink the neutral with one move."""

from __future__ import annotations

import cmath
import hashlib
import json
import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

import app.labs as labs_module
import app.presets  # noqa: F401  (registers the Explain prose)
from app.constants import value as C
from app.engine import neutral_current, simulate
from app.labs import (
    GAMING_ATTEMPTS,
    HELD_GAMING_ATTEMPTS,
    HELD_LABS,
    HELD_REFERENCE_SOLUTIONS,
    LABS,
    LABS_BY_ID,
    REFERENCE_SOLUTIONS,
    grade_scenario,
)
from app.leveling import leveled, registry
from app.models import Scenario, SimEvent
from app.presets import BALANCED, CONFIG_PRESETS, EXPLAINS, GUIDED_SCENARIOS
from twinkit.proptest import property_settings
from twinkit.testing import assert_lab_invariants

VOLTS_PF = C("phase_voltage_v") * C("power_factor")

# The reported neutral is rounded to 0.01 A, so it sits within 0.005 A of the
# engine's exact value. The check below rebuilds the currents from the
# reported phase watts, which are rounded to 0.1 W: 0.05 W is 0.0002 A per
# phase, and the sum of three phasors moves by at most the sum of their
# errors. 0.005 + 3 x 0.0002 is inside the spec's 0.01 A.
PHASOR_TOL_A = 0.01

A_B = cmath.exp(-2j * math.pi / 3)   # phase B, 120 degrees behind A
A_C = cmath.exp(+2j * math.pi / 3)   # phase C, 120 degrees ahead of A


def phasor_sum(i_a: float, i_b: float, i_c: float, lag_rad: float = 0.0) -> float:
    """The neutral current the long way: three complex phasors, added. The
    engine does not use complex numbers, so this shares no code with it.
    ``lag_rad`` is the common power-factor angle."""
    lag = cmath.exp(-1j * lag_rad)
    return abs(i_a * lag + i_b * A_B * lag + i_c * A_C * lag)


def every_scenario() -> dict[str, Scenario]:
    """Every scenario the app ships: the config presets, the guided
    scenarios, the default GET, and every lab's start and reference."""
    runs = {f"preset:{p.id}": Scenario(config=p.config) for p in CONFIG_PRESETS}
    runs |= {f"guided:{g.id}": g.scenario for g in GUIDED_SCENARIOS}
    runs["default"] = Scenario(
        config=BALANCED, events=[SimEvent(at_s=180, action="utility-fail")],
    )
    for lab in LABS:
        runs[f"labstart:{lab.id}"] = Scenario.model_validate(lab.start)
        runs[f"labref:{lab.id}"] = REFERENCE_SOLUTIONS[lab.id]
    return runs


# --- The formula ------------------------------------------------------------

@pytest.mark.parametrize("amps", [0.0, 0.1, 7.1, 13.31, 15.527950310559007, 80.0, 1e6])
def test_equal_phase_currents_cancel(amps):
    assert abs(neutral_current(amps, amps, amps)) <= 1e-9


@pytest.mark.parametrize("amps", [0.44, 13.31, 26.62])
def test_one_live_phase_puts_all_of_its_current_on_the_neutral(amps):
    for triple in [(amps, 0, 0), (0, amps, 0), (0, 0, amps)]:
        assert abs(neutral_current(*triple) - amps) <= 1e-9


def test_two_equal_phases_and_an_empty_one_carry_one_phase_of_current():
    """Two arrows 120 degrees apart sum to an arrow of the same length."""
    assert abs(neutral_current(17.75, 17.75, 0) - 17.75) <= 1e-9


# Phase watts -> neutral amps at 230 V, PF 0.98: the README's worked table.
WORKED = [
    ((3000, 3000, 3000), (13.31, 13.31, 13.31), 0.00),
    ((4000, 3000, 2000), (17.75, 13.31, 8.87), 7.68),
    ((4000, 4000, 0), (17.75, 17.75, 0.00), 17.75),
    ((6000, 0, 0), (26.62, 0.00, 0.00), 26.62),
]


@pytest.mark.parametrize("watts,amps,neutral", WORKED)
def test_the_worked_table(watts, amps, neutral):
    assert (C("phase_voltage_v"), C("power_factor")) == (230, 0.98)
    exact = [w / VOLTS_PF for w in watts]
    assert [round(i, 2) for i in exact] == list(amps)
    assert round(neutral_current(*exact), 2) == neutral
    assert abs(phasor_sum(*exact) - neutral) <= 0.005 + 1e-9


def test_the_second_worked_row_by_hand():
    """4000/3000/2000 W by hand: the currents step down by a = 1000/225.4 A,
    so the pairwise differences are a, a and 2a, and
    I_N = sqrt((a^2 + a^2 + 4a^2) / 2) = a x sqrt(3)."""
    a = 1000 / 225.4
    assert abs(neutral_current(4 * a, 3 * a, 2 * a) - a * math.sqrt(3)) <= 1e-12
    assert round(a * math.sqrt(3), 2) == 7.68


AMPS = st.floats(min_value=0, max_value=200, allow_nan=False, allow_infinity=False)


@property_settings()
@given(AMPS, AMPS, AMPS, st.floats(min_value=0, max_value=1.5))
def test_the_closed_form_is_the_phasor_sum(i_a, i_b, i_c, lag):
    """Against complex arithmetic, at any common power-factor angle: the lag
    turns all three arrows together and leaves the length of the sum alone."""
    n = neutral_current(i_a, i_b, i_c)
    assert abs(n - phasor_sum(i_a, i_b, i_c, lag)) <= 1e-9
    # The form the Explain entry prints, clamped against float error.
    radicand = (i_a * i_a + i_b * i_b + i_c * i_c
                - i_a * i_b - i_b * i_c - i_c * i_a)
    assert abs(n - math.sqrt(max(0.0, radicand))) <= 1e-5
    # Never more than the largest phase current, never negative, and blind
    # to which phase is called A.
    assert 0.0 <= n <= max(i_a, i_b, i_c) + 1e-9
    assert abs(n - neutral_current(i_b, i_c, i_a)) <= 1e-9
    assert abs(n - neutral_current(i_a, i_c, i_b)) <= 1e-9


# --- The trace ----------------------------------------------------------------

def test_neutral_matches_the_phasor_sum_on_every_tick_of_every_scenario():
    ticks = 0
    for name, scenario in every_scenario().items():
        trace, _log, _summary = simulate(scenario)
        for s in trace:
            if s.feeds is not None:
                # TI-046: two PDUs, two neutrals. Each is its own phasor sum
                # and the headline figure is the larger.
                for f in s.feeds.values():
                    own = phasor_sum(*(f.phase_w[p] / VOLTS_PF for p in "ABC"))
                    assert abs(f.neutral_amps - own) <= PHASOR_TOL_A, name
                assert s.neutral_amps == max(
                    f.neutral_amps for f in s.feeds.values()), name
                ticks += 1
                continue
            from_watts = phasor_sum(
                s.phase_a_w / VOLTS_PF, s.phase_b_w / VOLTS_PF, s.phase_c_w / VOLTS_PF,
            )
            assert abs(s.neutral_amps - from_watts) <= PHASOR_TOL_A, (
                f"{name} t={s.t}: neutral {s.neutral_amps} A, phasor sum {from_watts} A"
            )
            # Against the amps the meters show, each rounded to 0.01 A.
            from_amps = phasor_sum(s.phase_a_amps, s.phase_b_amps, s.phase_c_amps)
            assert abs(s.neutral_amps - from_amps) <= 0.005 + 3 * 0.005 + 1e-9, name
            largest = max(s.phase_a_amps, s.phase_b_amps, s.phase_c_amps)
            assert s.neutral_amps <= largest + 0.01, f"{name} t={s.t}"
            assert s.neutral_amps >= 0
            ticks += 1
    assert ticks > 5000


def test_the_balanced_preset_reads_as_no_neutral_current():
    """700 / 600 / 700 W: two equal phases and one 100 W lighter, so the
    neutral carries the difference, 100 W / 225.4 = 0.44 A. That is under the
    0.5 A below which the rose draws a dot."""
    s = simulate(Scenario(config=BALANCED))[0][0]
    assert (s.phase_a_w, s.phase_b_w, s.phase_c_w) == (700, 600, 700)
    assert s.neutral_amps == 0.44 < 0.5


def test_a_move_changes_the_neutral_on_the_tick_it_changes_the_bars():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "balance-the-phases")
    trace, _log, _summary = simulate(g.scenario)
    by_t = {s.t: s for s in trace}
    # All six servers on A: the neutral carries phase A's whole current.
    assert by_t[119].neutral_amps == by_t[119].phase_a_amps == 8.87
    for t in (120, 150, 180):
        before, after = by_t[t - 1], by_t[t]
        assert after.phase_a_amps < before.phase_a_amps
        assert after.neutral_amps < before.neutral_amps, f"t={t}"
    assert by_t[180].neutral_amps == by_t[600].neutral_amps == 0.44


def test_a_tripped_phase_counts_as_zero_amps():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "breaker-math")
    trace, _log, summary = simulate(g.scenario)
    assert summary.tripped_phases == ["A"]
    assert trace[130].neutral_amps == trace[130].phase_a_amps > 16
    assert trace[-1].neutral_amps == 0


# --- Every other field is what it was -----------------------------------------
# Captured from the engine before neutral_amps existed (2026-12-05), over the
# serialized trace with that one key removed, the log and the summary.

PINNED_SHA256 = {
    # TI-046: two PDUs, pinned when the scenario was added.
    "guided:the-second-feed-is-not-spare":
        "09b27c3786943c28664dc64b55d403835725b9b9cd2483740651273ecf9b4d1f",
    # DCI-088 / 093 / 113 added these three guided scenarios; their traces
    # carry the opt-in fields too, which the digest pins with the rest.
    # Re-pinned 2026-12-18 (DCI-380): meanAmps60S / rmsAmps60S became
    # meanAmps60s / rmsAmps60s, the keys the frontend reads. Values unchanged.
    "guided:pulsing-gpus":
        "8d7a68f5dc0bc6fefb1fb7bff79f422d2084054943cf66add297b1f52e1d6434",
    "guided:the-neutral-that-should-be-zero":
        "c31cc1cd0c807ed52e56e192ab95343b248b735f609a3ed6e50aaf42c73c6a29",
    "guided:will-it-last-until-the-generator":
        "328e8e60daea3ba25821fa8d2f59a0c0640961110a3b1673a8bf400af3ed86ff",
    "default":
        "eed27d01aad101268446087f1582fed888c1b3fc54e88076ecbe85c4408f9d90",
    "guided:balance-the-phases":
        "4e60386bdde654d7680b00e99df145c746e63a879052812cbcb9fcc325a76fce",
    "guided:breaker-math":
        "b272e4a2b0e90f98b85a6e4ccaced776e35a29ca2809db363d7e8625e6188f3d",
    "guided:chemistry-choice":
        "2704aae839cedbdf75e1ac8f6b1f33d6d022af24d5c05e3eeabcfb907d34d35c",
    "guided:old-batteries":
        "a38c3178931d2b90d19f7aa81a2821fd77295cfe1fdc6aee3dff2297ed0ed003",
    # DCI-069's guided scenario: the lopsided preset with no events, so the
    # same trace and the same digest as preset:lopsided below.
    "guided:plan-the-moves":
        "051c0b91a066731b46067ddfeccb68f9638b08c1ca60b823712570b4129f26dc",
    # DCI-389: new scenarios, pinned as first built.
    "guided:short-in-a-cord":
        "045758ed37bb78ef257450787b1b6750ab82040473b080c11ead407cd8e58bc4",
    # DCI-389: new scenarios, pinned as first built.
    "guided:selective-feed":
        "b9dcca0118b3d49526f26181d82b14c61b5dbd1aa7e5447f715e3a8bc3c13773",
    # DCI-300: new scenarios, pinned as first built.
    "guided:the-restore-not-the-outage":
        "b3f8b5b1de2ec0906f51d6f38d2d3b4a66725300c63ba92735b4acb8c80157e2",
    "guided:staggered-restore":
        "293013429efb8d2e02728b46ed7bba5762ffd1f7fbed98cfb2956b567f8f2640",
    "guided:self-test-truth":
        "f4da50609efc5aa1aef437f5484a9e6d9d73297abdd1420ef514d84bd00d78f3",
    "labref:honest-front-panel":
        "f14dbd9cda94f3f3fc2a16992b4657a9c808bd16134c12d6c16c3729486e8c99",
    "labref:surge-on-battery":
        "9a875016a0463f060ef088e4a4479f3a2d5ddcaf5ed0f154ba24a6c162df820f",
    "labref:three-feeds-eight-servers":
        "5356314e3d8ee3d52a9d5f83ed5ebfaeddfce4a8a159037a4d9ded6f5daa42b6",
    "labstart:honest-front-panel":
        "991773cd193ebd05ff8252affdf78c2db079dccdb9f457fb11e2c43779280853",
    "labstart:surge-on-battery":
        "57b366aa6fa83385949bce92a74c63be1253c1aeabb6a8dcb4d37abc56536210",
    "labstart:three-feeds-eight-servers":
        "36462f26dc789712544f9b436c87e215952198d9b4ab0589a61ed980c0062611",
    "preset:balanced":
        "681e7e25b4c7b84e1183d6cb5c639bc665330226d544b254db8758c4245cb033",
    "preset:heavy-phase":
        "91e30313b848694737af20dd4293bea9696a88ed309319a6388edccf8f80e244",
    "preset:lopsided":
        "051c0b91a066731b46067ddfeccb68f9638b08c1ca60b823712570b4129f26dc",
    "preset:old-batteries":
        "294a3e632a0fddd0a5c545cf0260c9ec4e8eee19e9e1adef42f0bac85c4803af",
}


def _digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    rows = [s.model_dump(by_alias=True) for s in trace]
    for row in rows:
        row.pop("neutralAmps")
    blob = json.dumps(
        {"t": rows, "l": [e.model_dump() for e in log], "s": summary.model_dump()},
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode()).hexdigest()


def test_no_other_field_of_any_shipped_trace_moved():
    runs = every_scenario()
    assert set(runs) == set(PINNED_SHA256)
    moved = [name for name, sc in runs.items() if _digest(sc) != PINNED_SHA256[name]]
    assert not moved, f"traces changed outside neutralAmps: {moved}"


# --- The Explain entry and the wire ----------------------------------------------

def test_the_explain_entry_states_its_limits_at_every_level():
    entry = next(e for e in EXPLAINS if e.id == "neutral-current")
    assert entry.equation == labs_module.EQ_NEUTRAL
    for level in (1, 3, 5):
        text = leveled(entry, level).explanation.lower()
        assert "harmonic" in text or "three times" in text, level
        assert "breaker" in text and "sized" in text, level
        assert "—" not in text


def test_the_field_goes_over_the_wire_as_neutral_amps():
    from fastapi.testclient import TestClient

    from app.main import app

    body = TestClient(app).get("/api/simulate").json()
    assert all("neutralAmps" in s for s in body["trace"])
    assert body["trace"][0]["neutralAmps"] == 0.44


# --- The held lab ------------------------------------------------------------------

def test_the_held_lab_meets_the_lab_invariants():
    assert_lab_invariants(
        HELD_LABS,
        grade_scenario,
        HELD_REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=Scenario.model_validate,
        gaming_attempts=HELD_GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_the_held_lab_is_not_served():
    from fastapi.testclient import TestClient

    from app.main import app

    lab = HELD_LABS[0]
    assert lab.id not in LABS_BY_ID and lab.id not in GAMING_ATTEMPTS
    client = TestClient(app)
    assert lab.id not in [x["id"] for x in client.get("/api/labs").json()]
    assert client.post(f"/api/labs/{lab.id}/grade", json=lab.start).status_code == 404


def test_the_held_lab_measures_what_it_says():
    lab = HELD_LABS[0]
    start = Scenario.model_validate(lab.start)
    naive = grade_scenario(lab.id, start)
    assert [c.id for c in naive.criteria if not c.passed] == ["neutral-halved"]
    assert naive.metrics["finalNeutralAmps"] == 7.3
    assert naive.metrics["serversMovedFromNeutralStart"] == 0

    ref = grade_scenario(lab.id, HELD_REFERENCE_SOLUTIONS[lab.id])
    assert ref.metrics["finalNeutralAmps"] == lab.objective.par == 0.44
    assert ref.metrics["peakNeutralAmps"] == 7.3
    assert ref.metrics["serversMovedFromNeutralStart"] == 1

    # The same move made in the build panel (a config edit) grades the same.
    loads = [ld.model_copy() for ld in start.config.loads]
    loads[3] = loads[3].model_copy(update={"phase": "C"})
    edited = start.model_copy(update={
        "config": start.config.model_copy(update={"loads": loads}),
    })
    assert grade_scenario(lab.id, edited).score == ref.score == 100

    # No single move beats par, and the criteria name each dodge.
    best = min(
        grade_scenario(lab.id, start.model_copy(update={"events": [
            SimEvent(at_s=0, action="move-load", index=i, phase=p),
        ]})).metrics["finalNeutralAmps"]
        for i in range(8) for p in "ABC"
    )
    assert best == 0.44
    failed = {
        name: [c.id for c in grade_scenario(lab.id, sc).criteria if not c.passed]
        for name, sc in HELD_GAMING_ATTEMPTS[lab.id].items()
    }
    assert failed["re-plug the whole rack"] == ["one-move"]
    assert failed["swap wattages between slots instead of moving"] == ["one-move"]
    assert failed["move the wrong server"] == ["neutral-halved"]
    assert "no-trip" in failed["let the breaker shed phase A"]
    assert "never-dark" in failed["go dark before the last tick"]

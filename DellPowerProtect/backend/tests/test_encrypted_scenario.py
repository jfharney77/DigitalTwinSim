"""The encrypted-backups failure scenario (TI-086)."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

import app.encrypted as encrypted_module
from app.anatomy import ANATOMY
from app.encrypted import (
    DEFAULT_USABLE_TB,
    NIGHT_UNIQUE_TB,
    SCENARIO,
    SCENARIO_ID,
    simulate_encrypted,
)
from app.engine import VAULT, simulate
from app.leveling import LEVELS, leveled, registry
from app.main import app
from app.models import EncryptedResponse
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

HELD = TraceProfile(phases=["attack", "night", "held"], anatomy=ANATOMY)
FULL = TraceProfile(phases=["attack", "night", "full"], anatomy=ANATOMY)
client = TestClient(app)

SWEEP = [
    dict(share=share, usable_tb=cap, nights=nights, re_encrypt=again)
    for share, cap, nights, again in itertools.product(
        (0.05, 0.25, 0.5, 1.0), (30, 51, 77, 100, 200), (1, 3, 14), (False, True)
    )
]


def test_trace_invariants_and_purity():
    assert_trace_invariants(simulate_encrypted(), HELD)
    assert_trace_invariants(simulate_encrypted(re_encrypt=True), FULL)
    assert_deterministic(simulate_encrypted)
    assert_engine_is_pure(encrypted_module)


def test_it_starts_where_the_happy_path_is_attacked():
    attack = next(s for s in simulate() if s.phase == "attack")
    first = simulate_encrypted()[0]
    assert (first.logical_tb, first.stored_tb, first.elapsed_hours) == (
        attack.logical_tb, attack.stored_tb, attack.elapsed_hours
    )


@pytest.mark.parametrize("share, cipher", [(0.25, 25), (1.0, 100)])
def test_one_encrypted_night_adds_the_share_plus_the_normal_data(share, cipher):
    trace = simulate_encrypted(share=share, usable_tb=200)
    assert trace[0].stored_tb == 25
    assert trace[1].stored_tb == 25 + cipher + NIGHT_UNIQUE_TB
    assert trace[1].encrypted_tb == cipher


def test_the_default_fits_one_encrypted_night_and_not_repeated_ones():
    once = simulate_encrypted()
    assert DEFAULT_USABLE_TB == 100
    assert [s.phase for s in once] == ["attack", "night", "night", "night", "held"]
    assert [s.stored_tb for s in once] == [25, 51, 52, 53, 53]
    again = simulate_encrypted(re_encrypt=True)
    assert [s.phase for s in again] == ["attack", "night", "night", "full"]
    assert [s.stored_tb for s in again] == [25, 51, 77, 100]
    assert again[-1].fills_on_night == 3 and again[-1].free_tb == 0


@pytest.mark.parametrize("params", SWEEP)
def test_ledger_ratio_and_locks_on_every_step(params):
    trace = simulate_encrypted(**params)
    for s in trace:
        assert s.stored_tb == s.locked_tb + s.encrypted_tb + s.new_tb
        assert s.free_tb == s.capacity_tb - s.stored_tb >= 0
        assert s.ratio == round(s.logical_tb / s.stored_tb, 1)
        assert bool(s.alerts) == (s.stored_tb * 100 >= 90 * s.capacity_tb)
        assert not {"gap", *VAULT} & set(s.active_regions)
    assert all(s.ratio < trace[0].ratio for s in trace[1:])
    assert all(b.locked_tb >= a.locked_tb for a, b in zip(trace, trace[1:]))
    last = trace[-1]
    assert last.phase in ("full", "held") and last.policy_paused
    assert [s.policy_paused for s in trace].count(True) == 1
    if last.phase == "full":
        assert last.night == last.fills_on_night and last.stored_tb == last.capacity_tb
    else:
        assert last.night == params["nights"] < last.fills_on_night


def test_prose_is_leveled_and_no_parameters_collide():
    """The descriptions interpolate the parameters, so two runs must never
    register different variants under one level-3 text (L() would raise)."""
    for params in SWEEP:
        simulate_encrypted(**params)
    reg = registry()
    for s in simulate_encrypted() + simulate_encrypted(re_encrypt=True):
        variants = reg[s.description]
        assert {1, 3, 5} <= set(variants)
        assert len(variants[1]) > len(variants[5]), s.label
    for text in (SCENARIO.summary, SCENARIO.intro, SCENARIO.counters_note):
        assert len(reg[text][1]) > len(reg[text][5])
    base = EncryptedResponse(scenario=SCENARIO_ID, trace=simulate_encrypted())
    assert leveled(base, 3).model_dump() == base.model_dump()
    for level in LEVELS:
        assert all(s.description.strip() for s in leveled(base, level).trace)


def test_the_endpoints():
    got = client.get(f"/api/lifecycle?scenario={SCENARIO_ID}&level=1").json()
    posted = client.post("/api/lifecycle/encrypted?level=1", json={}).json()
    assert got == posted and got["scenario"] == SCENARIO_ID
    body = {"encryptedShare": 1.0, "usableTb": 100, "nights": 3, "reEncrypt": False}
    full = client.post("/api/lifecycle/encrypted", json=body).json()["trace"]
    assert [s["phase"] for s in full] == ["attack", "full"]
    for bad in ({"encryptedShare": 1.5}, {"usableTb": 10}, {"nights": 0}):
        assert client.post("/api/lifecycle/encrypted", json=bad).status_code == 422
    assert all("dell.com" in s.url for s in SCENARIO.sources)

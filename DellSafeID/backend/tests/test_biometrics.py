"""Fingers, tries and the false-accept budget (DCI-290): both of the spec's
tables, recomputed, and the endpoint that serves them."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import biometrics as B
from app.biometrics_panel import BIOMETRICS
from app.leveling import LEVELS
from app.main import app as api

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures" / "biometrics.json"

# sensor, fingers, tries -> "1 in N" (the spec's motivation table)
STRANGER = [
    ("large", 1, 1, 100_000),
    ("large", 1, 5, 20_000),
    ("large", 2, 5, 10_000),
    ("large", 10, 5, 2_000),
    ("small", 2, 5, 5_000),
    ("small", 10, 5, 1_000),
]


@pytest.mark.parametrize("sensor,fingers,tries,one_in", STRANGER)
def test_a_strangers_odds(sensor, fingers, tries, one_in):
    p = B.impostor_accept(B.sensor(sensor).far_limit, fingers, tries)
    assert B.one_in(p) == pytest.approx(one_in, rel=0.01)


def test_the_acceptance_figures():
    assert B.one_in(B.impostor_accept(1e-5, 10, 5)) == pytest.approx(2000, rel=0.01)
    assert B.one_in(B.impostor_accept(2e-5, 10, 5)) == pytest.approx(1000, rel=0.01)
    assert B.pin_guess(4, 5) == 5 / 10_000
    assert B.one_in(B.pin_guess(4, 5)) == 2000
    assert B.one_in(B.pin_guess(6, 5)) == pytest.approx(200_000)


def test_ten_fingers_on_a_small_reader_is_twice_as_easy_as_the_pin():
    small = B.impostor_accept(B.sensor("small").far_limit, 10, 5)
    large = B.impostor_accept(B.sensor("large").far_limit, 10, 5)
    pin = B.pin_guess(4, 5)
    assert small / pin == pytest.approx(2.0, rel=0.01)
    # On a large reader the same policy only matches the PIN, a hair under it.
    assert large < pin and large / pin == pytest.approx(1.0, rel=0.001)


def test_fingers_and_tries_only_matter_as_their_product():
    far = B.sensor("small").far_limit
    assert B.impostor_accept(far, 2, 5) == B.impostor_accept(far, 5, 2) == B.impostor_accept(far, 10, 1)
    odds = [B.impostor_accept(far, m, 5) for m in range(1, B.MAX_FINGERS + 1)]
    assert odds == sorted(odds) and len(set(odds)) == len(odds)


def test_microsofts_limits_are_the_data():
    limits = {s.id: (s.far_limit, s.frr_limit) for s in B.SENSORS}
    assert limits == {"large": (0.00001, 0.10), "small": (0.00002, 0.10), "swipe": (0.00002, 0.10)}
    assert B.TPM_LOCK_FAILURES == 32 and B.TPM_FORGET_MINUTES == 10
    assert BIOMETRICS.tpm_burst.one_in == 312.5


def test_a_flat_ten_percent_fleet():
    r = B.fallback_rate(frr_good=0.10, frr_bad=0.10, bad_day=0.0)
    assert r["signins"] == 8000
    assert r["first_try_failures"] == pytest.approx(800)
    assert r["fallbacks_clustered"] == pytest.approx(0.08, rel=1e-9)
    assert r["ratio"] == pytest.approx(1.0)


def test_bad_finger_days_set_the_fallbacks():
    r = B.fallback_rate()
    assert r["average_frr"] == pytest.approx(0.0725)
    assert r["first_try_failures"] == pytest.approx(580)
    assert r["fallbacks_clustered"] == pytest.approx(12.5, rel=0.001)
    assert r["fallbacks_independent"] == pytest.approx(0.016, rel=0.01)
    assert r["ratio"] == pytest.approx(780, rel=0.01)
    # The average reject rate is lower than the flat ceiling and the fallbacks
    # are about 156 times higher.
    flat = B.fallback_rate(frr_good=0.10, frr_bad=0.10, bad_day=0.0)
    assert r["average_frr"] < flat["average_frr"]
    assert r["fallbacks_clustered"] / flat["fallbacks_clustered"] == pytest.approx(156.3, rel=0.01)


def test_refusals():
    with pytest.raises(ValueError):
        B.impostor_accept(1e-5, 0, 5)
    with pytest.raises(ValueError):
        B.impostor_accept(2.0, 1, 1)
    with pytest.raises(ValueError):
        B.fallback_rate(frr_bad=1.5)
    with pytest.raises(KeyError):
        B.sensor("iris")
    assert B.pin_guess(1, 50) == 1.0


def test_the_module_is_pure():
    assert_engine_is_pure(B)


def test_the_served_tables_and_the_copy():
    assert [(r.sensor, r.fingers, r.tries) for r in BIOMETRICS.impostor] == [row[:3] for row in STRANGER]
    assert {f.id: f.fallbacks_clustered for f in BIOMETRICS.fleet} == {"flat": 0.08, "clustered": 12.502375}
    client = TestClient(api)
    findings = set()
    for level in LEVELS:
        body = client.get(f"/api/biometrics?level={level}").json()
        assert body["defaultSensor"] == "small" and body["defaultTries"] == 5
        for key in ("finding", "floor", "lockout", "fleetNote"):
            assert body[key].strip()
        findings.add(body["finding"])
    assert len(findings) == len(LEVELS)
    # The copy must say whose numbers these are.
    standard = client.get("/api/biometrics").json()["floor"]
    assert "Microsoft's limits for a certified reader" in standard
    assert "not measured values for a Dell model" in standard


def test_the_frontend_fixture_is_what_the_backend_serves():
    """frontend/src/biometrics.test.ts holds the page's arithmetic to this
    file. Regenerate with REGEN_FIXTURES=1 after a deliberate change."""
    text = json.dumps(TestClient(api).get("/api/biometrics").json(), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(text, encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == text

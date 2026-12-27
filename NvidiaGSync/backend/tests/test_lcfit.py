"""DCI-313: the director model fitted to a measured grey-to-grey matrix. The
fit is data written by ``scripts/gen_lc_fit.py``; the fitted matrix is
recomputed here from ``twinkit.lcresponse`` so the stored figures cannot
drift (the fit itself takes about 45 s and is checked by ``--check``)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit import lcresponse as lc
from twinkit.testing import assert_engine_is_pure

from app import lc_fit, lcfit
from app.lc_fit import FIT
from app.main import app

CLIENT = TestClient(app)


def test_the_stored_matrices_are_what_twinkit_gives():
    fitted = lc.chen_2016_cell(FIT["gamma_scale"], FIT["delta_eps"], FIT["delta_n"])
    for key, p in (("fitted", fitted), ("published", lc.chen_2016_cell())):
        m = lc.fastest_drive_gtg(p)
        stored = FIT[key]["matrix"]
        for a in range(8):
            for b in range(8):
                if a == b:
                    assert stored[a][b] is None
                    continue
                # gamma_scale etc. are stored rounded; a hundredth of a ms.
                assert stored[a][b] == pytest.approx(m[a][b], abs=0.011), (key, a, b)
        assert FIT[key]["threshold_v"] == pytest.approx(lc.threshold_v(p), abs=1e-3)


def test_the_fit_and_the_twinkit_test_use_the_same_values():
    """twinkit/tests/test_lcresponse.py types the fitted values to stay free
    of twins; they must be these."""
    assert FIT["gamma1_mpa_s"] / 1000 == pytest.approx(0.05352, abs=1e-5)
    assert -FIT["delta_eps"] == pytest.approx(2.7569, abs=1e-4)
    assert FIT["delta_n"] == pytest.approx(0.08573, abs=1e-5)


def test_pinned_figures():
    f, p = FIT["fitted"], FIT["published"]
    assert (f["within_25"], f["transitions"]) == (51, 56)
    assert p["within_25"] == 40
    assert f["rms_log"] == pytest.approx(0.1428, abs=5e-4)
    assert f["threshold_v"] == pytest.approx(2.194, abs=1e-3)
    assert p["threshold_v"] == pytest.approx(2.317, abs=1e-3)


def test_the_served_check():
    body = CLIENT.get("/api/lcfit?level=3").json()
    assert body["fittedWithin"] == 51 and body["publishedWithin"] == 40
    assert len(body["cells"]) == 56
    misses = {(c["start"], c["end"]) for c in body["misses"]}
    assert misses == {(1, 2), (1, 3), (1, 5), (2, 3), (7, 8)}
    assert all(abs(c["fittedErrorPercent"]) > 25 for c in body["misses"])
    assert body["measuredThresholdVolts"] == 2.1
    assert "51 of 56" in body["note"]
    for level in (1, 3, 5):
        b = CLIENT.get(f"/api/lcfit?level={level}").json()
        assert b["note"] and b["limits"]
    assert body["sources"][0]["url"] == lc.CHEN_2016_URL


def test_the_modules_are_pure():
    assert_engine_is_pure(lcfit, also_ban=("random",))
    assert_engine_is_pure(lc_fit, also_ban=("random",))

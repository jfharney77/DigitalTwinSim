"""DCI-180: the Reflex margin when frame times wobble."""

from __future__ import annotations

import ast

import pytest
from fastapi.testclient import TestClient

import app.jitter as jitter
from app.engine import frame_timing, ledger
from app.jitter_study import study
from app.main import app as api

client = TestClient(api)
SIGMA = jitter.sigma_of(1.0, 1.5)

# margin: mean ms, p99 ms, idle % simulated, idle % of one GPU time (the
# spec's closed-form column, E / G).
TABLE = {
    0.0: (14.23, 18.58, 6.69, 7.19),
    1.0: (14.84, 19.46, 3.15, 3.27),
    2.0: (15.63, 20.44, 1.18, 1.21),
    3.0: (16.55, 21.44, 0.35, 0.36),
    4.0: (17.52, 22.44, 0.08, 0.08),
}


@pytest.mark.parametrize("margin", sorted(TABLE))
def test_the_worked_table(margin):
    mean, p99, simulated, per_gpu_frame = TABLE[margin]
    s = jitter.run(margin)
    assert round(s.mean_latency_ms, 2) == mean
    assert round(s.p99_latency_ms, 2) == p99
    assert round(100 * s.gpu_idle_fraction, 2) == simulated
    closed = 100 * jitter.idle_closed_form(margin, SIGMA) / jitter.GPU_MS
    assert round(closed, 2) == per_gpu_frame
    assert abs(closed - simulated) <= (0.05 if margin >= 2 else 0.6)
    # As a share of GPU time, E / (G + E), it agrees at every margin.
    share = 100 * jitter.idle_fraction_closed_form(margin, SIGMA)
    assert abs(share - 100 * s.gpu_idle_fraction) <= 0.05


def test_no_jitter_is_the_traces_own_timeline():
    s = jitter.run(0.0, sigma_cpu=0.0, sigma_gpu=0.0, frames=200)
    spans = ledger("reflex")["_spans"]
    exact = spans["render"][1] - spans["sample"][1]
    assert exact == jitter.off_latency_ms(mode="reflex") == 13.5
    assert s.mean_latency_ms == s.p99_latency_ms == exact
    assert s.gpu_idle_fraction == 0.0
    assert frame_timing("reflex", 4.0, 10.0).sleep == 6.0


def test_reflex_off_line_is_the_traces_counterfactual():
    spans = ledger("off")["_spans"]
    assert jitter.off_latency_ms() == spans["render"][1] - spans["sample"][1] == 30.0


def test_idle_falls_as_the_margin_grows():
    idle = [p.gpu_idle_pct for p in study().points]
    assert all(a > b for a, b in zip(idle, idle[1:]))


def test_the_newsvendor_quantiles():
    assert round(SIGMA, 3) == 1.803
    got = [round(jitter.margin_for(p, 1.803), 2) for p in (0.20, 0.10, 0.05, 0.01)]
    assert got == [1.52, 2.31, 2.97, 4.19]
    m = jitter.margin_for(0.10, SIGMA)
    assert jitter.idle_probability(m, SIGMA) == pytest.approx(0.10)
    assert round(100 * jitter.run(m).gpu_idle_fraction, 1) == 0.8


def test_the_chosen_margin_minimises_the_stated_cost():
    def cost(m):
        return jitter.LATENCY_WEIGHT * m + jitter.idle_closed_form(m, SIGMA)

    best = jitter.margin_for(jitter.LATENCY_WEIGHT, SIGMA)
    assert cost(best) < cost(best - 0.1) and cost(best) < cost(best + 0.1)


def test_the_chosen_margin_keeps_most_of_what_reflex_saves():
    s = study()
    kept = s.off_latency_ms - s.best.mean_latency_ms
    assert kept > 0.8 * (s.off_latency_ms - s.exact_latency_ms)


def test_the_module_is_pure_and_seeded():
    # Not assert_engine_is_pure: that bans ``random``, and this module's
    # seeded generator is the point of it.
    tree = ast.parse(open(jitter.__file__, encoding="utf-8").read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.add(node.module)
    assert names <= {"__future__", "math", "random", "dataclasses", "statistics"}
    assert jitter.run(1.0, frames=500) == jitter.run(1.0, frames=500)


def test_served_at_every_level_beside_the_unchanged_trace():
    happy = client.get("/api/click").json()
    for level in range(1, 6):
        body = client.get(f"/api/click?scenario=jitter&level={level}").json()
        assert body["jitter"]["latencyWeight"] == 0.10
        assert len(body["jitter"]["points"]) == 17
    body = client.get("/api/click?scenario=jitter").json()
    assert body["trace"] == happy["trace"]
    assert "jitter" not in happy
    assert "jitter" not in client.get("/api/click?scenario=cpu-bound").json()
    assert "illustrative" in body["jitter"]["modelNote"]
    words = {
        level: client.get(f"/api/click?scenario=jitter&level={level}").json()["jitter"]["summary"]
        for level in (1, 3, 5)
    }
    assert len(words[1]) > len(words[3]) > len(words[5])

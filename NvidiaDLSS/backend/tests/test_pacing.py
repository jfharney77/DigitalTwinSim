"""DCI-353: pacing generated frames when render times wobble. The tables are
pinned here and checked against the independent working in
``tools/dlss_pacing_tables.py``, which imports nothing from the twin."""

from __future__ import annotations

import ast
import importlib.util
import math
import re
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import pacing as p
from app.engine import PANEL_HZ, simulate
from app.leveling import leveled
from app.main import app

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "dlss_pacing_tables.py"
_spec = importlib.util.spec_from_file_location("dlss_pacing_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

BASE = p.base_input()
SHORT = replace(BASE, plan_factor=0.95)
ROWS = {r.id: r for r in p.pacing().rows}
CHECKS = {c.id: c for c in p.pacing().checks}


def run(**kw):
    return p.simulate_pacing(replace(BASE, **kw))


# --- the operating point is the trace's ---------------------------------------


def test_the_mean_interval_is_the_traces_frame_cost():
    pace = next(s for s in simulate() if s.phase == "pace")
    assert BASE.mean_ms == 16.87 == tool.MEAN_MS
    # 59 whole frames fit the second; the pacing model keeps the fraction.
    assert pace.rendered_frames == math.floor(1000 / BASE.mean_ms) == 59
    assert pace.frames_out == 236 and pace.display_slots == PANEL_HZ == tool.HZ
    inputs = p.pacing().inputs
    assert (inputs.render_ms, inputs.upscale_ms, inputs.generate_ms) == (12.5, 1.05, 3.32)
    assert inputs.render_ms + inputs.upscale_ms + inputs.generate_ms == pytest.approx(16.87)
    assert inputs.utilisation == 0.9879
    assert p.mean_frame_ms(3) == 16.07


# --- no wobble reproduces the trace's even spacing ------------------------------


def test_no_wobble_is_the_traces_hold_back():
    pace = next(s for s in simulate() if s.phase == "pace")
    still = run(cv=0.0)
    # Three output intervals, as the trace holds the rendered frame back.
    assert pace.hold_back_intervals == 3 == p.pacing().inputs.hold_back_intervals
    assert still.latency_ms == pytest.approx(3 * 16.87 / 4, abs=1e-9)
    assert p.pacing().inputs.hold_back_ms == 12.652
    # The trace counts 59 whole frames, so its interval is 1000/236 ms.
    assert pace.hold_back_ms == 12.712 == round(3 * 1000 / 236, 3)
    assert still.judder_ms == pytest.approx(0.0, abs=1e-9)
    assert still.dropped_share == 0
    fixed = run(cv=0.0, refresh="fixed")
    half, rms = p.fixed_refresh_floor()
    assert (round(half, 3), round(rms, 3)) == (2.083, 1.203)
    assert fixed.latency_ms - still.latency_ms == pytest.approx(half, rel=0.01)
    assert fixed.judder_ms == pytest.approx(rms, rel=0.01)


def test_planning_short_is_not_free_even_with_no_wobble():
    still = run(cv=0.0, plan_factor=0.95)
    assert round(still.latency_ms, 2) == 12.58
    assert round(still.judder_ms, 2) == 0.06


# --- the table ------------------------------------------------------------------

#: id: (latency, fixed latency, judder, fixed judder, judder px, dropped)
TABLE = {
    "every": (28.82, 30.87, 8.34, 8.52, 32.0, 0.0),
    "short": (19.61, 21.62, 7.88, 7.90, 30.3, 0.0),
    "drop": (13.76, 14.74, 1.00, 1.45, 3.8, 0.0178),
    "cap": (14.25, 16.32, 1.55, 1.95, 5.9, 0.0),
    "limiter": (13.23, 15.31, 0.42, 1.27, 1.6, 0.0),
    "3x-same": (11.85, 13.93, 1.26, 1.74, 4.8, 0.0),
    "3x-own": (11.29, 13.38, 1.20, 1.70, 4.6, 0.0),
    "still-every": (12.65, 14.74, 0.0, 1.20, 0.0, 0.0),
    "still-short": (12.58, 14.66, 0.06, 1.20, 0.2, 0.0),
}


@pytest.mark.parametrize("rid", sorted(TABLE))
def test_the_table_is_pinned(rid):
    row = ROWS[rid]
    got = (
        row.vrr.latency_ms, row.fixed.latency_ms, row.vrr.judder_ms,
        row.fixed.judder_ms, row.vrr.judder_px, row.vrr.dropped_share,
    )
    assert got == TABLE[rid]
    assert set(ROWS) == set(TABLE)


def test_the_drop_row_loses_few_frames_and_they_are_rendered_ones():
    drop = run(policy="preempt")
    assert round(drop.dropped_share, 4) == 0.0178
    # A batch ends on the rendered frame, so that is what a late batch loses.
    assert drop.dropped_rendered_share > 0.98
    assert round(drop.shown_per_s, 1) == 233.0


def test_rates_shown():
    assert ROWS["every"].vrr.shown_per_s == 237.3
    assert ROWS["cap"].vrr.shown_per_s == 225.2
    assert ROWS["3x-same"].vrr.shown_per_s == 177.9
    assert ROWS["cap"].utilisation == 0.9375
    assert ROWS["3x-same"].utilisation == 0.741


# --- DCI-353's own table, under its own timing ---------------------------------------

#: The spec's rows: (kwargs, latency, fixed latency, judder, fixed judder).
#: Its prototype planned the first frame of a batch one interval after the
#: batch starts, which holds the rendered frame back four intervals where
#: the trace and NVIDIA's guide hold it three.
SPEC = [
    (dict(), 33.0, 35.1, 8.30, 8.48),
    (dict(plan_factor=0.95), 23.7, 25.8, 7.87, 7.91),
    (dict(plan_factor=0.95, mean_ms=4000 / 225), 18.5, 20.6, 1.54, 1.95),
    (dict(plan_factor=0.95, multiplier=3), 17.2, 19.3, 1.26, 1.74),
    (dict(cv=0.0), 16.87, 18.95, 0.0, 1.20),
]


@pytest.mark.parametrize("kw, lat, lat_fixed, jud, jud_fixed", SPEC)
def test_the_specs_rows_reproduce_under_the_specs_timing(kw, lat, lat_fixed, jud, jud_fixed):
    a = run(delay_first=True, **kw)
    b = run(delay_first=True, refresh="fixed", **kw)
    for mine, theirs in ((a.latency_ms, lat), (b.latency_ms, lat_fixed),
                         (a.judder_ms, jud), (b.judder_ms, jud_fixed)):
        assert mine == pytest.approx(theirs, rel=0.02, abs=0.006)


def test_the_specs_timing_is_one_interval_later_than_the_trace():
    a, b = run(cv=0.0, delay_first=True), run(cv=0.0)
    assert a.latency_ms - b.latency_ms == pytest.approx(16.87 / 4)
    # and the wobble adds the same backlog either way
    assert run(delay_first=True).latency_ms - run().latency_ms == pytest.approx(16.87 / 4, abs=0.01)


def test_the_specs_drop_row_does_not_reproduce():
    # DCI-353: 16.9 ms, 0.89 ms, 12.6% dropped, "one generated frame in
    # eight". Under its own timing: 13.4%, and the frames are rendered ones.
    drop = run(policy="preempt", delay_first=True)
    assert round(drop.latency_ms, 1) == 16.9
    assert round(drop.judder_ms, 2) == 0.90
    assert round(drop.dropped_share, 3) == 0.134
    assert drop.dropped_rendered_share > 0.98
    # Seven and a half times what the trace's timing drops.
    assert drop.dropped_share > 7 * run(policy="preempt").dropped_share


# --- the second implementation ---------------------------------------------------


def _tool_kwargs(inp):
    return dict(
        m=inp.multiplier, mean=inp.mean_ms, cv=inp.cv, beta=inp.plan_factor,
        policy=inp.policy, refresh=inp.refresh, alpha=inp.alpha, n=inp.frames,
        seed=inp.seed, ar1=inp.ar1, limiter=inp.limiter_ms, warm=inp.warmup,
        hz=inp.panel_hz, delay_first=inp.delay_first,
    )


@pytest.mark.parametrize("rid", [r[0] for r in p.row_inputs()])
@pytest.mark.parametrize("refresh", ["vrr", "fixed"])
def test_both_implementations_agree_on_every_row(rid, refresh):
    inp = replace(next(r[3] for r in p.row_inputs() if r[0] == rid), refresh=refresh)
    mine, theirs = p.simulate_pacing(inp), tool.run(**_tool_kwargs(inp))
    assert mine.latency_ms == pytest.approx(theirs["latency"], rel=1e-9)
    assert mine.judder_ms == pytest.approx(theirs["judder"], rel=1e-7, abs=1e-9)
    assert mine.p99_ms == pytest.approx(theirs["p99"], rel=1e-9)
    assert mine.dropped_share == pytest.approx(theirs["dropped"], abs=1e-12)
    assert mine.shown_per_s == pytest.approx(theirs["shown_per_s"], rel=1e-9)


@pytest.mark.parametrize(
    "kw",
    [
        dict(cv=0.2, seed=7, frames=3000),
        dict(cv=0.05, plan_factor=0.9, seed=8, frames=3000, multiplier=6),
        dict(cv=0.1, ar1=0.8, plan_factor=0.95, frames=3000),
        dict(cv=0.3, policy="preempt", refresh="fixed", seed=9, frames=3000, multiplier=2),
        dict(cv=0.1, alpha=0.5, limiter_ms=17.0, frames=3000, panel_hz=144),
        dict(cv=0.1, policy="preempt", delay_first=True, frames=3000),
        dict(cv=0.15, plan_factor=0.95, delay_first=True, refresh="fixed", frames=3000),
    ],
)
def test_both_implementations_agree_off_the_table(kw):
    inp = replace(BASE, **kw)
    mine, theirs = p.simulate_pacing(inp), tool.run(**_tool_kwargs(inp))
    assert mine.latency_ms == pytest.approx(theirs["latency"], rel=1e-9)
    assert mine.judder_ms == pytest.approx(theirs["judder"], rel=1e-7, abs=1e-9)
    assert mine.dropped_share == pytest.approx(theirs["dropped"], abs=1e-12)


def test_both_implementations_agree_on_the_closed_forms():
    sigma = 1.687
    assert p.sigma_e(0.10, 16.87) == pytest.approx(tool.sigma_e(sigma))
    assert p.predictor_sd(sigma) == pytest.approx(tool.predictor_sd(sigma))
    for m in (2, 3, 4, 6):
        assert p.judder_no_carry(sigma, m) == pytest.approx(tool.judder_no_carry(sigma, m))
    for beta in (1.0, 0.95):
        rho, wait = p.kingman_planned(beta)
        t_rho, t_wait = tool.kingman(16.87, 0.10, beta, 4)
        assert rho == pytest.approx(t_rho)
        assert (wait is None) == (t_wait is None)
        if wait is not None:
            assert wait == pytest.approx(t_wait)
    assert p.fixed_refresh_floor() == pytest.approx(tool.fixed_floor())


# --- closed forms against the simulation ------------------------------------------


def test_prediction_error():
    assert round(p.sigma_e(0.10, 16.87), 2) == 1.80
    assert run().sigma_e_ms == pytest.approx(p.sigma_e(0.10, 16.87), rel=0.02)
    assert CHECKS["prediction-error"].closed == 1.803


@pytest.mark.parametrize("m, cv", [(2, 0.10), (3, 0.05), (4, 0.10), (6, 0.10)])
def test_judder_without_carry_over(m, cv):
    sigma = cv * 16.87
    closed = p.judder_no_carry(sigma, m)
    # The form DCI-353 printed: sigma_e sqrt((m-1)(2m-1) / (6 m^2)).
    assert closed == pytest.approx(
        p.sigma_e(cv, 16.87) * math.sqrt((m - 1) * (2 * m - 1) / (6 * m * m))
    )
    assert closed == pytest.approx(tool.judder_no_carry(sigma, m))
    # Against the drop-late pacer with the panel out of the way.
    free = run(policy="preempt", multiplier=m, cv=cv, panel_hz=p.NO_PANEL_HZ)
    assert closed == pytest.approx(free.judder_ms, rel=0.01)
    assert free.dropped_share < 0.01


def test_the_judder_check_row_and_what_the_panel_adds():
    row = CHECKS["judder-no-carry"]
    assert (row.closed, row.simulated) == (0.844, 0.842)
    # At 240 Hz the panel's minimum interval adds to it.
    assert ROWS["drop"].vrr.judder_ms == 1.00


def test_the_specs_form_does_not_fit_the_specs_own_timing():
    # DCI-353 set 0.84 ms beside a simulated 0.89 ms. Under its timing the
    # predictor's term is larger (0.902 ms), and dropping half the rendered
    # frames moves it again (0.933 ms with no panel limit; 0.90 at 240 Hz).
    sigma = 1.687
    delayed = p.judder_no_carry(sigma, 4, delay_first=True)
    assert round(delayed, 3) == 0.902
    assert delayed == pytest.approx(sigma * math.sqrt(2 / 7))
    assert delayed == pytest.approx(tool.judder_no_carry(sigma, 4, delay_first=True))
    for m, cv in [(2, 0.10), (3, 0.05), (4, 0.10), (6, 0.10)]:
        r = run(policy="preempt", multiplier=m, cv=cv, panel_hz=p.NO_PANEL_HZ, delay_first=True)
        under, judder = p.drop_late_delayed_closed(cv * 16.87, m)
        assert judder == pytest.approx(r.judder_ms, rel=0.01)
        assert 16.87 - under == pytest.approx(r.latency_ms, abs=0.02)
        assert (under, judder) == pytest.approx(tool.drop_late_delayed(cv * 16.87, m))
    assert round(p.drop_late_delayed_closed(sigma, 4)[1], 3) == 0.933


def test_kingman_with_the_panel_as_the_server():
    assert round(p.kingman_panel_ms(), 2) == 6.83
    added = p.queueing_added_ms()
    assert round(added, 2) == 7.03
    assert p.kingman_panel_ms() == pytest.approx(added, rel=0.15)
    # DCI-353's 6.87 ms is its own timing's latency less 16.87 ms, not less
    # the same pacer's no-wobble latency.
    assert round(run(plan_factor=0.95, delay_first=True).latency_ms - 16.87, 2) == 6.87


def test_kingman_with_the_specs_service_time_overshoots():
    rho, wait = p.kingman_planned(0.95)
    # DCI-353 quoted rho 0.988 and 6.9 ms; with E[S] of max(0.95 P, 16.67)
    # worked out, the same formula gives these.
    assert round(rho, 4) == 0.9906
    assert round(wait, 2) == 8.90
    assert wait > 1.2 * p.queueing_added_ms()
    rho1, wait1 = p.kingman_planned(1.0)
    assert rho1 > 1 and wait1 is None


def test_show_every_frame_grows_slowly_with_run_length():
    lengths = p.pacing().run_lengths
    assert [r.frames for r in lengths] == [2_000, 20_000, 100_000]
    assert [r.every_ms for r in lengths] == [26.61, 28.82, 29.26]
    assert [r.short_ms for r in lengths] == [19.40, 19.61, 19.05]
    every = [r.every_ms for r in lengths]
    assert every == sorted(every)
    # Fifty times the run adds under 3 ms: nothing like sqrt(n) growth.
    assert every[-1] - every[0] < 3
    # The plan-5%-short row does not keep rising.
    assert lengths[-1].short_ms < lengths[1].short_ms


@pytest.mark.parametrize("seed", [351, 1, 2])
@pytest.mark.parametrize("beta", [1.0, 0.95])
def test_latency_and_judder_never_fall_as_the_wobble_rises(seed, beta):
    last = (0.0, -1.0)
    for cv in (0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20):
        r = run(cv=cv, plan_factor=beta, seed=seed, frames=3000)
        assert r.latency_ms >= last[0] and r.judder_ms >= last[1]
        last = (r.latency_ms, r.judder_ms)


def test_headroom_beats_planning_short():
    # The ordering the page states.
    j = {k: ROWS[k].vrr.judder_ms for k in ROWS}
    assert j["every"] > j["short"] > j["cap"] > j["3x-same"] > j["drop"] > j["limiter"]
    assert j["short"] > 5 * j["cap"]
    assert ROWS["every"].vrr.latency_ms > 2.2 * ROWS["still-every"].vrr.latency_ms


def test_correlated_render_times_make_it_worse():
    pts = p.pacing().correlated
    assert [(q.cv, q.latency_ms, q.judder_ms) for q in pts] == [
        (0.0, 19.61, 7.88), (0.5, 32.38, 21.36), (0.8, 64.51, 50.82),
    ]


def test_the_curves_pass_through_the_table():
    curves = {c.id: c for c in p.pacing().curves}
    assert set(curves) == {"every", "short", "drop", "cap"}
    for cid, curve in curves.items():
        assert [q.cv for q in curve.points] == list(p.CV_STEPS)
        ten = next(q for q in curve.points if q.cv == 0.10)
        assert (ten.latency_ms, ten.judder_ms) == (
            ROWS[cid].vrr.latency_ms, ROWS[cid].vrr.judder_ms,
        )
    assert [q.latency_ms for q in curves["every"].points] == [12.65, 19.0, 28.82, 41.91, 57.71]


# --- module and route ---------------------------------------------------------------


def test_the_module_is_pure_and_seeded():
    # Not assert_engine_is_pure: that bans ``random``, and this module's
    # randomness is one seeded generator.
    tree = ast.parse(open(p.__file__, encoding="utf-8").read())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    assert imported <= {"__future__", "math", "random", "dataclasses", "functools", "typing"}
    assert "random.Random(inp.seed)" in open(p.__file__, encoding="utf-8").read()
    p.simulate_pacing.cache_clear()
    a = run(frames=500)
    p.simulate_pacing.cache_clear()
    assert a == run(frames=500)


def test_the_tool_imports_nothing_from_the_twin():
    text = _TOOL.read_text(encoding="utf-8")
    assert "app." not in text and "NvidiaDLSS/backend" not in text and "twinkit" not in text


def test_the_route_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/pacing").json()
    assert [r["id"] for r in body["rows"]] == [r[0] for r in p.row_inputs()]
    assert body["rows"][0]["vrr"]["p99Ms"] == 61.85
    assert body["inputs"]["seed"] == 351 and body["inputs"]["frames"] == 20_000
    assert len(body["lessons"]) == 4
    assert client.get("/api/pacing?level=9").status_code == 422
    # Nothing was added to the trace or to the scenario list.
    pixels = client.get("/api/pixels").json()
    assert "pacing" not in pixels and all("pacing" not in s for s in pixels["trace"])
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [
        "one-second", "input-starved", "fixed-share",
    ]


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_prose_is_leveled_and_quotes_the_tables_numbers(level):
    body = leveled(p.pacing(), level)
    texts = [body.intro, *body.lessons, body.run_length_note, body.assumptions]
    assert all(texts)
    other = leveled(p.pacing(), 3 if level != 3 else 1)
    assert body.intro != other.intro and body.lessons != other.lessons
    assert len(leveled(p.pacing(), 1).intro) > len(leveled(p.pacing(), 5).intro)
    # Every "N ms" a lesson quotes is a figure the tables hold.
    known = {16.87, 12.65, 4.167, 4.17, 16.67, 0.2, 4.01, 4.007, 2.08, 2.083, 1.20, 1.203}
    for r in body.rows:
        for m in (r.vrr, r.fixed):
            known |= {m.latency_ms, m.judder_ms}
    known |= {round(x, 1) for x in known} | {round(x) for x in known}
    known |= {8, 1.5, 2}  # "about" figures: 8.34 and 7.88, 1.55 and 1.26, 2.08
    for text in body.lessons:
        for num in re.findall(r"(\d+(?:\.\d+)?) ms", text):
            assert float(num) in known, (num, text)

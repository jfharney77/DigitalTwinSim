"""The resiliency model (app/availability.py, DCI-130): the closed forms
against a brute-force walk over the engine's own unit lists, the figures the
spec quotes, and what the step and the endpoint say about them."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.availability as av
import app.constants as constants
import app.resiliency as resiliency_module
from app.availability import DEFAULT_RATES, Rates
from app.constants import ESTIMATES, FIT_HOURS, HOURS_PER_YEAR, SOURCES_READ
from app.engine import (
    CF_LASERS_PER_LANE,
    CPO_PATH,
    ELS_MODULES,
    LANES_PER_ENGINE,
    LASERS_PER_ELS,
    PLUGGABLE_PATH,
    PORTS,
    PORTS_PER_MODULE,
    lanes_per_port,
    optical_sub_assemblies,
    ENGINES_PER_OSA,
    ports_of,
    simulate,
)
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def _per_year(fit: float) -> float:
    return fit / FIT_HOURS * HOURS_PER_YEAR


def brute_force(rates: Rates) -> tuple[float, float, float]:
    """(E_pl, E_els, E_osa) by visiting every part that can fail and adding
    up the ports it darkens times the hours they stay dark. Uses the
    engine's unit lists and raw counts, and none of availability's counts."""
    faceplate = rates.wait_hours + rates.swap_hours
    # Pluggable: one module per PORTS_PER_MODULE ports.
    e_pl = 0.0
    for first in range(0, PORTS, PORTS_PER_MODULE):
        module_ports = range(first, first + PORTS_PER_MODULE)
        n_lasers = len(module_ports) * lanes_per_port() * CF_LASERS_PER_LANE
        for _laser in range(n_lasers):
            e_pl += _per_year(rates.laser_fit) * len(module_ports) * faceplate
        e_pl += _per_year(rates.module_fit) * len(module_ports) * faceplate
    # Co-packaged, faceplate side: every laser of every module, then the
    # module's own electronics.
    e_els = 0.0
    for k in range(ELS_MODULES):
        block = ports_of("els", k)
        assert len(block) == LASERS_PER_ELS  # one laser per port
        for _own_port in block:
            e_els += _per_year(rates.laser_fit) * (
                1 * rates.wait_hours + len(block) * rates.swap_hours
            )
        e_els += _per_year(rates.els_fit) * len(block) * faceplate
    # Co-packaged, package side: every engine of every sub-assembly.
    e_osa = 0.0
    for j in range(optical_sub_assemblies()):
        block = ports_of("osa", j)
        assert len(block) == ENGINES_PER_OSA * LANES_PER_ENGINE // lanes_per_port()
        for _engine in range(ENGINES_PER_OSA):
            e_osa += _per_year(rates.engine_fit) * (
                len(block) * rates.osa_dark_hours + PORTS * rates.switch_out_hours
            )
    return e_pl, e_els, e_osa


CASES = [
    DEFAULT_RATES,
    DEFAULT_RATES.with_(engine_fit=5),
    DEFAULT_RATES.with_(module_fit=1_000, engine_fit=12.5, osa_dark_hours=24),
    Rates(laser_fit=7, els_fit=311, module_fit=2_000, engine_fit=40,
          wait_hours=0, swap_hours=1.75, osa_dark_hours=168, switch_out_hours=9),
    Rates(laser_fit=0, els_fit=0, module_fit=1, engine_fit=1,
          wait_hours=24, swap_hours=0, osa_dark_hours=0, switch_out_hours=0.5),
]


@pytest.mark.parametrize("rates", CASES)
def test_the_closed_forms_equal_a_walk_over_every_part(rates):
    e_pl, e_els, e_osa = brute_force(rates)
    assert av.expected_port_hours(PLUGGABLE_PATH, rates) == pytest.approx(e_pl, rel=1e-12)
    assert av.faceplate_port_hours(rates) == pytest.approx(e_els, rel=1e-12)
    assert av.terms(rates)["cpo_engines"] == pytest.approx(e_osa, rel=1e-12, abs=1e-15)
    assert av.expected_port_hours(CPO_PATH, rates) == pytest.approx(
        e_els + e_osa, rel=1e-12
    )


def test_every_count_comes_from_the_engine():
    """The counts are the engine's, and the module retypes none: its source
    holds no part count as a literal."""
    assert av.counts() == {
        "ports": 144, "modules": 72, "lasers_per_module": 8,
        "ports_per_module": 2, "lasers": 144, "els_modules": 18,
        "ports_per_laser": 1, "ports_per_els": 8, "engines": 72,
        "ports_per_osa": 6,
    }
    import ast

    source = open(av.__file__, encoding="utf-8").read()
    literals = {
        n.value for n in ast.walk(ast.parse(source))
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
        and not isinstance(n.value, bool)
    }
    # 0 and 1 (identities), 10 (the claim), 0.95 (confidence) and the
    # break-even table's own rates and waits; no 8, 6, 18, 144 or 2.
    assert literals <= {0, 0.0, 1, 10, 0.95, 150, 1_000, 2_000, 72, 24}
    # 72 here is the table's dark wait in hours, not the module count.
    assert av.TABLE_DARK_HOURS == (72, 24)
    assert av.modules() == 72 and "72" not in source.split("TABLE_MODULE_FITS")[0]


def test_the_modules_are_pure():
    for module in (av, constants, resiliency_module):
        assert_engine_is_pure(module)


# --- the spec's figures ---------------------------------------------------------


def test_lasers_alone_give_about_four_times_not_ten():
    r = DEFAULT_RATES
    assert round(av.expected_port_hours(PLUGGABLE_PATH, r), 2) == 3.12
    assert round(av.faceplate_port_hours(r), 2) == 0.79
    assert round(av.ceiling_ratio(r), 2) == 3.96
    assert r.engine_fit == 0 and av.ratio(r) == av.ceiling_ratio(r)


def test_ten_times_on_the_laser_side_needs_about_a_thousand_fit_of_module():
    r = DEFAULT_RATES.with_(module_fit=1_000, engine_fit=0)
    assert round(av.ratio(r), 2) == 10.08
    assert round(av.ratio(r), 1) == 10.1
    need = av.module_fit_for(10, DEFAULT_RATES)
    assert round(need) == 989
    assert av.ratio(DEFAULT_RATES.with_(module_fit=need)) == pytest.approx(10)


def test_each_engine_fit_costs_0_454_port_hours_a_year():
    assert round(av.port_hours_per_engine_fit(DEFAULT_RATES), 3) == 0.454


@pytest.mark.parametrize(
    "dark, module_fit, parity, ten_x",
    [
        (72, 150, 5.14, None),
        (72, 1_000, 15.76, 0.01),
        (72, 2_000, 28.26, 1.26),
        (24, 150, 8.56, None),
        (24, 1_000, 26.27, 0.02),
        (24, 2_000, 47.11, 2.11),
    ],
)
def test_the_break_even_table(dark, module_fit, parity, ten_x):
    r = DEFAULT_RATES.with_(module_fit=module_fit, osa_dark_hours=dark)
    assert round(av.engine_fit_for(1, r), 2) == parity
    got = av.engine_fit_for(10, r)
    assert (None if got is None else round(got, 2)) == ten_x
    row = next(
        x for x in av.break_even_table()
        if (x["osa_dark_hours"], x["module_fit"]) == (dark, module_fit)
    )
    assert row["engine_fit_for_parity"] == av.engine_fit_for(1, r)


def test_the_break_even_is_where_the_ratio_crosses_the_target():
    for r in CASES[:3]:
        for target in (1, 2, 10):
            fit = av.engine_fit_for(target, r)
            if fit is None:
                assert av.ceiling_ratio(r) < target
            else:
                assert av.ratio(r.with_(engine_fit=fit)) == pytest.approx(target)


def test_the_ratio_falls_as_the_engine_rate_rises():
    last = float("inf")
    for tenth in range(0, 401):
        now = av.ratio(DEFAULT_RATES.with_(engine_fit=tenth / 10))
        assert now < last
        last = now
    assert av.ratio(DEFAULT_RATES.with_(engine_fit=5.2)) < 1 < av.ratio(
        DEFAULT_RATES.with_(engine_fit=5.1)
    )


def test_shares_add_to_one_in_each_build():
    for r in CASES:
        s = av.sensitivity(r)
        assert s["pluggable_lasers"] + s["pluggable_electronics"] == pytest.approx(1)
        assert s["cpo_lasers"] + s["cpo_els"] + s["cpo_engines"] == pytest.approx(1)
    assert av.sensitivity()["pluggable_lasers"] == pytest.approx(8 * 50 / 550)


def test_counting_failures_alone_also_falls_short_at_the_defaults():
    """NVIDIA's page words one claim as mean time between incidents. On the
    same estimates the count of failures is 4.89 times lower at best."""
    assert round(av.incident_ratio(DEFAULT_RATES), 2) == 4.89
    assert av.incident_ratio(DEFAULT_RATES.with_(module_fit=725)) == pytest.approx(10)
    assert av.incident_ratio(DEFAULT_RATES.with_(engine_fit=30)) < av.incident_ratio()


def test_what_it_takes_to_show_the_parity_rate():
    hours = av.engine_hours_to_show(av.engine_fit_for(1))
    assert round(hours / 1e6) == 583
    assert round(hours / av.optical_engines() / HOURS_PER_YEAR) == 924


def test_rates_refuse_a_negative():
    with pytest.raises(ValueError):
        Rates(engine_fit=-1)
    with pytest.raises(ValueError):
        av.engine_fit_for(0)


# --- the estimates ----------------------------------------------------------------


def test_every_rate_is_labelled_an_estimate_with_a_unit():
    assert set(ESTIMATES) == set(Rates.__dataclass_fields__)
    for key, e in ESTIMATES.items():
        assert e.estimated and e.unit and e.blurb, key
        assert "estimate" in e.source, key
    # The engine rate is not an estimate of the part and says so.
    assert ESTIMATES["engine_fit"].source.startswith("not an estimate of the part")
    assert ESTIMATES["engine_fit"].value == 0
    for s in SOURCES_READ:
        assert s["url"].startswith("https://") and s["says"] and s["is_not"]


# --- the step ---------------------------------------------------------------------


def test_the_step_carries_the_model_and_only_it_does():
    trace = simulate()
    carrying = [s for s in trace if s.resiliency is not None]
    assert [s.phase for s in carrying] == ["resiliency"]
    assert trace[-1].phase == "resiliency" and trace[-2].phase == "steady"
    r = carrying[0].resiliency
    assert r.port_hours_per_year == round(av.faceplate_port_hours(), 4) == 0.7884
    assert r.cf_port_hours_per_year == round(
        av.expected_port_hours(PLUGGABLE_PATH), 4
    ) == 3.1221
    assert r.resiliency_ratio == 3.96
    assert r.engine_fit_for_parity == round(av.engine_fit_for(1), 4) == 5.1389
    assert r.engine_fit_for_ten_x is None and av.engine_fit_for(10) is None
    assert r.port_hours_per_engine_fit == 0.4541
    # Nothing is down and nothing else moved.
    assert carrying[0].ports_up == PORTS and carrying[0].ports_down == 0
    assert carrying[0].elapsed_seconds == 365 * 86_400


def test_the_steps_copy_names_every_rate_as_an_estimate():
    from app.leveling import leveled

    step = simulate()[-1]
    text = step.description
    assert "Every rate in it is an estimate, not a measurement" in text
    for figure in ("50 FIT per laser", "50 for a laser module", "150 for the rest",
                   "4-hour wait", "30-minute swap", "3.12", "0.79", "3.96",
                   "5.1 FIT per engine", "72 hours", "also an estimate",
                   "No source publishes any of these rates"):
        assert figure in text, figure
    assert "NVIDIA" in text and "twin" in text
    # Every register says the rates are estimated or guessed.
    for level in (1, 2, 3, 4, 5):
        words = leveled(step, level).description.lower()
        assert "estimate" in words or "guess" in words, level
        assert "5.1" in words, level
    assert step.label == "Ten times, tested: at most 3.96x on these estimates"


# --- the endpoint -----------------------------------------------------------------


def test_the_endpoint_serves_the_model_at_the_defaults():
    body = client.get("/api/resiliency").json()
    assert body["counts"]["modules"] == 72 and body["counts"]["portsPerOsa"] == 6
    res = body["result"]
    assert (round(res["pluggable"], 2), round(res["cpoFaceplate"], 2)) == (3.12, 0.79)
    assert round(res["engineFitForParity"], 1) == 5.1
    assert res["engineFitForTenX"] is None
    assert res["cpoLasers"] + res["cpoEls"] == pytest.approx(res["cpoFaceplate"], abs=1e-4)
    assert {r["id"] for r in body["rates"]} == set(ESTIMATES)
    sliders = [r["id"] for r in body["rates"] if r["slider"]]
    assert sliders == ["module_fit", "engine_fit", "osa_dark_hours", "wait_hours"]
    for r in body["rates"]:
        assert r["min"] <= r["value"] <= r["max"] and r["unit"], r["id"]
        assert "estimate" in r["basis"], r["id"]
    assert len(body["table"]) == 6
    assert "does not hold" in body["verdict"]
    assert "neither confirmed nor refuted" in body["verdict"]
    assert len(body["sources"]) == len(SOURCES_READ)


def test_the_verdict_reads_at_every_level():
    seen = {client.get(f"/api/resiliency?level={n}").json()["verdict"] for n in (1, 3, 5)}
    assert len(seen) == 3

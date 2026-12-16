"""An empty bay without its blank (TI-128): the shared fans draw through the
hole, every filled bay gets less air, and the fan bill rises at the cube of
the speed. ``MODEL.md`` section 7 derives the numbers asserted here."""

from __future__ import annotations

import pytest

from app.constants import CONSTANTS, value as C
from app.engine import simulate, slot_shares
from app.models import ChassisConfig, Scenario, SimEvent, SledConfig
from app.presets import EIGHT_COMPUTE, GUIDED_SCENARIOS, HOT_HALF, STEADY
from app.validation import validate

SCENARIO = next(g.scenario for g in GUIDED_SCENARIOS if g.id == "pulled-without-a-blank")
G = C("open_bay_conductance")


@pytest.fixture(scope="module")
def run():
    return simulate(SCENARIO)


def _bays(open_at: set[int], empty_at: set[int] = frozenset()) -> list[SledConfig]:
    return [
        SledConfig(kind="empty", blank=False) if i in open_at
        else SledConfig(kind="empty") if i in empty_at
        else SledConfig(kind="compute")
        for i in range(8)
    ]


def test_the_conductance_is_labelled_an_estimate():
    constant = CONSTANTS["open_bay_conductance"]
    assert constant.value == 2.5 and constant.estimated
    assert constant.source.startswith("estimate")


@pytest.mark.parametrize("open_count", range(9))
def test_shares_and_bypass_sum_to_one(open_count):
    sleds = _bays(set(range(open_count)))
    shares = slot_shares(sleds, G)
    bypass = sum(shares[:open_count])
    assert sum(shares[open_count:]) + bypass == pytest.approx(1.0)
    assert bypass == pytest.approx(open_count * G / (open_count * G + 8 - open_count))


def test_a_blanked_bay_takes_exactly_the_share_it_always_did():
    assert slot_shares(_bays(set(), {0, 5}), G) == [1 / 8] * 8
    assert slot_shares(_bays({3}), G)[0] == pytest.approx(1 / 9.5)


def test_fitted_blanks_and_zero_bypass_stay_off_the_wire():
    body = EIGHT_COMPUTE.model_dump(by_alias=True)
    assert all("blank" not in s for s in HOT_HALF.model_dump()["sleds"])
    assert all("blank" not in s for s in body["sleds"])
    assert SledConfig(kind="empty", blank=False).model_dump()["blank"] is False
    trace = simulate(Scenario(config=HOT_HALF, workload=STEADY, duration_s=30))[0]
    assert all("bypassPct" not in s.model_dump(by_alias=True) for s in trace)


def test_every_tick_reports_the_bypass_of_the_open_bay(run):
    for s in run[0]:
        assert s.bypass_pct == (26.3 if 300 <= s.t < 600 else 0.0), s.t
        assert ("bypass_pct" in s.model_dump()) == (s.bypass_pct > 0)


def test_less_load_costs_more_fan_power_until_the_blank_goes_in(run):
    trace = run[0]
    before = trace[299]
    # The fans are still catching up for the first few ticks; from there the
    # claim holds on every tick the bay is open.
    for s in trace[305:600]:
        assert sum(s.sled_power_w) < sum(before.sled_power_w)
        assert s.fan_power_w > before.fan_power_w, s.t
    assert trace[-1].fan_power_w == pytest.approx(before.fan_power_w, rel=0.01)
    assert not any(any(s.sled_throttling) for s in trace)


def test_the_settled_ratios_are_the_derived_ones(run):
    """Settled with the bay open against settled with every bay filled. The
    hottest sled sits at target both times, so the speed ratio is 9.5/8 and
    the power ratio its cube. Both speeds are off the floor and off 100 %,
    which is the only place the factor shows."""
    before, open_ = run[0][299], run[0][599]
    for s in (before, open_):
        assert C("fan_floor_pct") < s.fan_rpm_pct < 100
    assert open_.fan_rpm_pct / before.fan_rpm_pct == pytest.approx(9.5 / 8, rel=0.01)
    assert open_.fan_power_w / before.fan_power_w == pytest.approx((9.5 / 8) ** 3, rel=0.02)
    assert open_.sled_fan_need_pct[0] / before.sled_fan_need_pct[0] == pytest.approx(
        9.5 / 8, rel=0.002)


def test_the_fan_bill_still_sums_with_a_bay_open(run):
    for s in run[0]:
        assert sum(s.sled_fan_bill_w) == pytest.approx(s.fan_power_w, abs=0.1)
        if 300 <= s.t < 600:
            assert s.sled_fan_bill_w[3] == 0 and s.sled_power_w[3] == 0
            assert s.sled_temp_c[3] == s.inlet_c


def test_the_log_says_what_happened(run):
    assert [(e.t, e.severity) for e in run[1]] == [(300, "warning"), (600, "info")]
    assert "no blank" in run[1][0].message and "Blank fitted" in run[1][1].message


def test_insert_puts_the_pulled_sled_back():
    s = Scenario(
        config=EIGHT_COMPUTE, workload=STEADY, duration_s=60,
        events=[
            SimEvent(at_s=10, action="pull-sled", index=2),
            SimEvent(at_s=20, action="insert-sled", index=2),
            SimEvent(at_s=30, action="insert-sled", index=4),  # nothing was pulled
        ],
    )
    trace, log, _ = simulate(s)
    assert trace[15].sled_power_w[2] == 0 and trace[15].bypass_pct == 26.3
    assert trace[25].sled_power_w[2] == trace[5].sled_power_w[2] and trace[25].bypass_pct == 0
    assert trace[35].sled_power_w == trace[25].sled_power_w
    assert [e.t for e in log] == [10, 20]


def test_the_rule_warns_only_while_a_blank_is_missing():
    def rules(scenario):
        return {v.rule_id: v for v in validate(scenario)}

    assert "blanks" not in rules(Scenario(config=HOT_HALF))
    pulled = rules(SCENARIO)["blanks"]
    assert pulled.level == "warning" and "Bay(s) 4 " in pulled.message
    assert "must be populated with blanks" in pulled.source
    sleds = [SledConfig(kind="compute")] * 7 + [SledConfig(kind="empty", blank=False)]
    assert "Bay(s) 8 " in rules(Scenario(config=ChassisConfig(sleds=sleds)))["blanks"].message

"""The supply scenarios (TI-029): the sustained limit against a 1 ms peak."""

from __future__ import annotations

import hashlib
import json
import math
import re

import pytest
from fastapi.testclient import TestClient

import app.psu as psu_module
from app.anatomy import ANATOMY
from app.engine import CARD_TGP_W, CONNECTOR_LIMIT_W, simulate
from app.main import app as api
from app.psu import (
    ATX_ALLOWANCES,
    AVERAGE_SYSTEM_W,
    CARD_PEAK_W,
    PEAK_SYSTEM_W,
    PEAK_US,
    PSU_PHASE_ORDER,
    RIDE_ID,
    SIZED_TO_AVERAGE_W,
    TABLE_RATINGS_W,
    TRIP_ID,
    allowed_watts,
    atx_supply,
    older_supply,
    psu_table,
    simulate_psu,
    trips,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(api)
LAST = {RIDE_ID: "ride", TRIP_ID: "trip"}

# sha256 of the happy trace without its words, taken from the engine as it was
# before TI-029 (model_dump by alias, minus label and description).
HAPPY_NUMBERS = "936cea30a891e8683810adba11424531f10a3a625b620a69cda0a0eb497fbfab"


def test_the_default_trace_numbers_did_not_move():
    rows = [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k not in ("label", "description")}
        for s in simulate()
    ]
    text = json.dumps(rows, sort_keys=True)
    assert hashlib.sha256(text.encode()).hexdigest() == HAPPY_NUMBERS


@pytest.mark.parametrize("sid", [RIDE_ID, TRIP_ID])
def test_trace_invariants(sid):
    profile = TraceProfile(
        phases=[*PSU_PHASE_ORDER, LAST[sid]], anatomy=ANATOMY,
        region_fields=("failed_regions",), strict_clock=False,  # a 1 ms step
    )
    assert_trace_invariants(simulate_psu(sid), profile)
    assert_deterministic(lambda: simulate_psu(sid))


def test_the_module_is_pure():
    assert_engine_is_pure(psu_module)


def test_ride_and_trip_differ_only_in_the_supply():
    ride, trip = simulate_psu(RIDE_ID), simulate_psu(TRIP_ID)
    supply_fields = {"supply_id", "supply_allowed_watts"}
    assert len(ride) == len(trip)
    for a, b in zip(ride[:-1], trip[:-1]):
        assert a.model_dump(exclude=supply_fields) == b.model_dump(exclude=supply_fields)
    assert atx_supply().rated_w == older_supply().rated_w
    assert (ride[-1].phase, trip[-1].phase) == ("ride", "trip")


@pytest.mark.parametrize("rated", [450 + 50, *TABLE_RATINGS_W])
def test_a_compliant_supply_rides_inside_its_allowance_and_trips_outside(rated):
    supply = atx_supply(rated)
    for duration, multiple in ATX_ALLOWANCES:
        edge = round(rated * multiple)
        assert allowed_watts(supply, duration) == edge
        assert not trips(supply, edge, duration)
        assert trips(supply, edge + 1, duration)
    assert not trips(supply, rated, None)
    assert trips(supply, rated + 1, None)
    assert allowed_watts(supply, ATX_ALLOWANCES[-1][0] + 1) == rated


def test_the_one_second_average_stays_under_the_connector_limit():
    for sid in (RIDE_ID, TRIP_ID):
        (peak,) = [s for s in simulate_psu(sid) if s.phase == "peak"]
        base = simulate()[peak.step - 1].connector_watts
        mean = (base * (1_000_000 - PEAK_US) + peak.connector_watts * PEAK_US) / 1_000_000
        assert peak.connector_sustained_watts == round(mean) <= CONNECTOR_LIMIT_W
        assert peak.connector_watts > CONNECTOR_LIMIT_W
        assert peak.instant_watts_above_limit == peak.connector_watts - peak.active_limit_watts > 0
        assert peak.watts_drawn_above_sensed_limit == 0
        assert peak.card_watts == peak.slot_watts + peak.connector_watts
        assert peak.card_watts == (peak.gpu_watts + peak.memory_watts
                                   + peak.regulator_loss_watts + peak.rest_watts)
        # The guide's current limit for the 600 W connector: 55 A RMS over 1 s.
        assert peak.connector_rms_amps <= 55


def test_the_card_peak_is_inside_the_cards_own_excursion_limit():
    """Intel's Table 3-1: total card power, 100 us to 1 s."""
    assert CARD_PEAK_W / CARD_TGP_W <= 4 - 0.2171 * math.log(PEAK_US)


def test_the_trip_step_reports_nothing_drawn_and_no_limit():
    last = simulate_psu(TRIP_ID)[-1]
    for name, value in last.model_dump().items():
        if name.endswith("_watts") and name != "pin_rating_amps":
            assert value in (0, None), name
    assert last.active_limit_watts == 0 and last.sensed_limit_watts == 0
    assert last.sense_code == "unread" and not last.sense_pins_read
    assert last.supply_tripped and last.restart_needed
    assert last.active_regions == [] and last.failed_regions == ["psu"]


def test_the_ride_step_is_back_at_full_power():
    last = simulate_psu(RIDE_ID)[-1]
    assert last.card_watts == CARD_TGP_W and not last.supply_tripped
    assert last.active_limit_watts == CONNECTOR_LIMIT_W


def test_the_table():
    rows = {r.rated_watts: r for r in psu_table()}
    assert (AVERAGE_SYSTEM_W, PEAK_SYSTEM_W, SIZED_TO_AVERAGE_W) == (925, 1250, 950)
    assert rows[850].average_over_rating and rows[850].atx_trips and rows[850].older_trips
    assert not rows[950].atx_trips and rows[950].older_trips
    assert not rows[950].older_trips_on_long_peak  # 1,088 W against 1,235 W
    for rated in (1000, 1200, 1600):
        assert not rows[rated].atx_trips and not rows[rated].older_trips
    assert [r.rated_watts for r in rows.values() if r.fitted] == [SIZED_TO_AVERAGE_W]


def test_the_endpoints_serve_the_scenarios_with_their_fields():
    cited = {s.url for s in ANATOMY.sources}
    for sid in (RIDE_ID, TRIP_ID):
        for level in range(1, 6):
            body = client.get(f"/api/power?scenario={sid}&level={level}").json()
            assert body["scenario"]["id"] == sid and body["psuTable"] and body["psuNote"]
            assert body["trace"][-2]["connectorSustainedWatts"] == 563
            assert body["supply"]["ratedWatts"] == SIZED_TO_AVERAGE_W
        assert all(s["url"] in cited for s in body["scenario"]["sources"])
        for counter in body["viz"]["heroCounters"]:
            assert all(counter["field"] in s for s in body["trace"])


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def test_the_zero_is_always_claimed_as_a_sustained_figure():
    claim = re.compile(
        r"above the (sensed |stated )?limit|above the sensed|above = 0|above 0\b|"
        r"0 (W )?above|zero above|never (drew|carried) more|never left zero", re.I)
    urls = [f"/api/{n}" for n in ("anatomy", "catalog", "usecases", "tour", "scenarios")]
    urls += ["/api/power"] + [
        f"/api/power?scenario={s}" for s in ("half-seated-connector", RIDE_ID, TRIP_ID)]
    for url in urls:
        for level in range(1, 6):
            join = "&" if "?" in url else "?"
            body = client.get(f"{url}{join}level={level}").json()
            for text in _strings(body):
                if claim.search(text):
                    assert re.search(r"sustain|average", text, re.I), (url, level, text)

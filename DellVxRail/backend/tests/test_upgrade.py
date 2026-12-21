"""DCI-285: where a rolling upgrade's hours go."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import upgrade as up
from app.engine import simulate
from app.main import app
from app.models import UpgradeRequest
from twinkit.testing import assert_engine_is_pure

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "upgrade.json"


def minutes(seconds: float) -> float:
    return round(seconds / 60, 1)


def stage(turn, id_):
    return next(s for s in turn.stages if s.id == id_)


def test_the_model_is_pure():
    assert_engine_is_pure(up)


@pytest.mark.parametrize(
    "link, ram, rho, evacuate_min",
    [
        (10, 512, 0.50, 11.9),
        (10, 1024, 0.50, 23.9),
        (25, 512, 0.20, 3.0),
        (25, 1024, 0.20, 6.0),
        (100, 512, 0.05, 0.6),
        (100, 1024, 0.05, 1.3),
    ],
)
def test_the_specs_evacuation_table(link, ram, rho, evacuate_min):
    turn = up.host_turn(ram, link, 0.5)
    assert turn.used_gb == {512: 358.4, 1024: 716.8}[ram]
    assert turn.rho == rho
    assert minutes(stage(turn, "evacuate").seconds) == evacuate_min


@pytest.mark.parametrize(
    "link, ram, spec_host, spec_four, spec_share, host, four, share",
    [
        (25, 512, 20.8, 83.1, 72, 21.8, 87.1, 69),
        (100, 512, 18.4, 73.7, 81, 19.4, 77.7, 77),
        (25, 1024, 23.8, 95.1, 63, 24.8, 99.1, 61),
    ],
)
def test_the_specs_totals_and_the_ones_with_the_rejoin_minute_counted(
    link, ram, spec_host, spec_four, spec_share, host, four, share
):
    """The spec's totals leave out the 60 s the host is away before resync
    starts, though its 48 GB resync counts them. Both are pinned: the spec's,
    rebuilt by dropping the stage, and the twin's."""
    turn = up.host_turn(ram, link, 0.5)
    cluster = up.cluster_upgrade(4, turn)
    assert minutes(turn.total_s) == host
    assert minutes(cluster.total_s) == four
    assert round(cluster.reboot_share * 100) == share

    without = turn.total_s - stage(turn, "rejoin").seconds
    assert minutes(without) == spec_host
    assert minutes(4 * without) == spec_four
    assert round(100 * up.REBOOT_S / without) == spec_share


def test_the_default_turn_stage_by_stage():
    turn = up.host_turn(512, 25, 0.5)
    assert [(s.id, s.seconds) for s in turn.stages] == [
        ("evacuate", 179.2), ("reboot", 900.0), ("rejoin", 60.0), ("resync", 48.0), ("checks", 120.0),
    ]
    assert (turn.moved_gb, turn.away_s, turn.missed_gb, turn.total_s) == (448.0, 960.0, 48.0, 1307.2)
    assert sum(s.seconds for s in turn.stages) == pytest.approx(turn.total_s)
    assert sum(s.share for s in turn.stages) == pytest.approx(1, abs=1e-3)


def test_the_reboot_is_the_largest_stage_and_the_network_the_smaller_part():
    for link in (25, 100):
        for ram in up.RAMS[:3]:
            turn = up.host_turn(ram, link, 0.5)
            assert max(turn.stages, key=lambda s: s.seconds).id == "reboot"
            assert stage(turn, "evacuate").seconds < stage(turn, "reboot").seconds


def test_never_converges_at_rho_one():
    """1.0 GB/s dirtied on 10 GbE, which carries 1.0 GB/s."""
    turn = up.host_turn(512, 10, 1.0)
    assert turn.rho == 1.0 and not turn.converges
    assert turn.stages == [] and turn.total_s is None and turn.moved_gb is None
    cluster = up.cluster_upgrade(4, turn)
    assert cluster.total_s is None
    assert up.verdict_id(turn, cluster) == "never-converges"
    assert up.host_turn(512, 10, 0.99).converges


def test_ten_gigabit_quadruples_the_evacuation():
    ten = stage(up.host_turn(512, 10, 0.5), "evacuate").seconds
    twenty_five = stage(up.host_turn(512, 25, 0.5), "evacuate").seconds
    assert ten / twenty_five == pytest.approx(4.0)


def test_doubling_memory_doubles_the_evacuation_and_nothing_else():
    a, b = up.host_turn(512, 25, 0.5), up.host_turn(1024, 25, 0.5)
    assert stage(b, "evacuate").seconds == pytest.approx(2 * stage(a, "evacuate").seconds)
    for id_ in ("reboot", "rejoin", "resync", "checks"):
        assert stage(a, id_).seconds == stage(b, id_).seconds


def test_the_formula_is_the_sum_of_the_precopy_rounds():
    """Second route to the same number: play the rounds one at a time."""
    for link, dirty in ((10, 0.5), (25, 0.5), (25, 2.0), (100, 3.0)):
        rate = up.link_rate_gb_s(link)
        used, sent, pending = 358.4, 0.0, 358.4
        for _ in range(400):
            sent += pending
            pending = pending / rate * dirty  # dirtied while that round was sent
        assert sent == pytest.approx(up.moved_gb(used, dirty / rate), rel=1e-9)


def test_vmwares_worked_example():
    """24, 8, 3 and 1 GB: 36 GB to move 24, which is R / (1 - 1/3)."""
    assert sum(up.BLOG_ROUNDS_GB) == 36
    assert up.moved_gb(24, 8 / 24) == pytest.approx(36)


def test_the_question_100_gbe_does_not_halve_the_window():
    q = up.question()
    assert (minutes(q.from_s), minutes(q.to_s), minutes(q.saved_s)) == (87.1, 77.7, 9.4)
    assert round(q.saved_share * 100, 1) == 10.8
    assert q.choices[q.answer] == "It saves about a tenth"
    # The spec's own figure, on its totals without the rejoin minute: 11.3%.
    assert round(100 * q.saved_s / (q.from_s - 4 * up.REJOIN_S), 1) == 11.3


def test_the_repair_timer_and_memory_headroom():
    inside = up.host_turn(512, 25, 0.5, 45 * 60)
    past = up.host_turn(512, 25, 0.5, 60 * 60)
    assert inside.inside_repair_timer and not past.inside_repair_timer
    assert up.verdict_id(past, up.cluster_upgrade(4, past)) == "past-repair-timer"
    four = up.cluster_upgrade(4, inside)
    assert four.rest_memory_share == 0.9333 and four.rest_memory_fits
    three = up.cluster_upgrade(3, inside)
    assert three.rest_memory_share == 1.05 and not three.rest_memory_fits
    assert up.verdict_id(inside, three) == "memory-does-not-fit"


def test_every_input_says_what_it_rests_on():
    assert {i.basis for i in up.INPUTS} == {"estimate", "read from VMware"}
    assert [i.id for i in up.INPUTS if i.basis != "estimate"] == ["repair-timer"]


def test_the_route_and_its_levels():
    client = TestClient(app)
    got = client.get("/api/upgrade").json()
    assert got["request"] == {"hosts": 4, "ram": 512, "link": 25, "dirty": 0.5, "reboot": 15}
    assert got["turn"]["totalS"] == 1307.2 and got["cluster"]["totalS"] == 5228.8
    assert len(got["rows"]) == 6
    novice = client.get("/api/upgrade?level=1").json()
    for key in ("turn", "cluster", "rows"):
        assert novice[key] == got[key]
    assert novice["intro"] != got["intro"]
    assert novice["question"]["prompt"] != got["question"]["prompt"]
    stuck = client.get("/api/upgrade?link=10&dirty=1.0").json()
    assert stuck["turn"]["converges"] is False and stuck["turn"]["totalS"] is None
    assert client.get("/api/upgrade?hosts=2").status_code == 422


def test_the_first_run_trace_is_untouched():
    """Nothing here reaches the trace: no state carries an upgrade field."""
    dumped = simulate()[0].model_dump()
    assert not any("upgrade" in key for key in dumped)


def _fixture():
    response = up.upgrade(UpgradeRequest())
    cases = [(4, ram, link, dirty, 15) for link in up.LINKS for ram in up.RAMS for dirty in up.DIRTY_RATES]
    cases += [(4, 512, 25, 0.5, reboot) for reboot in up.REBOOTS]
    cases += [(hosts, 512, 25, 0.5, 15) for hosts in (3, 6, 16)]
    out = []
    for hosts, ram, link, dirty, reboot in cases:
        turn = up.host_turn(ram, link, dirty, reboot * 60)
        cluster = up.cluster_upgrade(hosts, turn)
        out.append({
            "hosts": hosts, "ram": ram, "link": link, "dirty": dirty, "reboot": reboot,
            "turn": turn.model_dump(by_alias=True),
            "cluster": cluster.model_dump(by_alias=True),
            "verdictId": up.verdict_id(turn, cluster),
        })
    return {
        "inputs": {i.id: i.value for i in response.inputs},
        "cases": out,
    }


def test_the_frontend_fixture_matches_the_model():
    """frontend/test/upgrade.test.ts runs the browser's copy of this
    arithmetic against the same cases."""
    assert json.loads(FIXTURE.read_text()) == _fixture()

"""One dead SuperNIC: degrade, spare or tray swap (DCI-344, app/nicfault.py).

The catalog item's figures are pinned beside the model's; every one is
recomputed here from the formulas, sharing no code with the module.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import nicfault
from app.anatomy import ANATOMY
from app.engine import GPUS, fabric_path, simulate
from app.main import app
from app.nicfault import (
    break_even_h,
    choices,
    degraded_slowdown,
    loss_rate,
    no_loss_ceiling,
    rerouted_paths,
    worked_rows,
)
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_the_module_is_pure():
    assert_engine_is_pure(nicfault)


def test_the_items_three_slowdowns():
    assert degraded_slowdown(0.25, False) == 1.25
    assert degraded_slowdown(0.3, True) == 1.0
    assert degraded_slowdown(0.4, True) == 0.8 / 0.6


# phi, loss with no overlap (%), break-even with a spare (h), tray swap (h):
# the item's table, to the digits it prints.
ITEM_TABLE = [
    (0.10, 9.1, 5.5, 49.5),
    (0.20, 16.7, 3.0, 27.0),
    (0.25, 20.0, 2.5, 22.5),
    (0.30, 23.1, 2.2, 19.5),
]


@pytest.mark.parametrize("phi,loss_pct,spare_h,tray_h", ITEM_TABLE)
def test_the_items_table_is_the_arithmetic(phi, loss_pct, spare_h, tray_h):
    # First principles: c + 2m against c + m with c + m = 1.
    s = (1 - phi) + 2 * phi
    lost = 1 - 1 / s
    assert round(100 * lost, 1) == loss_pct
    assert round(0.5 / lost, 1) == spare_h
    assert round(4.5 / lost, 1) == tray_h
    row = next(r for r in worked_rows() if r["phi"] == phi)
    assert row["loss_rate"] == pytest.approx(lost)
    assert row["break_even_spare_h"] == pytest.approx(0.5 / lost)
    assert row["break_even_tray_h"] == pytest.approx(4.5 / lost)


def test_full_overlap_loses_nothing_up_to_a_third():
    assert no_loss_ceiling(2.0) == pytest.approx(1 / 3)
    for phi in (0.0, 0.1, 0.2, 0.25, 0.3, 0.33):
        assert degraded_slowdown(phi, True) == 1.0
        answer = choices(phi, True, 1000.0, 0.5, 4.0, spare=True)
        assert answer["loss_rate"] == 0.0
        assert answer["best"] == "degrade"
        assert answer["break_even_spare_h"] is None
        assert answer["break_even_tray_h"] is None
    assert degraded_slowdown(0.34, True) > 1.0


def test_overlap_shortens_the_degraded_step_but_not_always_the_ratio():
    # The degraded step itself is never longer with overlap. The slowdown is
    # a ratio to a healthy step that overlap also shortened, so past
    # phi = sqrt(2) - 1 (2 phi / (1 - phi) = 1 + phi) the overlapped job
    # loses the larger fraction.
    for i in range(0, 90):
        phi = i / 100
        c, m = 1 - phi, phi
        assert max(c, 2 * m) <= c + 2 * m
        assert degraded_slowdown(phi, True) >= 1.0
    cross = 2 ** 0.5 - 1
    assert degraded_slowdown(cross, True) == pytest.approx(degraded_slowdown(cross, False))
    assert degraded_slowdown(0.40, True) < degraded_slowdown(0.40, False)
    assert degraded_slowdown(0.42, True) > degraded_slowdown(0.42, False)


def test_an_even_split_uses_the_engines_eight_sevenths():
    answer = choices(0.25, False, 12.0, 0.5, 4.0, spare=True, split="even")
    assert answer["shares_on_busiest_port"] == pytest.approx(8 / 7)
    assert answer["slowdown"] == pytest.approx(0.75 + 0.25 * 8 / 7)
    # With overlap, nothing is lost until 8m/7 passes c: phi = 7/15.
    assert no_loss_ceiling(8 / 7) == pytest.approx(7 / 15)


def test_the_cheapest_choice_changes_at_the_break_even_window():
    for spare, edge in ((True, 2.5), (False, 22.5)):
        before = choices(0.25, False, edge - 0.1, 0.5, 4.0, spare=spare)
        after = choices(0.25, False, edge + 0.1, 0.5, 4.0, spare=spare)
        assert before["best"] == "degrade"
        assert after["best"] == ("spare" if spare else "tray")


def test_without_a_spare_the_spare_row_is_not_on_offer():
    answer = choices(0.25, False, 100.0, 0.5, 4.0, spare=False)
    spare = next(c for c in answer["choices"] if c["id"] == "spare")
    assert spare["available"] is False
    assert answer["best"] == "tray"


def test_a_rebuild_that_costs_a_restart_makes_the_spare_always_win():
    # NCCL: the communicator is aborted and created again. If that takes a
    # restart from the checkpoint, degrading pays r and then the slowdown.
    for window in (0.0, 0.1, 5.0, 100.0):
        answer = choices(0.25, False, window, 0.5, 4.0, spare=True, abort_h=0.5)
        assert answer["break_even_spare_h"] == 0.0
        degrade = next(c for c in answer["choices"] if c["id"] == "degrade")
        assert degrade["cost_h"] >= 0.5
        assert answer["best"] in ("spare", "degrade")
        if window > 0:
            assert answer["best"] == "spare"
    # Against a tray swap the window is R / l = 4 / 0.2.
    assert choices(0.25, False, 1.0, 0.5, 4.0, False, abort_h=0.5)[
        "break_even_tray_h"
    ] == pytest.approx(20.0)


def test_break_even_edges():
    assert break_even_h(0.5, 0.0, 0.0) is None
    assert break_even_h(0.5, 0.5, 0.2) == 0.0
    assert break_even_h(4.5, 0.0, loss_rate(1.25)) == pytest.approx(22.5)


def test_bad_inputs_raise():
    with pytest.raises(ValueError):
        degraded_slowdown(1.0, False)
    with pytest.raises(ValueError):
        degraded_slowdown(0.2, False, 0.5)
    with pytest.raises(ValueError):
        rerouted_paths(ANATOMY, "g9")
    with pytest.raises(ValueError):
        choices(0.2, False, 1.0, 0.5, 4.0, True, split="odd")


def test_each_dead_gpu_leaves_through_a_different_gpus_port():
    takers = []
    for g in GPUS:
        r = rerouted_paths(ANATOMY, g)
        assert r["neighbour"] != g
        assert r["path"][0] == f"gpu-{g}"
        assert r["port"] == f"port-{r['neighbour']}"
        # The tail is the neighbour's own road, unchanged.
        own = fabric_path(ANATOMY, f"gpu-{r['neighbour']}")
        assert r["path"][-len(own):] == own
        assert f"supernic-{g}" not in r["path"] and f"port-{g}" not in r["path"]
        takers.append(r["neighbour"])
    assert len(set(takers)) == len(GPUS)


def test_the_reroute_agrees_with_the_port_down_scenario():
    rerouted = next(s for s in simulate("port-down") if s.phase == "rerouted")
    assert rerouted.detour_paths == [rerouted_paths(ANATOMY, "g5")["path"]]
    assert rerouted.cross_time_factor == 2.0


def test_get_serves_the_worked_table_and_eight_reroutes():
    body = client.get("/api/nic-fault").json()
    assert [r["phi"] for r in body["rows"]] == [0.1, 0.2, 0.25, 0.3]
    row = body["rows"][2]
    assert row["lossRate"] == 0.2
    assert row["breakEvenSpareH"] == 2.5
    assert row["breakEvenTrayH"] == 22.5
    assert len(body["reroutes"]) == 8
    assert body["defaults"] == {
        "phi": 0.25, "overlap": False, "split": "fixed", "windowH": 12.0,
        "restartH": 0.5, "trayH": 4.0, "abortH": 0.0, "spare": True,
    }
    assert body["notes"] and len(body["sources"]) == 2


def test_post_answers_the_readers_settings():
    body = client.post("/api/nic-fault", json={}).json()
    assert body["slowdown"] == 1.25
    assert body["best"] == "spare"
    assert [c["id"] for c in body["choices"]] == ["degrade", "spare", "tray"]
    assert [c["costH"] for c in body["choices"]] == [2.4, 0.5, 4.5]
    free = client.post("/api/nic-fault", json={"phi": 0.3, "overlap": True}).json()
    assert free["lossRate"] == 0.0 and free["best"] == "degrade"
    assert free["breakEvenTrayH"] is None
    assert client.post("/api/nic-fault", json={"phi": 1.5}).status_code == 422
    assert client.post("/api/nic-fault", json={"split": "odd"}).status_code == 422


def test_the_power_on_trace_is_untouched():
    # The read-out is its own route: the trace carries none of its keys.
    for state in client.get("/api/poweron").json()["trace"]:
        assert "lossRate" not in state and "slowdown" not in state

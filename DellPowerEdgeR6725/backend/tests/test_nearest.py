"""The nearest air orders (DCI-299, app/nearest.py).

Every move is a lookup in Dell's tables; these tests hold each one to
``verdict()``, pin the default order's list, and rebuild the ranking with a
second sort written here so the rule and its implementation can disagree.

The catalog spec's worked table is pinned beside the real answers where the
two differ (``SPEC_*`` below): the spec's own rule, applied to the tables,
does not give the spec's examples in three places.
"""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

import app.nearest as nearest_module
from app.main import app
from app.matrix import (
    AIR,
    AIR_RESTRICTED,
    ASHRAE_BY_ID,
    ASHRAE_IDS,
    CHASSIS_BY_ID,
    CHASSIS_IDS,
    CPU_BY_MODEL,
    CPUS,
    DLC_REQUIRED,
    FAN_TIERS,
    MATRIX,
    verdict,
)
from app.nearest import CHANGE_KINDS, DRIVE_TYPE, best_by_change, build_nearest, nearest
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
ALL_ORDERS = [(c.model, ch, a) for c in CPUS for ch in CHASSIS_IDS for a in ASHRAE_IDS]
DEFAULT = ("9755", "10x25", "A2")
NOTHING_KEPT: frozenset[str] = frozenset()


def ids(moves):
    return [(m.cpu_model, m.chassis_id, m.ashrae) for m in moves]


def test_the_module_is_pure():
    assert_engine_is_pure(nearest_module)


def test_the_tables_hold_432_matrix_orders_and_18_require_dlc():
    """The spec's counts: 18 x 8 x 3 orders with a matrix row (the two
    store-only processors add 48 that never have an air verdict), and 18 of
    the 144 A2 cells say Require DLC."""
    assert len(MATRIX) * len(CHASSIS_IDS) * len(ASHRAE_IDS) == 432
    assert len(ALL_ORDERS) == 480
    assert sum(verdict(c, ch, "A2").kind == DLC_REQUIRED for c in MATRIX for ch in CHASSIS_IDS) == 18


@pytest.mark.parametrize("order", ALL_ORDERS, ids=lambda o: "/".join(o))
def test_every_move_is_an_air_cell_of_the_tables(order):
    """The acceptance property, over every order and with nothing held fixed:
    each move's cell is exactly what ``verdict()`` says for that order, it is
    on air, and its deltas are differences of the tables' own counts."""
    cpu, chassis, ashrae = order
    for full in (False, True):
        for m in nearest(*order, keep=NOTHING_KEPT, limit=10, full_class=full):
            v = verdict(m.cpu_model, m.chassis_id, m.ashrae)
            assert v.kind in (AIR, AIR_RESTRICTED)
            assert (m.cell.kind, m.cell.fan, m.cell.max_inlet_c) == (v.kind, v.fan, v.max_inlet_c)
            assert m.inlet_cap_c == v.max_inlet_c
            if full:
                assert m.inlet_cap_c == ASHRAE_BY_ID[m.ashrae].max_c
            assert m.cores_delta == CPU_BY_MODEL[m.cpu_model].cores - CPU_BY_MODEL[cpu].cores
            assert m.bays_delta == CHASSIS_BY_ID[m.chassis_id].drives - CHASSIS_BY_ID[chassis].drives
            assert m.changes == [
                k for k, a, b in (("cpu", m.cpu_model, cpu), ("chassis", m.chassis_id, chassis), ("class", m.ashrae, ashrae))
                if a != b
            ]
            assert m.changes, "a move changes something"
            assert m.drive_type_changed == (DRIVE_TYPE[m.chassis_id] != DRIVE_TYPE[chassis])
            assert m.note.startswith("Table ")


def _independent_ranking(cpu, chassis, ashrae, keep, full):
    """The spec's five criteria, written again without app.nearest."""
    rows = []
    for (c, ch, a) in ALL_ORDERS:
        v = verdict(c, ch, a)
        if v.kind not in (AIR, AIR_RESTRICTED) or (c, ch, a) == (cpu, chassis, ashrae):
            continue
        if full and v.max_inlet_c != ASHRAE_BY_ID[a].max_c:
            continue
        changed = {"cpu": c != cpu, "chassis": ch != chassis, "class": a != ashrae}
        if any(changed[k] for k in keep):
            continue
        rows.append((
            sum(changed.values()),
            -(CPU_BY_MODEL[c].cores - CPU_BY_MODEL[cpu].cores),
            max(0, CHASSIS_BY_ID[chassis].drives - CHASSIS_BY_ID[ch].drives),
            max(0, ASHRAE_BY_ID[ashrae].max_c - v.max_inlet_c),
            FAN_TIERS.index(v.fan),
            CHASSIS_IDS.index(ch),
            [p.model for p in CPUS].index(c),
            ASHRAE_IDS.index(a),
            (c, ch, a),
        ))
    return [r[-1] for r in sorted(rows)]


@pytest.mark.parametrize(
    "order",
    [DEFAULT, ("9965", "20xe3s", "A2"), ("9355", "10x25", "A3"), ("9455", "no-bp", "A2"), ("9555", "4x35", "A2"), ("9015", "10x25", "A4")],
)
@pytest.mark.parametrize("keep", [NOTHING_KEPT, frozenset({"class"}), frozenset({"cpu", "class"}), frozenset({"chassis"})])
@pytest.mark.parametrize("full", [False, True])
def test_the_ranking_is_the_five_criteria_in_order(order, keep, full):
    got = ids(nearest(*order, keep=keep, limit=500, full_class=full, include_current=False))
    want = _independent_ranking(*order, keep, full)
    own = verdict(*order)
    satisfied = own.kind in (AIR, AIR_RESTRICTED) and (not full or own.max_inlet_c == ASHRAE_BY_ID[order[2]].max_c)
    assert got == ([] if satisfied else want)


def test_the_default_orders_nearest_moves():
    """9755 in 10 x 2.5-inch at A2, Require DLC. The first move keeps the
    chassis and gains 32 cores: the 9845, HPR Silver, room under 30 C."""
    moves = nearest(*DEFAULT)
    assert ids(moves) == [
        ("9845", "10x25", "A2"),
        ("9825", "10x25", "A2"),
        ("9745", "10x25", "A2"),
        ("9755", "16xe3s", "A2"),
        ("9755", "8x25-a", "A2"),
    ]
    first, second, third, fourth, fifth = moves
    assert (first.cpu_cores, first.cpu_tdp_watts, first.cores_delta) == (160, 390, 32)
    assert (first.cell.kind, first.cell.fan, first.inlet_cap_c) == (AIR_RESTRICTED, "HPR Silver", 30)
    assert first.changes == ["cpu"] and first.bays_delta == 0
    assert (second.cpu_cores, second.cores_delta) == (144, 16)
    assert (third.cpu_cores, third.cpu_tdp_watts, third.cores_delta, third.cell.fan, third.inlet_cap_c) == (128, 400, 0, "HPR Silver", 30)
    assert (fourth.bays_delta, fourth.drive_type_changed, fourth.cell.fan, fourth.inlet_cap_c) == (6, True, "HPR Platinum", 30)
    assert (fifth.bays_delta, fifth.drive_type_changed, fifth.cell.fan, fifth.inlet_cap_c) == (-2, False, "HPR Platinum", 30)


#: The spec's worked examples for the default order, kept beside the real
#: answers. Each is an air order the tables allow; three are not where the
#: spec's own ranking puts them.
SPEC_SECOND_MOVE = ("9745", "10x25", "A2")          # real second: the 144-core 9825
SPEC_FIRST_WITH_CPU_KEPT = ("9755", "8x25-a", "A2")  # real first: 16 x E3.S, no bay lost
SPEC_FULL_A2_BOTH_CHANGED = ("9845", "8x25-a", "A2")  # real: 9845 in 16 x E3.S


def test_where_the_specs_examples_differ_from_its_rule():
    moves = ids(nearest(*DEFAULT, limit=500))
    # The 9825 (144 cores, +16) sorts ahead of the 9745 (128, +0) on "cores".
    assert moves.index(SPEC_SECOND_MOVE) == 2 and moves[1] == ("9825", "10x25", "A2")
    # With the processor kept, 16 x E3.S loses no bay; 8 x 2.5-inch loses two.
    kept = ids(nearest(*DEFAULT, keep=frozenset({"cpu", "class"})))
    assert kept[0] == ("9755", "16xe3s", "A2") and kept[1] == SPEC_FIRST_WITH_CPU_KEPT
    # For the full 35 C with both changed, the same: 16 x E3.S before 8 x 2.5.
    full = ids(nearest(*DEFAULT, full_class=True, limit=500))
    both = [m for m in full if m[0] != "9755" and m[1] != "10x25"]
    assert both[0] == ("9845", "16xe3s", "A2")
    assert SPEC_FULL_A2_BOTH_CHANGED in both
    v = verdict(*SPEC_FULL_A2_BOTH_CHANGED)
    assert (v.kind, v.fan, v.max_inlet_c) == (AIR, "HPR Platinum", 35)
    # Staying on 2.5-inch drives, the spec's order is the first one.
    assert [m for m in both if DRIVE_TYPE[m[1]] == "2.5-inch"][0] == SPEC_FULL_A2_BOTH_CHANGED


def test_the_full_class_answers_for_the_default_order():
    """For the whole A2 range: in the same chassis only by giving up 96
    cores; with the chassis changed too, the 9845 on the HPR Platinum fan."""
    best = best_by_change(*DEFAULT, full_class=True)
    assert [(m.changes, m.cpu_model, m.chassis_id, m.cell.fan, m.inlet_cap_c, m.cores_delta) for m in best] == [
        (["cpu"], "9335", "10x25", "STD", 35, -96),
        (["cpu", "chassis"], "9845", "16xe3s", "HPR Platinum", 35, 32),
    ]
    same_chassis = nearest(*DEFAULT, keep=frozenset({"chassis", "class"}), full_class=True, limit=2)
    assert [(m.cpu_model, m.cpu_cores, m.cell.fan) for m in same_chassis] == [("9335", 32, "STD"), ("9355", 32, "HPR Silver")]
    # No chassis takes the 9755 itself to 35 C on air.
    assert not nearest(*DEFAULT, keep=frozenset({"cpu", "class"}), full_class=True)


def test_an_order_already_on_air_returns_moves_only_if_asked():
    assert nearest("9015", "10x25", "A2") == []
    asked = nearest("9015", "10x25", "A2", include_current=True)
    assert asked[0].changes == [] and ids(asked)[0] == ("9015", "10x25", "A2")
    assert len(asked) == 5 and all(m.changes for m in asked[1:])
    # A capped cell is on air, so no list; the full-class search still answers.
    assert nearest("9845", "10x25", "A2") == []
    full = best_by_change("9845", "10x25", "A2", full_class=True)
    assert [(m.changes, m.cpu_model, m.chassis_id) for m in full] == [
        (["chassis"], "9845", "16xe3s"), (["cpu"], "9335", "10x25"), (["cpu", "chassis"], "9825", "16xe3s"),
    ]
    assert best_by_change("9015", "10x25", "A2", full_class=True) == []


def test_the_class_changes_only_when_allowed():
    order = ("9355", "10x25", "A3")   # 280 W over Table 42's 195 W A3 limit
    assert all(m.ashrae == "A3" for m in nearest(*order, limit=500))
    freed = nearest(*order, keep=NOTHING_KEPT)
    assert ids(freed)[0] == ("9355", "10x25", "A2") and freed[0].changes == ["class"]


def test_keep_drops_every_move_that_changes_the_kept_thing():
    for keep in itertools.chain.from_iterable(itertools.combinations(CHANGE_KINDS, n) for n in range(4)):
        for m in nearest(*DEFAULT, keep=frozenset(keep), limit=500):
            assert not set(keep) & set(m.changes)
    assert nearest(*DEFAULT, keep=frozenset(CHANGE_KINDS)) == []
    with pytest.raises(ValueError):
        nearest(*DEFAULT, keep=frozenset({"fan"}))
    with pytest.raises(KeyError):
        nearest("9999", "10x25", "A2")


def test_a_move_carries_the_second_reading_where_dells_tables_disagree():
    """Six air cells of Table 37 are answered differently by the chassis's own
    air table; a move onto one says so (VERIFICATION.md)."""
    split = [
        (c.model, ch) for c in CPUS for ch in CHASSIS_IDS
        if verdict(c.model, ch, "A2").kind in (AIR, AIR_RESTRICTED) and verdict(c.model, ch, "A2").conflict
    ]
    assert len(split) == 6
    moves = nearest("9755", "20xe3s", "A2", keep=frozenset({"chassis", "class"}), limit=500)
    by_cpu = {m.cpu_model: m for m in moves}
    assert by_cpu["9355"].cell.conflict is not None
    assert by_cpu["9845"].cell.conflict is None


def test_the_endpoint_get_and_post_agree_and_default_to_the_default_order():
    got = client.get("/api/nearest")
    assert got.status_code == 200
    body = got.json()
    assert body == client.post("/api/nearest", json={}).json()
    assert body == client.get("/api/nearest?cpu=9755&chassis=10x25&ashrae=A2&keep=class").json()
    assert (body["cpu"], body["chassis"], body["ashrae"], body["keep"]) == ("9755", "10x25", "A2", ["class"])
    assert body["verdict"]["kind"] == "dlc-required" and body["classMaxInletC"] == 35
    assert [m["cpuModel"] for m in body["moves"]] == ["9845", "9825", "9745", "9755", "9755"]
    first = body["moves"][0]
    assert set(first) == {
        "cpuModel", "cpuCores", "cpuTdpWatts", "chassisId", "chassisLabel", "driveBays", "ashrae", "cell",
        "coresDelta", "baysDelta", "inletCapC", "changes", "driveTypeChanged", "note",
    }
    assert [(m["cpuModel"], m["chassisId"]) for m in body["fullClass"]] == [("9335", "10x25"), ("9845", "16xe3s")]
    assert body["explainTitle"] == "Why the bigger processor fits"


def test_the_endpoint_keep_and_refusals():
    kept = client.get("/api/nearest?keep=cpu,class").json()
    assert kept["keep"] == ["cpu", "class"] and kept["moves"][0]["chassisId"] == "16xe3s"
    assert kept == client.post("/api/nearest", json={"keep": ["cpu", "class"]}).json()
    assert client.get("/api/nearest?keep=").json()["keep"] == []
    assert client.get("/api/nearest?keep=fan").status_code == 422
    assert client.get("/api/nearest?cpu=9999").status_code == 404
    assert client.post("/api/nearest", json={"chassis": "24x25"}).status_code == 404
    air = client.get("/api/nearest?cpu=9015").json()
    assert air["moves"] == [] and air["fullClass"] == []


def test_the_explanation_is_leveled_and_claims_no_speed():
    texts = {lv: client.get(f"/api/nearest?level={lv}").json() for lv in (1, 2, 3, 4, 5)}
    for field in ("explain", "explainTitle", "ranking"):
        assert len({texts[lv][field] for lv in texts}) == 5
        assert len(texts[1][field]) > len(texts[5][field])
    for lv in texts:
        assert "faster" not in texts[lv]["explain"].replace("which processor is faster", "")
    # The moves themselves are the same at every level.
    assert all(texts[lv]["moves"] == texts[3]["moves"] for lv in texts)
    # The groups the explanation names are Table 37's.
    assert (CPU_BY_MODEL["9845"].group, CPU_BY_MODEL["9845"].ctdp, CPU_BY_MODEL["9845"].tdp_watts) == ("E", "320-400", 390)
    assert (CPU_BY_MODEL["9755"].group, CPU_BY_MODEL["9755"].ctdp, CPU_BY_MODEL["9755"].tdp_watts) == ("G", "450-500", 500)


def test_build_nearest_does_not_touch_the_default_trace():
    from app.engine import simulate

    before = [s.model_dump() for s in simulate()]
    build_nearest(*DEFAULT)
    assert [s.model_dump() for s in simulate()] == before

"""TI-105: what one gradient exchange costs, ring against pair-first."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import exchange as module
from app.builds import BUILDS
from app.engine import simulate
from app.exchange import (
    ALGORITHMS,
    BRIDGE_GB_PER_S,
    PCIE_LINKS,
    exchange,
    exchange_time,
)
from app.main import app
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure

S = 10e9
PCIE = PCIE_LINKS["dw350"][0]
FOUR = ("dw4", "dw4-bridge", "dw4-lowline")


def t(build_id: str, algorithm: str, size: float = S) -> float:
    return exchange_time(BUILDS[build_id], size, algorithm)


def test_link_rates():
    assert BRIDGE_GB_PER_S == 300
    assert PCIE == pytest.approx(63.0, abs=0.1)
    assert PCIE_LINKS["a2"][0] == pytest.approx(15.75, abs=0.01)


def test_four_cards_ring_time_is_the_same_with_and_without_the_bridge():
    assert t("dw4-bridge", "ring") == t("dw4", "ring")
    assert t("dw4", "ring") == pytest.approx(1.5 * 10 / PCIE)
    assert t("dw4", "ring") == pytest.approx(0.238, abs=0.001)


def test_pair_first_bridged_is_under_055_of_ring():
    assert t("dw4-bridge", "pair-first") == pytest.approx(10 / BRIDGE_GB_PER_S + 0.5 * 10 / PCIE)
    assert t("dw4-bridge", "pair-first") == pytest.approx(0.113, abs=0.001)
    assert t("dw4-bridge", "pair-first") < 0.55 * t("dw4-bridge", "ring")


def test_pair_first_without_a_bridge_gains_nothing():
    assert t("dw4", "pair-first") == pytest.approx(t("dw4", "ring"))


def test_for_two_cards_the_bridge_changes_ring_time_by_the_ratio_of_the_rates():
    assert t("dw2", "ring") / t("dw2-bridge", "ring") == pytest.approx(BRIDGE_GB_PER_S / PCIE)
    for build_id in ("dw2", "dw2-bridge"):
        assert t(build_id, "pair-first") == pytest.approx(t(build_id, "ring"))


def test_twelve_a2_have_only_the_ring():
    assert t("sw12", "ring") == pytest.approx(2 * 11 / 12 * 10 / PCIE_LINKS["a2"][0])
    assert [a.id for a in exchange("sw12").algorithms] == ["ring"]
    assert exchange("sw12").compare == []
    with pytest.raises(ValueError):
        t("sw12", "pair-first")


@pytest.mark.parametrize("build_id", list(BUILDS))
def test_doubling_the_size_doubles_every_time(build_id):
    one, two = exchange(build_id, 10), exchange(build_id, 20)
    for a, b in zip(one.algorithms, two.algorithms):
        assert b.seconds == pytest.approx(2 * a.seconds)
        for x, y in zip(a.hops, b.hops):
            assert y.seconds == pytest.approx(2 * x.seconds)
    for a, b in zip(one.compare, two.compare):
        assert b.seconds == pytest.approx(2 * a.seconds)


def test_the_ring_in_slot_order_and_its_slowest_hops():
    ring, pairs = exchange("dw4-bridge").algorithms
    assert [h.from_slot for h in ring.hops] == [31, 33, 36, 38]
    assert [h.link for h in ring.hops] == ["bridge", "pcie", "bridge", "pcie"]
    assert [h.slowest for h in ring.hops] == [False, True, False, True]
    assert [h.gb for h in ring.hops] == [15, 15, 15, 15]
    # Same four links, fewer bytes: most on the bridges.
    assert {(h.from_slot, h.to_slot) for h in pairs.hops} == {(h.from_slot, h.to_slot) for h in ring.hops}
    assert [(h.link, h.gb, h.slowest) for h in pairs.hops] == [
        ("bridge", 10, False), ("bridge", 10, False), ("pcie", 5, True), ("pcie", 5, True),
    ]


def test_two_cards_make_one_hop():
    for build_id, link, crosses in (("dw2", "pcie", True), ("dw2-bridge", "bridge", False)):
        (ring,) = exchange(build_id).algorithms
        (hop,) = ring.hops
        assert (hop.link, hop.crosses_sockets, hop.gb) == (link, crosses, 10)


def test_trace_is_untouched_and_the_module_is_pure():
    assert_engine_is_pure(module)
    step = [s for s in simulate("dw4") if s.label == "Cards exchange results"]
    assert len(step) == 1


def test_route():
    client = TestClient(app)
    body = client.get("/api/exchange", params={"build": "dw4-bridge", "gb": 20}).json()
    assert body["algorithms"][1]["seconds"] == pytest.approx(2 * t("dw4-bridge", "pair-first"))
    assert client.get("/api/exchange").json()["buildId"] == "dw4"
    assert client.get("/api/exchange", params={"build": "nope"}).status_code == 404
    assert client.get("/api/exchange", params={"gb": 0}).status_code == 422
    texts = {client.get("/api/exchange", params={"level": n}).json()["explain"] for n in (1, 3, 5)}
    assert len(texts) == 3


def test_use_case_lines_quote_the_model():
    values = {u.id: [s.value for s in u.outcomes] for u in USE_CASES}
    assert "0.11 s pair-first, 0.24 s ring" in values["finetune"]
    assert "0.03 s bridged, 0.16 s without" in values["pair"]
    assert set(ALGORITHMS) == {"ring", "pair-first"}

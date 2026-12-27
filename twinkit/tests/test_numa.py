"""twinkit.numa (DCI-220): every figure the three placement twins state,
reproduced from the shared model, plus the rules behind them. The twins' own
traces are held byte-identical by their golden stores."""

from __future__ import annotations

from fractions import Fraction as F

import pytest

from twinkit import numa

#: The R960: 8 channels x 4400 MT/s x 8 bytes, 40 GB/s a socket pair, 1.7 x.
R960_PEAK, R960_LINK, R960_RATIO = F(2816, 10), 40, F(17, 10)


def tiers(near, far, far_name="far"):
    return {numa.NEAR: numa.Tier("near", near), numa.FAR: numa.Tier(far_name, far)}


@pytest.mark.parametrize(
    "shares, latency, gbs, limiter",
    [
        (numa.interleaved_shares(4), F(1525, 1000), F(160), "interconnect"),
        (
            numa.first_touch_shares(4, F(1, 10), shared_rule=numa.ALL_REMOTE),
            F(107, 100),
            F(2816, 10),
            "channels",
        ),
    ],
    ids=["interleaved", "numa-aware"],
)
def test_the_r960_figures(shares, latency, gbs, limiter):
    assert numa.mean_cost(shares, tiers(1, R960_RATIO)) == latency
    assert numa.bandwidth(R960_PEAK, R960_LINK, 3, shares[numa.FAR]) == (gbs, limiter)


def test_the_r960_limiter_flips_at_42_6_percent_remote():
    flip = numa.flip_remote_share(R960_PEAK, R960_LINK, 3)
    assert flip == F(120) / F(2816, 10)
    assert round(float(flip), 3) == 0.426
    assert numa.bandwidth(R960_PEAK, R960_LINK, 3, flip)[1] == "channels"
    assert numa.bandwidth(R960_PEAK, R960_LINK, 3, flip + F(1, 10_000))[1] == "interconnect"


def test_the_r960_links_are_full_then_nearly_idle():
    assert numa.path_utilisation(160, F(3, 4), 3, R960_LINK) == 1
    assert round(float(numa.path_utilisation(R960_PEAK, F(1, 10), 3, R960_LINK)), 3) == 0.235
    assert numa.path_utilisation(R960_PEAK, F(1, 10), 2, R960_LINK) == F(352, 1000)


def test_nothing_crosses_with_one_node_or_no_remote_share():
    assert numa.first_touch_shares(1, F(7, 10), migrated=1)[numa.FAR] == 0
    assert numa.interleaved_shares(1)[numa.FAR] == 0
    assert numa.link_ceiling(R960_LINK, 0, F(1, 2)) is None
    assert numa.link_ceiling(R960_LINK, 3, 0) is None
    assert numa.bandwidth(R960_PEAK, R960_LINK, 0, 0) == (R960_PEAK, "channels")


@pytest.mark.parametrize(
    "nodes, migrated, far",
    [
        # The R9810 itself, and its two-socket counterfactual: 35 % and 41 %
        # after one thread in five has moved.
        (1, 0, F(0)),
        (1, F(1, 5), F(0)),
        (2, 0, F(35, 100)),
        (2, F(1, 5), F(41, 100)),
        # DCI-219, four sub-NUMA domains.
        (4, 0, F(525, 1000)),
        (4, F(1, 5), F(585, 1000)),
    ],
)
def test_the_r9810_crossing_shares(nodes, migrated, far):
    assert numa.first_touch_shares(nodes, F(7, 10), migrated)[numa.FAR] == far


@pytest.mark.parametrize("cxl_share, ns", [(1 / 6, 133), (0.025, 105)])
def test_the_r7725_tiered_means(cxl_share, ns):
    got = numa.mean_cost(
        {numa.NEAR: 1 - cxl_share, "cxl": cxl_share},
        {numa.NEAR: numa.Tier("near", 100), "cxl": numa.Tier("cxl", 300)},
    )
    assert round(got) == ns


def test_the_r7725_two_socket_what_if():
    """Not what the twin says: the three figures of the open question, if its
    DIMM tier were split by socket with the R960's interleave rule and ratio."""
    dimm = numa.mean_cost(numa.interleaved_shares(2), tiers(100, 100 * R960_RATIO))
    assert dimm == 135
    for share, ns in ((F(1, 6), F(1625, 10)), (F(1, 40), F(1391, 10))):
        got = numa.mean_cost(
            {numa.NEAR: 1 - share, "cxl": share},
            {numa.NEAR: numa.Tier("near", dimm), "cxl": numa.Tier("cxl", 300)},
        )
        assert round(float(got), 1) == float(ns)


def test_shares_must_be_a_whole():
    with pytest.raises(ValueError):
        numa.mean_cost({numa.NEAR: F(1, 2)}, tiers(1, 2))
    with pytest.raises(ValueError):
        numa.mean_cost({numa.NEAR: F(3, 2), numa.FAR: F(-1, 2)}, tiers(1, 2))
    with pytest.raises(ValueError):
        numa.first_touch_shares(2, 0, shared_rule="half")
    with pytest.raises(ValueError):
        numa.interleaved_shares(0)

"""Slot to processor wiring, and the pair counts that follow from it."""

import pytest

from app.anatomy import ANATOMY_FULL, POPULATION_LIST, WIRING
from app.engine import POPULATIONS
from app.topology import (
    BRIDGED_FOUR,
    JOB_SIZES,
    dell_order,
    pair_counts,
    place_job,
    processor_of,
)


def test_dells_slot_table():
    assert [processor_of(n) for n in range(21, 37)] == [0] * 8 + [1] * 8
    assert [processor_of(n) for n in (1, 2, 3, 4)] == [1] * 4
    assert [processor_of(n) for n in (6, 7, 8, 9, 5, 41)] == [0] * 6
    with pytest.raises(ValueError):
        processor_of(10)


def test_full_cages():
    assert pair_counts(POPULATIONS["dw"].slots) == (12, 16)
    assert pair_counts(POPULATIONS["sw"].slots) == (56, 64)


def test_four_bridged_cards_stay_on_one_processor():
    assert BRIDGED_FOUR == (21, 23, 25, 27)
    assert pair_counts(BRIDGED_FOUR) == (6, 0)


def test_a_slot_cannot_hold_two_cards():
    with pytest.raises(ValueError):
        pair_counts((21, 21))


@pytest.mark.parametrize("pop,limit", [("dw", 4), ("sw", 8)])
def test_a_job_that_fits_one_processor_is_never_split(pop, limit):
    for cards in range(limit + 1):
        assert pair_counts(place_job(pop, cards))[1] == 0
    assert pair_counts(place_job(pop, limit + 1))[1] > 0


def test_dells_install_order_can_split_a_small_build():
    """The buyer's trap: a part-filled cage follows Dell's order, not ours."""
    assert dell_order("dw", 2) == (27, 29)
    assert pair_counts(dell_order("dw", 2)) == (0, 1)
    assert pair_counts(dell_order("dw", 4)) == (2, 4)
    assert pair_counts(dell_order("dw", 8)) == (12, 16)
    assert pair_counts(dell_order("sw", 2)) == (1, 0)
    assert pair_counts(dell_order("sw", 4)) == (6, 0)
    assert pair_counts(dell_order("sw", 8)) == (12, 16)


def test_the_map_carries_the_wiring():
    by_id = {r.id: r.processor for r in ANATOMY_FULL.regions}
    assert {i for i, p in by_id.items() if p == 0} == {
        "cpu-0", "pcie-6-9", "ocp", "boss-n1", *[f"slot-{n}" for n in range(21, 29)],
    }
    assert {i for i, p in by_id.items() if p == 1} == {
        "cpu-1", "pcie-1-4", *[f"slot-{n}" for n in range(29, 37)],
    }
    for pop in POPULATION_LIST:
        for region in pop.regions:
            assert region.processor == processor_of(int(region.id.split("-")[1]))


def test_served_counts_are_the_modules():
    served = {p.population: p for p in WIRING.populations}
    assert set(served) == set(POPULATIONS)
    for pop, wiring in served.items():
        assert (wiring.same_pairs, wiring.cross_pairs) == pair_counts(POPULATIONS[pop].slots)
        assert tuple(j.cards for j in wiring.jobs) == JOB_SIZES
        for job in wiring.jobs:
            assert tuple(job.slots) == place_job(pop, job.cards)
            assert (job.same_pairs, job.cross_pairs) == pair_counts(job.slots)
            assert tuple(job.dell_slots) == dell_order(pop, job.cards)
            assert (job.dell_same_pairs, job.dell_cross_pairs) == pair_counts(job.dell_slots)


def test_the_caption_claims_attachment_only():
    text = WIRING.caption
    assert "attached to different processors" in text
    for word in ("GB/s", "GT/s", "bandwidth"):
        assert word not in text + WIRING.unknown

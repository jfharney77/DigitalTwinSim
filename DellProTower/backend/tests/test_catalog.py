"""Catalog and use-case integrity, and their agreement with the arithmetic."""

from __future__ import annotations

from app import budget as b
from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import BUILDS, USE_CASES

BY_CAT = {c.id: {o.id: o for o in c.options} for c in CATALOG}


def test_ids_unique_and_regions_real():
    ids = [o.id for c in CATALOG for o in c.options]
    assert len(ids) == len(set(ids))
    regions = {r.id for r in ANATOMY.regions}
    for c in CATALOG:
        assert c.options and c.blurb and c.limits
        assert set(c.region_ids) <= regions, c.id
        assert all(o.summary and o.details for o in c.options)


def test_the_parts_are_the_budgets():
    for cat, parts in (("graphics", b.CARDS), ("processor", b.CPUS), ("power-supply", b.SUPPLIES)):
        assert set(BY_CAT[cat]) == set(parts)
        for pid, part in parts.items():
            assert BY_CAT[cat][pid].name == part.name


def test_no_card_wattage_is_put_in_dells_mouth():
    for card_id, option in BY_CAT["graphics"].items():
        if card_id == "integrated":
            continue
        text = option.summary + " " + option.details
        assert "maker's figure" in text or "estimate" in text, card_id
        assert "Dell's figure" not in text, card_id
    assert "fits only on the 360 W supply" in BY_CAT["graphics"]["rtx-5060"].summary
    assert "not on the US configurator" in BY_CAT["graphics"]["rtx-5060"].details


def test_use_case_builds_are_real_and_accepted():
    assert set(BUILDS) == {u.id for u in USE_CASES}
    for u in USE_CASES:
        assert len(u.narrative) >= 2
        for item in u.config:
            assert item.option_id in BY_CAT[item.category_id] and item.qty >= 1 and item.rationale
        assert b.fits(*BUILDS[u.id])
        # Every use case sells only what Dell's US configurator listed.
        assert b.CARDS[BUILDS[u.id][1]].on_configurator


def test_no_unrendered_markdown():
    import json
    import re

    from app.engine import simulate

    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    for payload in [ANATOMY, *CATALOG, *USE_CASES, *simulate()]:
        assert not emphasis.search(json.dumps(payload.model_dump(by_alias=True)))

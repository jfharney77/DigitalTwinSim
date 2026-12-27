"""Catalog and use cases: ids unique, regions real, configs resolve, and
every use case's outcome is the engine's own."""

from __future__ import annotations

import json
import re

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import judge, simulate
from app.usecases import BUILDS, USE_CASES


def test_ids_unique_and_regions_real():
    cats = [c.id for c in CATALOG]
    opts = [o.id for c in CATALOG for o in c.options]
    assert len(cats) == len(set(cats)) and len(opts) == len(set(opts))
    regions = {r.id for r in ANATOMY.regions}
    for c in CATALOG:
        assert set(c.region_ids) <= regions, c.id
        assert c.options and c.blurb and c.limits
        assert all(o.summary and o.details for o in c.options)


def test_use_case_configs_resolve():
    by = {c.id: {o.id for o in c.options} for c in CATALOG}
    for uc in USE_CASES:
        assert len(uc.narrative) >= 2 and uc.config
        for item in uc.config:
            assert item.option_id in by[item.category_id], (uc.id, item.option_id)
            assert item.qty >= 1 and item.rationale


def test_the_three_guided_scenarios_end_where_the_spec_says():
    """Full of disks at 35 °C: allowed, a disk sets the fans. Same box at
    45 °C: refused (A4 bars 185 W). Add a GPU: configuration 3 at 30 °C."""
    full = judge(BUILDS["full-of-disks"])
    assert not full.refused and full.sets_fans == "rear-disk"
    hot = judge(BUILDS["same-box-hot-room"])
    assert hot.refused and "185 W" in hot.reason
    gpu = judge(BUILDS["add-a-gpu"])
    assert not gpu.refused and gpu.ceiling_c == 30 and gpu.ceiling_part == "NVIDIA A2 GPU"


def test_served_prose_has_no_unrendered_markdown():
    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    for payload in [ANATOMY, *CATALOG, *USE_CASES, *simulate()]:
        text = json.dumps(payload.model_dump(by_alias=True))
        assert not emphasis.search(text)

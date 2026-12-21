"""Catalog and use cases: ids resolve, and the quoted figures are the engine's."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.engine import judge
from app.models import BoardRequest
from app.product import CPU_BY_ID, MODULE_BY_GB
from app.usecases import BUILDS, USE_CASES

REGION_IDS = {r.id for r in ANATOMY.regions}
BY_ID = {c.id: c for c in CATALOG}
OPTIONS = {(c.id, o.id) for c in CATALOG for o in c.options}


def test_catalog_regions_exist():
    for c in CATALOG:
        assert set(c.region_ids) <= REGION_IDS, c.id


def test_memory_options_quote_the_engines_capacity():
    for o in BY_ID["memory"].options:
        assert int(o.id) in MODULE_BY_GB
        assert f"{12 * int(o.id):,} GB with twelve" in o.summary


def test_processor_options_quote_the_products_cores_watts_and_share():
    for o in BY_ID["processor"].options:
        c = CPU_BY_ID[o.id]
        assert o.summary.startswith(f"{c.cores} cores, {c.watts} W.")
        assert f"{judge(BoardRequest(cpu=o.id)).per_core_gbs:g} GB/s" in o.details


def test_use_cases_resolve_and_match_their_builds():
    for uc in USE_CASES:
        assert uc.build == BUILDS[uc.id]
        for item in uc.config:
            assert (item.category_id, item.option_id) in OPTIONS, (uc.id, item.option_id)
        mem = next(i for i in uc.config if i.category_id == "memory")
        cpu = next(i for i in uc.config if i.category_id == "processor")
        assert (mem.qty, int(mem.option_id), cpu.option_id) == (uc.build.dimms, uc.build.dimm_gb, uc.build.cpu)
        assert any(f"{judge(uc.build).ceiling_gbs:g} GB/s" in o.value for o in uc.outcomes)

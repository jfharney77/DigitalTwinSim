"""Integrity checks for the catalog and use cases: ids unique, region
references real, and every use-case config line resolves to a real option."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES


def test_category_ids_unique():
    ids = [c.id for c in CATALOG]
    assert len(ids) == len(set(ids))
    assert 8 <= len(ids) <= 11


def test_option_ids_unique_across_catalog():
    ids = [o.id for c in CATALOG for o in c.options]
    assert len(ids) == len(set(ids))


def test_region_ids_are_real_anatomy_regions():
    region_ids = {r.id for r in ANATOMY.regions}
    for cat in CATALOG:
        assert cat.region_ids, cat.id
        for rid in cat.region_ids:
            assert rid in region_ids, f"{cat.id}: unknown region {rid!r}"


def test_no_category_lives_on_the_tree():
    """Nothing in the product is a directory tree, so nothing in the
    catalog lights the block that stands for one."""
    for cat in CATALOG:
        assert "tree" not in cat.region_ids, cat.id


def test_categories_have_content():
    for cat in CATALOG:
        assert cat.options, f"{cat.id} has no options"
        assert cat.blurb and cat.limits
        for opt in cat.options:
            assert opt.summary and opt.details


def test_use_case_configs_reference_real_options():
    by_category = {c.id: {o.id for o in c.options} for c in CATALOG}
    for uc in USE_CASES:
        for item in uc.config:
            assert item.category_id in by_category, (
                f"{uc.id}: unknown category {item.category_id!r}"
            )
            assert item.option_id in by_category[item.category_id], (
                f"{uc.id}: option {item.option_id!r} not in {item.category_id!r}"
            )


def test_use_case_quantities_positive():
    for uc in USE_CASES:
        assert all(item.qty >= 1 for item in uc.config)


def test_use_cases_have_narrative_and_rationale():
    ids = [uc.id for uc in USE_CASES]
    # Four since DCI-124 added the rebalance card, five since TI-130's delete.
    assert len(ids) == len(set(ids)) == 5
    for uc in USE_CASES:
        assert len(uc.narrative) >= 2, f"{uc.id}: needs >=2 narrative paragraphs"
        assert uc.config, f"{uc.id}: empty config"
        assert all(item.rationale for item in uc.config)


def test_use_cases_say_they_are_representative():
    for uc in USE_CASES:
        assert "Representative, not a named customer" in " ".join(uc.summary.split()), uc.id


def test_served_prose_has_no_unrendered_markdown():
    """The UI renders these strings as plain text, so `*word*` emphasis
    would show up as literal asterisks."""
    import json
    import re

    from app.engine import simulate

    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate()]
    for payload in payloads:
        text = json.dumps(payload.model_dump(by_alias=True))
        assert not emphasis.search(text), emphasis.search(text).group(0)


def test_the_copy_points_at_the_related_twins():
    """This twin completes or argues with these; the copy names them by
    directory."""
    import json

    blob = json.dumps([ANATOMY.model_dump(), *[c.model_dump() for c in CATALOG],
                       *[u.model_dump() for u in USE_CASES]])
    for twin in ("DellPowerScale ", "DellPowerFlex", "DellExascale",
                 "DellDataLakehouse", "DellPowerScaleMetadataIQ",
                 "PhysicsStorage", "DellPowerProtect", "DellAIDataPlatform"):
        assert twin in blob, twin


def test_the_trade_is_never_sold_as_free():
    by_id = {o.id: o for c in CATALOG for o in c.options}
    assert "copy" in by_id["no-rename"].details and "delete" in by_id["no-rename"].details
    assert "cannot be fetched" in by_id["list-pages"].details
    assert "Dell's figures" in by_id["listing-speedups"].details
    assert "illustrative" in by_id["listing-speedups"].details
    assert "cannot be searched" in by_id["metadata-search"].details


def test_unconfirmed_claims_are_labelled():
    by_id = {o.id: o for c in CATALOG for o in c.options}
    assert "not confirmed" in by_id["s3-vector"].summary
    assert "no source found" in by_id["s3-vector"].details
    assert "not confirmed" in by_id["nvidia-validation"].name.lower()
    assert "Dell claims" in by_id["s3-rdma"].details
    assert "Dell claims" in by_id["appliance-x7700"].details

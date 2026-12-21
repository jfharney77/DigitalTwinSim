"""Integrity checks for the catalog and use cases: ids unique, region
references real, and every use-case config line resolves to a real option."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.catalog import CATALOG
from app.usecases import USE_CASES


def test_category_ids_unique():
    ids = [c.id for c in CATALOG]
    assert len(ids) == len(set(ids))


def test_option_ids_unique_across_catalog():
    ids = [o.id for c in CATALOG for o in c.options]
    assert len(ids) == len(set(ids))


def test_region_ids_are_real_anatomy_regions():
    region_ids = {r.id for r in ANATOMY.regions}
    for cat in CATALOG:
        for rid in cat.region_ids:
            assert rid in region_ids, f"{cat.id}: unknown region {rid!r}"


def test_every_region_belongs_to_a_category():
    covered = {rid for cat in CATALOG for rid in cat.region_ids}
    assert covered == {r.id for r in ANATOMY.regions}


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
    assert len(ids) == len(set(ids))
    for uc in USE_CASES:
        assert len(uc.narrative) >= 2, f"{uc.id}: needs >=2 narrative paragraphs"
        assert uc.config, f"{uc.id}: empty config"
        assert all(item.rationale for item in uc.config)


def test_served_prose_has_no_unrendered_markdown():
    """The UI renders these strings as plain text, so `*word*` emphasis
    would show up as literal asterisks (it did, on the use-case page)."""
    import json
    import re

    from app.engine import simulate

    emphasis = re.compile(r"(?<![\w*])\*[A-Za-z][^*\n]*\*(?![\w*])")
    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate()]
    for payload in payloads:
        text = json.dumps(payload.model_dump(by_alias=True))
        assert not emphasis.search(text), emphasis.search(text).group(0)


def test_new_copy_has_no_em_dashes():
    import json

    from app.anatomy import FEED_INTRO
    from app.engine import simulate
    from app.leveling import registry
    from app.tour import TOUR_RESPONSE

    payloads = [ANATOMY, *CATALOG, *USE_CASES, *simulate(), TOUR_RESPONSE]
    text = json.dumps([p.model_dump() for p in payloads], ensure_ascii=False) + FEED_INTRO
    text += "".join(v for variants in registry().values() for v in variants.values())
    assert "—" not in text


def test_the_feed_endpoint_serves_the_trace_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/feed").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    assert (len(base["supplies"]), len(base["builds"]), len(base["matrix"]), len(base["processors"])) == (5, 2, 20, 10)
    assert base["notes"]
    one = client.get("/api/feed?level=1").json()
    five = client.get("/api/feed?level=5").json()
    assert all(a["description"] != b["description"] for a, b in zip(one["trace"], five["trace"]))
    assert [s["label"] for s in one["trace"]] == [s["label"] for s in five["trace"]]
    for level in (1, 2, 4, 5):
        other = client.get(f"/api/feed?level={level}").json()
        for key in ("arithmetic", "supplies", "builds", "matrix", "processors"):
            assert other[key] == base[key], (level, key)
    assert client.get("/api/feed?level=9").status_code == 422


def _build_of(uc):
    cpu = next(i.option_id for i in uc.config if i.category_id == "processors")
    return {"cpu-8490h": "full", "cpu-6418h": "light"}[cpu]


def test_every_use_case_is_one_of_the_twins_builds_on_a_feed_that_works():
    """The build sheet's quantities are the modelled build's, and its supply
    and feed together are 1+1."""
    from app.build import BUILDS, dc_watts
    from app.supplies import redundant

    for uc in USE_CASES:
        qty = {i.option_id: i.qty for i in uc.config}
        build = BUILDS[_build_of(uc)]
        assert qty["dimm-64"] == build.part("dimm").qty
        assert qty["nvme"] == build.part("drive").qty
        assert qty["pcie-card"] == build.part("card").qty
        supply = next(o for o in qty if o.startswith("psu-"))
        feed = next(o for o in qty if o.startswith("feed-"))
        assert qty[supply] == qty[feed] == 2
        assert redundant(dc_watts(build), supply[4:], feed[5:]).redundant, uc.id


def test_the_catalog_quotes_the_verdicts_the_engine_gives():
    from app.engine import matrix

    gap = {(r.build, r.supply_id, r.line): r.headroom_watts for r in matrix()}
    text = {o.id: o.details for c in CATALOG for o in c.options}
    assert f"{gap['light', '1400', 'high']} W spare" in text["psu-1400"]
    assert f"{-gap['light', '1400', 'low']} W " in text["psu-1400"]
    assert f"{-gap['full', '1800', 'high']} W short" in text["psu-1800"]
    assert f"{gap['full', '2400', 'high']} W spare" in text["psu-2400"]
    assert f"{-gap['full', '2400', 'low']} W " in text["psu-2400"]
    assert f"{gap['full', '2800', 'high']} W spare" in text["psu-2800"]


def test_nothing_of_the_four_supply_sibling_is_left_in_the_copy():
    """This twin was scaffolded from the R960's."""
    import json
    import re

    from app.leveling import registry

    text = json.dumps([p.model_dump() for p in [ANATOMY, *CATALOG, *USE_CASES]])
    text += "".join(v for variants in registry().values() for v in variants.values())
    assert not re.search(r"NUMA|interleav|1\.525|socket link|placement trace|12 TB", text)
    assert "quoted, not re-read" not in text

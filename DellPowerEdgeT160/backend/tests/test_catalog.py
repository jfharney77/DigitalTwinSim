"""Integrity checks for the T160 catalog and use cases: ids unique, region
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


def test_the_office_endpoint_serves_the_trace_and_tables_at_every_level():
    from fastapi.testclient import TestClient

    from app.engine import BUILDS, CONSTANTS, simulate
    from app.main import app as api

    client = TestClient(api)
    base = client.get("/api/office").json()
    assert len(base["trace"]) == len(simulate())
    assert base["introTitle"] and base["intro"]
    assert {"exposedSinglePoints", "exposed", "exposedOneDrive", "downtimeHours",
            "unplannedDowntimeHours", "plannedDowntimeHours", "wallWatts",
            "conversionLossWatts", "loadPercent", "efficiencyPercent",
            "efficiencyPublished", "kwhPerYear", "ambientHeadroomC", "inSpec",
            "serverState", "arrayState", "elapsedDays"} <= set(base["trace"][0])
    assert base["build"]["id"] == "as-traced"
    assert [r["id"] for r in base["builds"]] == [b.id for b in BUILDS]
    assert [r["id"] for r in base["supplies"]] == ["300W", "500W"]
    assert [r["ambientClass"] for r in base["ambient"]] == ["A2", "A3", "A4"]
    assert len(base["constants"]) == len(CONSTANTS)
    assert {"psuFaultHours", "driveFaultHours", "closetInSpec", "yearKwh"} <= set(base["builds"][0])
    assert {"target20Percent", "idleWallWatts", "yearKwhIsBestCase"} <= set(base["supplies"][0])
    one = client.get("/api/office?level=1").json()
    five = client.get("/api/office?level=5").json()
    assert one["trace"][7]["description"] != five["trace"][7]["description"]
    assert one["builds"] == five["builds"]            # numbers do not change with the level
    assert client.get("/api/office?level=9").status_code == 422


def test_every_use_case_chooses_what_happens_when_a_part_fails():
    """The repair plan is the first category because it moves the downtime
    ledger most; each use case takes a position on it, and they differ."""
    plans = [
        [i.option_id for i in uc.config if i.category_id == "repair-plan"]
        for uc in USE_CASES
    ]
    assert all(len(p) == 1 for p in plans)
    assert {p[0] for p in plans} == {"next-business-day", "spare-psu-on-shelf"}
    for uc in USE_CASES:
        supply = [i for i in uc.config if i.category_id == "power-supply"]
        assert len(supply) == 1, uc.id


def test_the_closet_use_case_is_a4_and_has_no_boss():
    """Dell: BOSS-N1 is not supported in an A3 or A4 environment."""
    for uc in USE_CASES:
        options = {i.option_id for i in uc.config}
        if options & {"a3-40c", "a4-45c"}:
            assert "boss-n1" not in options, uc.id
        if "boss-n1" in options:
            assert "pcie-fan" in options and "a2-standard" in options, uc.id
    closet = next(uc for uc in USE_CASES if uc.id == "branch-closet")
    assert "a4-45c" in {i.option_id for i in closet.config}


def test_use_case_outcomes_are_the_engines_numbers():
    from app.engine import build_rows

    rows = {r.id: r for r in build_rows()}
    cases = {uc.id: " ".join(s.value for s in uc.outcomes) for uc in USE_CASES}
    for uc_id, row_id in (
        ("shop-with-no-it-person", "as-traced"),
        ("branch-closet", "closet-a4"),
        ("clinic-with-a-spare-on-the-shelf", "all-doubled"),
    ):
        row, text = rows[row_id], cases[uc_id]
        assert f"{row.downtime_hours:g} hours" in text, uc_id
        assert f"{row.year_kwh} kWh" in text, uc_id
        assert text.startswith(str(row.exposed_single_points)) or f" {row.exposed_single_points}" in text
    assert "3 °C over" in cases["shop-with-no-it-person"]
    assert rows["as-traced"].closet_headroom_c == -3
    assert "7 °C inside" in cases["branch-closet"] and rows["closet-a4"].closet_headroom_c == 7


def test_the_catalog_quotes_the_engines_numbers():
    from app.engine import build_rows, year_kwh

    text = " ".join(o.details + " " + o.summary for c in CATALOG for o in c.options)
    rows = {r.id: r for r in build_rows()}
    assert f"{rows['second-server'].year_kwh:,} kWh against {rows['as-traced'].year_kwh}" in text
    assert f"about {year_kwh('300W') - year_kwh('500W')} kWh" in text
    assert f"about {rows['one-drive'].drive_fault_hours:g} hours" in text


def test_the_catalog_has_the_specs_six_categories_and_the_repair_plan_first():
    ids = [c.id for c in CATALOG]
    assert ids[0] == "repair-plan"
    assert {"processor", "memory", "drives", "storage-controller", "power-supply",
            "ambient", "fans", "management"} <= set(ids)

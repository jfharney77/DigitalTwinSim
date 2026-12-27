"""twinkit.viz: the declaration models and the check a twin's test calls.

Every rule in ``assert_viz`` has a case here that breaks exactly that rule.
"""

from __future__ import annotations

import copy

import pytest

from twinkit.viz import (
    ChartSpec,
    HeroCounterSpec,
    LedgerFlowSpec,
    LedgerRowSpec,
    LedgerTotalSpec,
    TimelineSpec,
    Viz,
    assert_viz,
    ledger_fixture,
)


def response() -> dict:
    viz = Viz(
        hero_counters=[
            HeroCounterSpec(
                field="dropped", label="dropped", meaning="a packet was lost",
                counterfactual_field="cfDropped", counterfactual_label="no flow control",
            )
        ],
        ledgers=[
            LedgerFlowSpec(
                id="heat", title="Heat", unit="W",
                rows=[
                    LedgerRowSpec(source="IT", sink="liquid", field="liquid"),
                    LedgerRowSpec(source="IT", sink="air", values=[0, 10, 20]),
                ],
                totals=[LedgerTotalSpec(node="IT", side="source", field="load")],
                counterfactual_label="air only",
                counterfactual_rows=[LedgerRowSpec(source="IT", sink="air", field="load")],
                counterfactual_totals=[LedgerTotalSpec(node="air", side="sink", field="load")],
            )
        ],
        charts=[
            ChartSpec(fields=["load"], unit="W"),
            ChartSpec(fields=["liquid", "air"], kind="stack", total="load", unit="W"),
        ],
        timeline=TimelineSpec(longest_reason="the loop fills"),
    )
    trace = [
        {"step": i, "load": load, "liquid": load - air, "air": air,
         "dropped": 0, "cfDropped": 3 * i, "cycleCost": 1 + i}
        for i, (load, air) in enumerate([(0, 0), (100, 10), (200, 20)])
    ]
    return {"trace": trace, "viz": viz.model_dump(by_alias=True)}


def test_the_wire_uses_from_and_to():
    row = response()["viz"]["ledgers"][0]["rows"][0]
    assert row["from"] == "IT" and row["to"] == "liquid"


def test_a_sound_declaration_passes():
    assert_viz(response())


def test_ledger_fixture_carries_only_the_fields_the_ledgers_read():
    fixture = ledger_fixture(response())
    assert fixture["trace"][1] == {"liquid": 90, "load": 100}
    assert fixture["ledgers"][0]["id"] == "heat"


def _broken(mutate) -> dict:
    r = copy.deepcopy(response())
    mutate(r)
    return r


NEGATIVE = {
    "no viz": lambda r: r.pop("viz"),
    "hero field missing": lambda r: r["trace"][1].pop("dropped"),
    "hero field not a number": lambda r: r["trace"][1].__setitem__("dropped", "0"),
    "hero field a bool": lambda r: r["trace"][1].__setitem__("dropped", False),
    "hero without meaning": lambda r: r["viz"]["heroCounters"][0].__setitem__("meaning", ""),
    "counterfactual field missing": lambda r: r["trace"][2].pop("cfDropped"),
    "counterfactual both ways": lambda r: r["viz"]["heroCounters"][0].__setitem__("counterfactualValue", 4),
    "counterfactual unlabelled": lambda r: r["viz"]["heroCounters"][0].__setitem__("counterfactualLabel", ""),
    "ledger does not balance": lambda r: r["trace"][1].__setitem__("load", 101),
    "ledger with no total": lambda r: r["viz"]["ledgers"][0].__setitem__("totals", []),
    "ledger with no rows": lambda r: r["viz"]["ledgers"][0].__setitem__("rows", []),
    "row with field and values": lambda r: r["viz"]["ledgers"][0]["rows"][0].__setitem__("values", [0, 90, 180]),
    "row with neither": lambda r: r["viz"]["ledgers"][0]["rows"][0].__setitem__("field", None),
    "values of the wrong length": lambda r: r["viz"]["ledgers"][0]["rows"][1].__setitem__("values", [0, 10]),
    "negative band": lambda r: (
        r["viz"]["ledgers"][0]["rows"][1].__setitem__("values", [0, -10, 20]),
        r["trace"][1].__setitem__("load", 80),
    ),
    "total meets no band": lambda r: r["viz"]["ledgers"][0]["totals"][0].__setitem__("node", "grid"),
    "counterfactual does not balance": lambda r: r["viz"]["ledgers"][0]["counterfactualTotals"][0].__setitem__("field", "liquid"),
    "counterfactual ledger unlabelled": lambda r: r["viz"]["ledgers"][0].__setitem__("counterfactualLabel", ""),
    "chart with no fields": lambda r: r["viz"]["charts"][0].__setitem__("fields", []),
    "chart field missing": lambda r: r["viz"]["charts"][0].__setitem__("fields", ["nope"]),
    "chart labels of the wrong length": lambda r: r["viz"]["charts"][0].__setitem__("labels", ["a", "b"]),
    "stack without a total": lambda r: r["viz"]["charts"][1].__setitem__("total", None),
    "stack that does not sum": lambda r: r["viz"]["charts"][1].__setitem__("fields", ["liquid"]),
    "stack with a negative part": lambda r: (
        r["trace"][0].__setitem__("air", -5), r["trace"][0].__setitem__("liquid", 5),
        r["viz"]["ledgers"].clear(),
    ),
    "timeline cost field missing": lambda r: r["viz"]["timeline"].__setitem__("costField", "nope"),
}


@pytest.mark.parametrize("name", sorted(NEGATIVE))
def test_each_rule_has_a_case_that_breaks_it(name):
    with pytest.raises(AssertionError):
        assert_viz(_broken(NEGATIVE[name]))


def test_tolerance_is_absolute_and_off_by_default():
    r = _broken(lambda r: r["trace"][1].__setitem__("load", 100.4))
    with pytest.raises(AssertionError):
        assert_viz(r)
    assert_viz(r, tolerance=0.5)

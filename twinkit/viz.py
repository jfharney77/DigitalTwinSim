"""Drawing declarations: which trace fields the shared chart components draw.

A twin's trace response may carry one optional ``viz`` field. It holds no
numbers of its own beyond what an engine function computed: it names fields
of the trace steps, and the frontend reads the values from the trace. Four
shared components in ``@twinsim/twin-ui`` consume it:

    hero_counters   HeroCounter   the counter that exists to be one value
    ledgers         LedgerFlow    a ledger drawn as a two-column flow
    charts          TraceCharts   sparklines and stacked bars over the trace
    timeline        Timeline      the label for the longest segment

Field names are the wire (camelCase) keys of a trace step. A ledger row may
carry ``values`` instead of ``field`` when the quantity is computed per step
by the engine's own ledger function but is not a field of the step.

``assert_viz`` is what a twin's ``tests/test_viz.py`` calls: every named
field exists and is a number on every step, a ledger node's declared total
equals the sum of its bands on every step (the identity, before it is
drawn), and a stacked chart's fields sum to its declared total.

Pure pydantic; imports nothing else.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from .models import CamelModel

__all__ = [
    "HeroCounterSpec",
    "LedgerRowSpec",
    "LedgerTotalSpec",
    "LedgerFlowSpec",
    "ChartSpec",
    "TimelineSpec",
    "Viz",
    "assert_viz",
    "ledger_fixture",
]


class HeroCounterSpec(CamelModel):
    """One counter the twin exists to show, and the value it should hold."""

    field: str
    label: str
    expected: float = 0
    unit: str = ""
    # One line: what a reading other than ``expected`` would mean.
    meaning: str
    # The same count for the design the twin argues against: a field of
    # every step, or one value the engine computed for the whole trace.
    counterfactual_field: str | None = None
    counterfactual_value: float | None = None
    counterfactual_label: str = ""


class LedgerRowSpec(CamelModel):
    """One band: ``from`` a source ``to`` a sink. Exactly one of ``field``
    (a trace-step key) and ``values`` (one number per step)."""

    source: str = Field(alias="from")
    sink: str = Field(alias="to")
    field: str | None = None
    values: list[float] | None = None


class LedgerTotalSpec(CamelModel):
    """A node's own total, stated independently of the bands that meet it."""

    node: str
    side: Literal["source", "sink"]
    field: str | None = None
    values: list[float] | None = None


class LedgerFlowSpec(CamelModel):
    id: str
    title: str
    unit: str
    # What the first flow is called when a counterfactual sits beneath it.
    label: str = ""
    rows: list[LedgerRowSpec]
    totals: list[LedgerTotalSpec] = Field(default_factory=list)
    counterfactual_label: str = ""
    counterfactual_rows: list[LedgerRowSpec] = Field(default_factory=list)
    counterfactual_totals: list[LedgerTotalSpec] = Field(default_factory=list)
    note: str = ""


class ChartSpec(CamelModel):
    """``line``: one sparkline per field. ``stack``: the fields as one
    stacked bar per step, summing to the field named by ``total``."""

    fields: list[str]
    kind: Literal["line", "stack"] = "line"
    unit: str = ""
    title: str = ""
    # Display names, parallel to ``fields``; the field name is used if absent.
    labels: list[str] = Field(default_factory=list)
    total: str | None = None


class TimelineSpec(CamelModel):
    # The step key the segment widths are drawn from.
    cost_field: str = "cycleCost"
    unit: str = ""
    # The twin's own words for why the longest step is long.
    longest_reason: str = ""


class Viz(CamelModel):
    hero_counters: list[HeroCounterSpec] = Field(default_factory=list)
    ledgers: list[LedgerFlowSpec] = Field(default_factory=list)
    charts: list[ChartSpec] = Field(default_factory=list)
    timeline: TimelineSpec | None = None


# --- checks -----------------------------------------------------------------


def _number(step: dict[str, Any], key: str, where: str) -> float:
    assert key in step, f"{where}: no field {key!r} on step {step.get('step', step.get('t', '?'))}"
    value = step[key]
    assert isinstance(value, (int, float)) and not isinstance(value, bool), (
        f"{where}: field {key!r} is {type(value).__name__}, not a number"
    )
    return value


def _series(spec: dict[str, Any], trace: list[dict[str, Any]], where: str) -> list[float]:
    field, values = spec.get("field"), spec.get("values")
    assert (field is None) != (values is None), f"{where}: needs exactly one of field and values"
    if values is not None:
        assert len(values) == len(trace), (
            f"{where}: {len(values)} values for {len(trace)} steps"
        )
        return list(values)
    return [_number(step, field, where) for step in trace]


def _check_rows(
    rows: list[dict[str, Any]],
    totals: list[dict[str, Any]],
    trace: list[dict[str, Any]],
    where: str,
    tolerance: float,
) -> list[list[dict[str, Any]]]:
    """Resolve rows to numbers per step and hold each declared total to them."""
    assert rows, f"{where}: no rows"
    resolved = [_series(row, trace, f"{where} row {row['from']}→{row['to']}") for row in rows]
    for row, series in zip(rows, resolved):
        assert all(v >= 0 for v in series), f"{where}: negative band {row['from']}→{row['to']}"
    for total in totals:
        key = "from" if total["side"] == "source" else "to"
        members = [s for row, s in zip(rows, resolved) if row[key] == total["node"]]
        assert members, f"{where}: total for {total['node']!r} meets no band"
        declared = _series(total, trace, f"{where} total {total['node']}")
        for index, want in enumerate(declared):
            got = sum(series[index] for series in members)
            assert abs(got - want) <= tolerance, (
                f"{where}: {total['node']} is {want} on step {index} "
                f"but its bands sum to {got}"
            )
    return [
        [{"from": row["from"], "to": row["to"], "value": series[i]} for row, series in zip(rows, resolved)]
        for i in range(len(trace))
    ]


def assert_viz(response: dict[str, Any], *, tolerance: float = 0) -> None:
    """Hold a response's ``viz`` declaration to its own ``trace``.

    ``response`` is the response dumped by alias (what the wire carries).
    ``tolerance`` is absolute, for traces whose numbers are rounded floats;
    integer ledgers should leave it at 0.
    """
    viz = response.get("viz")
    assert viz, "the response carries no viz declaration"
    trace = response["trace"]
    assert trace, "empty trace"

    for hero in viz.get("heroCounters", []):
        where = f"hero counter {hero['field']!r}"
        assert hero["label"] and hero["meaning"], f"{where}: needs a label and a meaning"
        for step in trace:
            _number(step, hero["field"], where)
            if hero.get("counterfactualField"):
                _number(step, hero["counterfactualField"], where)
        assert not (hero.get("counterfactualField") and hero.get("counterfactualValue") is not None), (
            f"{where}: a counterfactual is a field or a value, not both"
        )
        if hero.get("counterfactualField") or hero.get("counterfactualValue") is not None:
            assert hero.get("counterfactualLabel"), f"{where}: the counterfactual needs a label"

    for ledger in viz.get("ledgers", []):
        where = f"ledger {ledger['id']!r}"
        assert ledger["totals"], f"{where}: declares no total, so it asserts no identity"
        _check_rows(ledger["rows"], ledger["totals"], trace, where, tolerance)
        if ledger.get("counterfactualRows"):
            assert ledger.get("counterfactualLabel"), f"{where}: the counterfactual needs a label"
            _check_rows(
                ledger["counterfactualRows"], ledger.get("counterfactualTotals", []),
                trace, f"{where} (counterfactual)", tolerance,
            )

    for chart in viz.get("charts", []):
        where = f"chart {chart.get('title') or chart['fields']}"
        assert chart["fields"], f"{where}: no fields"
        if chart.get("labels"):
            assert len(chart["labels"]) == len(chart["fields"]), f"{where}: labels and fields differ in length"
        for step in trace:
            parts = [_number(step, name, where) for name in chart["fields"]]
            if chart["kind"] == "stack":
                assert chart.get("total"), f"{where}: a stack declares the total it sums to"
                assert all(p >= 0 for p in parts), f"{where}: a stack cannot hold a negative part"
                want = _number(step, chart["total"], where)
                assert abs(sum(parts) - want) <= tolerance, (
                    f"{where}: parts sum to {sum(parts)}, total {chart['total']!r} is {want}"
                )

    timeline = viz.get("timeline")
    if timeline:
        for step in trace:
            _number(step, timeline["costField"], "timeline")


def ledger_fixture(response: dict[str, Any]) -> dict[str, Any]:
    """The ledgers and only the trace fields they read: what the frontend's
    layout test (packages/twin-ui/test) replays. Plain JSON-able data."""
    viz = response["viz"]
    needed: set[str] = set()
    for ledger in viz["ledgers"]:
        for group in ("rows", "totals", "counterfactualRows", "counterfactualTotals"):
            for item in ledger.get(group, []):
                if item.get("field"):
                    needed.add(item["field"])
    return {
        "ledgers": viz["ledgers"],
        "trace": [{key: step[key] for key in sorted(needed)} for step in response["trace"]],
    }

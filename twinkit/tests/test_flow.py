"""twinkit.flow: the flow-path model and its checker, including what it refuses."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from twinkit.flow import FlowPath, flow_path_problems, through


def _path(**over):
    base = dict(
        id="loop", kind="coolant", label="Loop", points=[(1, 1), (9, 1)],
        rate_field="flow_lpm", unit="L/min",
    )
    base.update(over)
    return FlowPath(**base)


TRACE = [SimpleNamespace(flow_lpm=0, name="x", ok=True), SimpleNamespace(flow_lpm=80, name="y", ok=True)]


def _problems(path, trace=TRACE):
    return flow_path_problems([path], width=10, height=10, trace=trace)


def test_a_good_path_has_no_problems_and_camelizes():
    path = _path()
    assert _problems(path) == []
    assert path.model_dump(by_alias=True)["rateKey"] == "flowLpm"
    assert _path(rate_key="flowLPM").rate_key == "flowLPM"


def test_through_runs_centre_to_centre():
    assert through([(0, 0, 2, 2), (4, 0, 2, 6)]) == [(1, 1), (5, 3)]


def test_one_point_is_not_a_path():
    with pytest.raises(ValueError):
        _path(points=[(1, 1)])


@pytest.mark.parametrize(
    "path, trace, needle",
    [
        (_path(points=[(1, 1), (11, 1)]), TRACE, "outside the map"),
        (_path(points=[(1, 1), (1, 1)]), TRACE, "zero length"),
        (_path(rate_field="amps"), TRACE, "no field"),
        (_path(rate_field="name"), TRACE, "not a number"),
        (_path(rate_field="ok"), TRACE, "not a number"),
        (_path(), [SimpleNamespace(flow_lpm=-1), SimpleNamespace(flow_lpm=2)], "goes negative"),
        (_path(), [SimpleNamespace(flow_lpm=0)], "never above zero"),
    ],
)
def test_each_fault_is_named(path, trace, needle):
    problems = _problems(path, trace)
    assert any(needle in p for p in problems), problems


def test_duplicate_ids_are_refused():
    problems = flow_path_problems([_path(), _path()], width=10, height=10, trace=TRACE)
    assert any("used twice" in p for p in problems)

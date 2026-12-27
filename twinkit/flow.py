"""Flow paths: where coolant, power or data travels on a twin's map, as data.

``future_enhancements/11``. A component's anatomy may carry an optional
``flow_paths`` list. Each path is a polyline in the anatomy's own coordinate
space plus the name of the trace field that says how much is flowing along it
on a given step (litres per minute, amps, terabits per second). The frontend's
``FlowLayer`` (``@twinsim/twin-ui``) draws markers moving along the path at a
speed and density that follow that field; where the field is zero it draws no
markers at all.

The path never states a rate itself: the number always comes from the trace.
Marker speed is illustrative (faster means more, not a measured velocity), and
the frontend legend says so.

Pure: imports nothing but pydantic and the shared model base, so an
``anatomy.py`` that builds paths with :func:`through` stays import-clean.
"""

from __future__ import annotations

from typing import Any, Iterable, Literal

from pydantic import Field

from .models import CamelModel, to_camel

__all__ = ["FlowKind", "FlowPath", "through", "flow_path_problems"]

FlowKind = Literal["coolant", "power", "data"]


class FlowPath(CamelModel):
    """One directed path on the map, first point to last."""

    id: str
    kind: FlowKind
    # What the legend calls it. Paths that share a label and a rate field are
    # one flow drawn along several lines (a loop's branches, a fabric's
    # uplinks): the legend lists them once, and the rate is the whole flow's,
    # never one line's share of it.
    label: str
    # The polyline, in anatomy units, in the direction of travel.
    points: list[tuple[float, float]]
    # The trace field (its snake_case Python name) that carries the rate.
    rate_field: str
    # The unit the frontend prints after the trace value.
    unit: str
    # The same field under its wire name, which is what the frontend reads
    # off a trace state. Filled in from ``rate_field``; set it only where the
    # trace model pins an alias ``to_camel`` would not guess.
    rate_key: str = ""

    def model_post_init(self, _context: Any) -> None:  # noqa: D401
        if len(self.points) < 2:
            raise ValueError(f"flow path {self.id!r} needs at least two points")
        if not self.rate_key:
            self.rate_key = to_camel(self.rate_field)


def through(boxes: Iterable[tuple[float, float, float, float]]) -> list[tuple[float, float]]:
    """A polyline through the centres of ``(x, y, w, h)`` boxes, in order.

    The convenience for a path that is "this block, then that one": the
    anatomy passes its regions' rectangles and gets the points back, so the
    path moves when a region does.
    """
    return [(x + w / 2, y + h / 2) for x, y, w, h in boxes]


def flow_path_problems(
    paths: Iterable[FlowPath],
    *,
    width: float,
    height: float,
    trace: Iterable[Any],
) -> list[str]:
    """Everything wrong with a set of flow paths, as readable sentences.

    Empty when: ids are unique; every point lies inside the map; no segment
    has zero length; each ``rate_field`` exists on every trace state, is a
    number, is never negative, and is above zero on at least one step (a path
    that never flows is decoration).
    """
    problems: list[str] = []
    states = list(trace)
    seen: set[str] = set()
    for path in paths:
        if path.id in seen:
            problems.append(f"flow path id {path.id!r} is used twice")
        seen.add(path.id)
        for x, y in path.points:
            if not (0 <= x <= width and 0 <= y <= height):
                problems.append(f"flow path {path.id!r}: point ({x}, {y}) is outside the map")
        for a, b in zip(path.points, path.points[1:]):
            if a == b:
                problems.append(f"flow path {path.id!r}: a segment has zero length at {a}")
        values = []
        for state in states:
            if not hasattr(state, path.rate_field):
                problems.append(
                    f"flow path {path.id!r}: the trace has no field {path.rate_field!r}"
                )
                break
            value = getattr(state, path.rate_field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                problems.append(
                    f"flow path {path.id!r}: trace field {path.rate_field!r} is not a number"
                )
                break
            values.append(value)
        else:
            if any(v < 0 for v in values):
                problems.append(
                    f"flow path {path.id!r}: trace field {path.rate_field!r} goes negative"
                )
            if not any(v > 0 for v in values):
                problems.append(
                    f"flow path {path.id!r}: trace field {path.rate_field!r} is never above zero"
                )
    return problems

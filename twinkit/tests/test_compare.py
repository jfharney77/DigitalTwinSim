"""twinkit.compare: swapping roles between a map and its counterfactual."""

from __future__ import annotations

import pytest

from twinkit.compare import counterfactual_problems, swap_roles
from twinkit.models import CamelModel


class Region(CamelModel):
    id: str
    kind: str
    label: str
    x: float = 0
    y: float = 0
    w: float = 1
    h: float = 1


class Anatomy(CamelModel):
    id: str = "toy"
    name: str = "Toy"
    width: float = 10
    height: float = 10
    regions: list[Region]


BASE = Anatomy(regions=[
    Region(id="new", kind="busbar", label="800 V busbar"),
    Region(id="old", kind="ghost", label="54 V busbar, not here", x=2),
    Region(id="load", kind="load", label="GPUs", x=4),
])


def _other(**over):
    args = dict(
        promote={"old": {"kind": "busbar", "label": "54 V busbar"}},
        demote=["new"],
        rewrite={"load": {"label": "The same GPUs"}},
        name="Toy at 54 V",
    )
    args.update(over)
    return swap_roles(BASE, **args)


def test_roles_swap_and_nothing_moves():
    other = _other()
    kinds = {r.id: r.kind for r in other.regions}
    assert kinds == {"new": "ghost", "old": "busbar", "load": "load"}
    assert {r.id: r.label for r in other.regions}["load"] == "The same GPUs"
    assert other.name == "Toy at 54 V"
    assert [r.kind for r in BASE.regions] == ["busbar", "ghost", "load"], "the base map is untouched"
    assert counterfactual_problems(BASE, other, {"old": ["new"]}) == []


def test_a_promoted_part_the_trace_already_lights_needs_no_lit_with():
    from types import SimpleNamespace

    trace = [SimpleNamespace(active_regions=["new"]), SimpleNamespace(active_regions=["new", "old"])]
    assert counterfactual_problems(BASE, _other(), {}, trace=trace) == []
    assert counterfactual_problems(BASE, _other(), {}, trace=trace[:1]) != []


def test_demote_may_relabel():
    other = _other(demote={"new": {"label": "800 V busbar, not in this design"}})
    assert other.regions[0].kind == "ghost" and "not in this design" in other.regions[0].label


@pytest.mark.parametrize(
    "over, error",
    [
        (dict(promote={"nope": {"kind": "busbar"}}), KeyError),
        (dict(promote={"load": {"kind": "busbar"}}), ValueError),
        (dict(promote={"old": {"label": "still a ghost"}}), ValueError),
        (dict(demote=["old"], promote={}), ValueError),
    ],
)
def test_bad_swaps_are_refused(over, error):
    with pytest.raises(error):
        _other(**over)


@pytest.mark.parametrize(
    "other, lit_with, needle",
    [
        (lambda: _other(promote={}, demote=[]), {}, "is a ghost in both"),
        (lambda: _other(promote={}, demote=[]), {}, "no ghost was promoted"),
        (lambda: _other(), {}, "no lit_with entry"),
        (lambda: _other(), {"old": ["old"]}, "not a real region"),
        (lambda: _other(), {"old": ["new"], "load": ["new"]}, "not a promoted ghost"),
        (lambda: _other().model_copy(update={"width": 11}), {"old": ["new"]}, "not the same size"),
        (lambda: _other(rewrite={"load": {"x": 9}}), {"old": ["new"]}, "moved between"),
        (lambda: Anatomy(regions=BASE.regions[:2]), {"old": ["new"]}, "same regions"),
    ],
)
def test_each_fault_is_named(other, lit_with, needle):
    problems = counterfactual_problems(BASE, other(), lit_with)
    assert any(needle in p for p in problems), problems

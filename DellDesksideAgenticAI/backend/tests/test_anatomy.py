"""Geometry/data invariants for the deskside agent map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
ACTED_ON = ("tools", "data", "router", "model", "gpu")


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set_and_each_appears_once():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "one region per kind"


def test_the_policy_stands_between_the_agent_and_everything_it_can_act_on():
    """The twin's first geometry lesson. The agent is strictly left of the
    policy band, everything it could touch is strictly right of it, and the
    band is tall enough that no horizontal path goes round it."""
    (agent,) = _of("agent")
    (policy,) = _of("policy")
    assert agent.x + agent.w < policy.x
    targets = [r for kind in ACTED_ON + ("boundary", "cloud") for r in _of(kind)]
    for r in targets:
        assert policy.x + policy.w < r.x, f"{r.id} is not behind the policy"
        assert policy.y <= r.y and r.y + r.h <= policy.y + policy.h, (
            f"{r.id} reaches past the policy band"
        )
    assert policy.y <= agent.y and agent.y + agent.h <= policy.y + policy.h


def test_nothing_else_sits_between_the_agent_and_the_policy():
    (agent,) = _of("agent")
    (policy,) = _of("policy")
    for r in ANATOMY.regions:
        if r.id not in (agent.id, policy.id):
            assert r.x + r.w <= agent.x or r.x >= policy.x + policy.w, r.id


def test_the_boundary_is_a_narrow_full_height_strip():
    (edge,) = _of("boundary")
    assert edge.zone == "edge" and _zone("edge") == [edge]
    assert edge.w <= 0.04 * ANATOMY.width
    others = [r for r in ANATOMY.regions if r.id != edge.id]
    assert edge.y <= min(r.y for r in others)
    assert edge.y + edge.h >= max(r.y + r.h for r in others)
    for r in others:
        assert r.w > edge.w, f"{r.id} is narrower than the boundary"


def test_the_cloud_is_the_only_thing_outside_the_boundary():
    """The second geometry lesson: one block is past the edge of the desk,
    and it is the hosted API."""
    (edge,) = _of("boundary")
    (cloud,) = _of("cloud")
    assert _zone("outside") == [cloud]
    assert cloud.x > edge.x + edge.w
    for r in ANATOMY.regions:
        if r.id not in (cloud.id, edge.id):
            assert r.x + r.w < edge.x, f"{r.id} reaches the boundary"
            assert r.zone in ("people", "workstation"), r.id


def test_the_model_and_the_data_are_on_the_workstation():
    for kind in ("model", "data", "gpu", "router", "tools", "agent", "policy"):
        (r,) = _of(kind)
        assert r.zone == "workstation", r.id


def test_the_gpu_is_the_biggest_thing_drawn():
    """The fixed purchase that sets the token rate."""
    (gpu,) = _of("gpu")
    for r in ANATOMY.regions:
        if r.id != gpu.id:
            assert r.w * r.h < gpu.w * gpu.h, r.id


def test_the_model_sits_on_the_gpu_and_the_route_sits_on_the_model():
    """Route above model above GPU, one column, the same width: a model
    call goes straight down and never sideways toward the boundary."""
    (router,) = _of("router")
    (model,) = _of("model")
    (gpu,) = _of("gpu")
    assert router.y + router.h <= model.y and model.y + model.h <= gpu.y
    assert (router.x, router.w) == (model.x, model.w) == (gpu.x, gpu.w)


def test_the_people_are_left_of_the_workstation():
    assert {r.kind for r in _zone("people")} == {"workgroup", "queue", "operator"}
    left_edge = min(r.x for r in _zone("workstation"))
    for r in _zone("people"):
        assert r.x + r.w < left_edge, r.id
    assert len({(r.x, r.w) for r in _zone("people")}) == 1, "one column"


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 6
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_what_is_unpublished_is_stated():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in stats["Token rate per workstation"]
    assert "Illustrative" in stats["Task, tokens, rates and timings in this twin"]
    assert "NVIDIA" in BY_ID["policy"].description
    assert "simplification" in BY_ID["policy"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]

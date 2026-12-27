"""The counterfactual's map, derived from the twin's own (``future_enhancements/12``).

Several twins compute a counterfactual (the 54 V busbar, the three-tier
fabric, the pluggable switch) and already draw its parts on their map as
dashed "ghost" regions: drawn, never built. The side-by-side view puts the
other machine next to this one. Its map is the same anatomy with the roles
swapped:

    promoted   a ghost becomes a solid part with a real kind;
    demoted    a part the other design does not have becomes the ghost;
    rewritten  a part both designs have, but which is a different thing
               there, keeps its place and gets the other design's label.

Positions never change, so the reader's eye can go straight across. Nothing
here touches the trace: both panes are stepped by the one cursor, and a
promoted part lights when the parts named in ``lit_with`` are lit in the
trace's own step.

Pure: pydantic models in, pydantic models out.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, TypeVar

__all__ = ["swap_roles", "counterfactual_problems", "GHOST"]

GHOST = "ghost"

A = TypeVar("A")


def swap_roles(
    anatomy: A,
    *,
    promote: Mapping[str, Mapping[str, Any]],
    demote: Mapping[str, Mapping[str, Any]] | Iterable[str] = (),
    rewrite: Mapping[str, Mapping[str, Any]] | None = None,
    ghost_kind: str = GHOST,
    **anatomy_updates: Any,
) -> A:
    """The counterfactual's anatomy.

    ``promote`` maps a ghost region's id to the fields it takes as a real
    part, ``kind`` among them. ``demote`` names the regions that become
    ghosts (a mapping may also give them a new label). ``rewrite`` maps any
    other region to replacement fields. ``anatomy_updates`` replace
    anatomy-level fields (a name, a path). Raises ``KeyError`` for an id
    the anatomy does not have and ``ValueError`` for a promotion that is not
    one.
    """
    demotions: dict[str, Mapping[str, Any]] = (
        dict(demote) if isinstance(demote, Mapping) else {i: {} for i in demote}
    )
    rewrites = dict(rewrite or {})
    by_id = {r.id: r for r in anatomy.regions}  # type: ignore[attr-defined]
    for region_id in [*promote, *demotions, *rewrites]:
        if region_id not in by_id:
            raise KeyError(f"no region {region_id!r} in {anatomy.id!r}")  # type: ignore[attr-defined]
    for region_id, fields in promote.items():
        if by_id[region_id].kind != ghost_kind:
            raise ValueError(f"{region_id!r} is not a ghost, so it cannot be promoted")
        if fields.get("kind", ghost_kind) == ghost_kind:
            raise ValueError(f"promoting {region_id!r} needs a real kind")
    for region_id in demotions:
        if by_id[region_id].kind == ghost_kind:
            raise ValueError(f"{region_id!r} is already a ghost")

    def swapped(region: Any) -> Any:
        if region.id in promote:
            return region.model_copy(update=dict(promote[region.id]))
        if region.id in demotions:
            return region.model_copy(update={**demotions[region.id], "kind": ghost_kind})
        if region.id in rewrites:
            return region.model_copy(update=dict(rewrites[region.id]))
        return region

    return anatomy.model_copy(  # type: ignore[attr-defined]
        update={"regions": [swapped(r) for r in anatomy.regions], **anatomy_updates}  # type: ignore[attr-defined]
    )


def counterfactual_problems(
    base: Any,
    other: Any,
    lit_with: Mapping[str, list[str]],
    *,
    trace: Iterable[Any] = (),
    ghost_kind: str = GHOST,
) -> list[str]:
    """Everything wrong with a counterfactual map, as readable sentences.

    Empty when: both maps have the same regions in the same places (so the
    panes line up); at least one ghost was promoted (or the right pane is
    the left one); no region is a ghost in both; every promoted region can
    light, either because some step of ``trace`` already lists it in
    ``active_regions`` or because ``lit_with`` names real, non-ghost regions
    of the base map for it; and ``lit_with`` names nothing else.
    """
    problems: list[str] = []
    a = {r.id: r for r in base.regions}
    b = {r.id: r for r in other.regions}
    if list(a) != list(b):
        problems.append("the two maps do not have the same regions in the same order")
        return problems
    if (base.width, base.height) != (other.width, other.height):
        problems.append("the two maps are not the same size")
    promoted = []
    for region_id, ra in a.items():
        rb = b[region_id]
        if (ra.x, ra.y, ra.w, ra.h) != (rb.x, rb.y, rb.w, rb.h):
            problems.append(f"{region_id!r} moved between the two maps")
        if ra.kind == ghost_kind and rb.kind == ghost_kind:
            problems.append(f"{region_id!r} is a ghost in both maps, so it is in neither design")
        if ra.kind == ghost_kind and rb.kind != ghost_kind:
            promoted.append(region_id)
    if not promoted:
        problems.append("no ghost was promoted: the counterfactual map shows nothing new")
    in_trace = {i for state in trace for i in state.active_regions}
    for region_id in promoted:
        if not lit_with.get(region_id) and region_id not in in_trace:
            problems.append(
                f"promoted region {region_id!r} is never active in the trace and has no "
                "lit_with entry, so it never lights"
            )
    for region_id, sources in lit_with.items():
        if region_id not in promoted:
            problems.append(f"lit_with names {region_id!r}, which is not a promoted ghost")
        for source in sources:
            if source not in a or a[source].kind == ghost_kind:
                problems.append(f"lit_with[{region_id!r}] names {source!r}, not a real region of the base map")
    return problems

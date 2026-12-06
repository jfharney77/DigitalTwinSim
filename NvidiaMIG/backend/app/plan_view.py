"""The placement planner's payloads and prose: pure data built from
``planner.py`` and the anatomy's tables.

``plan_response(requests)`` answers ``POST /api/plan``; ``PLAN_OPTIONS``
answers ``GET /api/plan`` and carries the worked examples already computed,
so the panel shows the headline case without a second request. Every number
in either payload is computed by ``planner.py`` from ``anatomy.PROFILES``,
``anatomy.PLACEMENTS`` and ``anatomy.SUPPORTED``; none is authored here.

Prose is leveled with ``L(...)``. Level resolution happens in ``main.py``.
"""

from __future__ import annotations

from .anatomy import (
    MAX_INSTANCES,
    MEMORY_SLICES,
    PLACEMENTS,
    PROFILES,
    SM_SLICES,
    SUPPORTED,
)
from .leveling import L
from .models import (
    PlanExample,
    PlanOptions,
    PlanPlacement,
    PlanProfile,
    PlanRefusedProfile,
    PlanResponse,
    PlanSide,
    PlanStranded,
    SourceLink,
)
from .planner import Placement, first_fit, plan, refusal, stranded, why_not

#: What a refusal is called beside the request it refuses.
REFUSAL_TEXT = {
    "memory": "not enough memory slices free",
    "sm": "not enough SM slices free",
    "placement": "the slices are free, but no start position this profile allows is clear",
    "unsupported": "not shown as supported by the source the twin read",
}

VERDICT_TITLE = {
    "fits": "First-fit places every request",
    "order": "The mix fits, but not where first-fit put it",
    "cannot": "No arrangement of this mix fits",
}

VERDICT_TEXT = {
    "fits": L(
        standard=(
            "Taking the lowest clear start for each request, in the order "
            "asked, places all of them. The planner's layout is another "
            "arrangement of the same instances. Nothing was stranded by "
            "position here."
        ),
        novice=(
            "The simple rule worked this time. It took the requests one at "
            "a time, in the order you gave them, and put each one at the "
            "lowest position its profile is allowed to start at that was "
            "still empty. Every request found a place. The planner's "
            "drawing shows a different arrangement of the same instances, "
            "and both are fine. Nothing here was blocked by where an "
            "earlier instance sat."
        ),
        expert="First-fit places all requests. No positional stranding.",
    ),
    "order": L(
        standard=(
            "First-fit put an early request on a position a later profile "
            "needed, and that profile can start nowhere else. The slices "
            "it needs are free, and it is still refused. The planner "
            "searched every allowed arrangement and found one that holds "
            "all the requests. The mix was never the problem; the "
            "positions were."
        ),
        novice=(
            "The simple rule got stuck. It put an early request at a low "
            "position, and a later request has a profile that is only "
            "allowed to start there. Count the free memory slices in the "
            "left drawing: there are enough for the refused request, and "
            "it is refused anyway, because free slices in the wrong place "
            "do not help it. The planner, on the right, tried every "
            "arrangement the rules allow and found one where everything "
            "fits. So these instances do fit on the GPU. What went wrong "
            "on the left was where the first ones were put, not what was "
            "asked for."
        ),
        expert=(
            "First-fit occupied a start a later profile requires. Free "
            "slices suffice; placement refuses. Exhaustive search finds a "
            "layout."
        ),
    ),
    "cannot": L(
        standard=(
            "The planner tried every start position each profile allows "
            "and no arrangement holds all the requests. A planner cannot "
            "create room that is not there, so this is a different case "
            "from a bad order: asking in another order will not help."
        ),
        novice=(
            "This time the planner cannot help either. It tried every "
            "position each profile is allowed to start at, in every "
            "combination, and no arrangement holds all the requests. A "
            "planner can only move instances around. It cannot make room "
            "that does not exist. So this is not a case of asking in the "
            "wrong order, and asking again in a different order will give "
            "the same answer."
        ),
        expert="Exhaustive search finds no layout. Not an ordering problem.",
    ),
}

CANNOT_TEXT = {
    "memory": L(
        standard=(
            "Reason: the requests need more memory slices than the GPU has."
        ),
        novice=(
            "The reason: added together, the requests need more memory "
            "slices than the GPU has. Each memory slice can belong to one "
            "instance only."
        ),
        expert="Reason: memory slices oversubscribed.",
    ),
    "sm": L(
        standard="Reason: the requests need more SM slices than the GPU has.",
        novice=(
            "The reason: added together, the requests need more SM slices, "
            "the GPU's units of compute, than the GPU has. The memory "
            "would fit; the compute does not."
        ),
        expert="Reason: SM slices oversubscribed.",
    ),
    "placement": L(
        standard=(
            "Reason: the slice counts add up, but the start positions the "
            "profiles allow cannot be made to fit together."
        ),
        novice=(
            "The reason: the slice counts add up, but each profile may "
            "start only at certain positions, and those positions cannot "
            "be made to fit together without two instances overlapping."
        ),
        expert="Reason: counts fit; listed starts do not tile.",
    ),
    "unsupported": L(
        standard=(
            "Reason: this mix is not shown as supported by the source the "
            "twin read. NVIDIA's H100 diagram draws a 1g instance without "
            "saying whether it is 1g.10gb or 1g.20gb, so nothing the twin "
            "read shows the two on one GPU together. That is a gap in "
            "what was read, not a statement that the driver refuses it. "
            "The twin does not present the mix as valid."
        ),
        novice=(
            "The reason: the twin has no source that shows this mix. "
            "NVIDIA publishes a diagram of the combinations it supports "
            "on an H100. The diagram draws an instance with one SM slice "
            "as a plain 1, and does not say whether that is the 1g.10gb "
            "profile or the 1g.20gb profile. So nothing the twin read "
            "shows those two profiles together on one GPU. This is a gap "
            "in what was read. It is not a claim that a real GPU would "
            "refuse the mix. Because the twin cannot point to a source, "
            "it does not show the mix as valid."
        ),
        expert=(
            "Reason: not shown as supported by the source the twin read "
            "(H100 diagram does not distinguish 1g.10gb from 1g.20gb). A "
            "gap in the source, not a driver claim."
        ),
    ),
}

TITLE = "Try a layout"

INTRO = L(
    standard=(
        "Pick up to seven instance profiles, in the order you would ask "
        "for them. The left drawing is a naive allocator, first-fit: each "
        "request takes the lowest start position its profile allows that "
        "is still clear. The right drawing is a planner that searches "
        "every allowed arrangement of the same requests. Both use the "
        "profile table and the start positions behind the map above. A "
        "refused request is drawn as a dashed outline where it would have "
        "had to go."
    ),
    novice=(
        "Here you can cut the GPU yourself. Pick up to seven instance "
        "profiles, in the order you would ask for them. A profile is one "
        "of the sizes NVIDIA allows an instance to be, such as 1g.10gb: "
        "one slice of compute and 10 GB of memory. You will see two "
        "drawings of the GPU's eight memory slices. The left one uses a "
        "simple rule called first-fit: it takes your requests one at a "
        "time and puts each at the lowest position its profile may start "
        "at that is still empty. The right one is a planner. It tries "
        "every arrangement the rules allow before it answers. Both work "
        "from the same table of profiles and start positions as the map "
        "above. When a request cannot be placed, it is drawn as a dashed "
        "outline over the spot it would have needed."
    ),
    expert=(
        "Up to seven profiles, in request order. Left: first-fit (lowest "
        "listed start that is clear). Right: exhaustive search. Same "
        "profile and placement tables as the map. Refusals drawn dashed."
    ),
)

NAIVE_NOTE = L(
    standard=(
        "First-fit is an illustration, not a model of the NVIDIA driver. "
        "NVIDIA's guide says that when a mix of profiles is requested the "
        "driver chooses the placement, and its A100 example asks for a "
        "1g, a 2g and a 4g instance in that order and reports the 1g at "
        "position 6, the 2g at 4 and the 4g at 0. The same guide shows an "
        "order that does fail on an A100: two 1g, a 2g and then a 3g ends "
        "in \"Insufficient Resources\"; NVIDIA calls that a known issue "
        "and says the 3g must be specified first. It also says that as instances are created and destroyed "
        "at different locations, fragmentation can occur. The left "
        "drawing shows what a low position costs, however an instance "
        "came to be sitting there."
    ),
    novice=(
        "A caution about the left drawing. First-fit is a rule made up "
        "for this page, because it is the simplest rule there is. It is "
        "not how NVIDIA's driver decides. NVIDIA's guide says the driver "
        "chooses the positions itself when you ask for a mix of profiles. "
        "In the guide's example on an A100, an older GPU, a 1g instance, "
        "a 2g and a 4g are asked for in that order, and the driver puts "
        "the 1g at position 6, the 2g at position 4 and the 4g at "
        "position 0, so all three fit. The same guide shows an order "
        "that does fail on an A100: two 1g instances, then a 2g, then a "
        "3g ends with the error \"Insufficient Resources\", and the guide "
        "says to ask for the 3g first. It also says that as instances "
        "are created and destroyed in different places, the free space "
        "can end up broken into pieces, which it calls fragmentation. So "
        "read the left drawing as a picture of what an instance in a low "
        "position costs you, whatever the reason it is sitting there."
    ),
    expert=(
        "First-fit is illustrative, not the driver. NVIDIA: the driver "
        "chooses placement for mixed requests; its A100 example places "
        "1g, 2g, 4g at 6, 4, 0. The guide also shows 1g, 1g, 2g, 3g "
        "failing with \"Insufficient Resources\" on an A100, and names "
        "fragmentation from create and destroy."
    ),
)

SCOPE = L(
    standard=(
        "What this does not model. It stops at GPU instances: the compute "
        "instances that can be created inside one are not planned. SM "
        "slices are counted, not positioned. Nothing is destroyed, so "
        "fragmentation over time is not played. The start positions are "
        "the ones NVIDIA's guide prints for an A100; NVIDIA prints none "
        "for an H100, and a cloud provider's H100 PCIe output shows the "
        "same list."
    ),
    novice=(
        "What this panel leaves out. It only plans GPU instances, the "
        "big cuts. Inside a GPU instance an operator can make smaller "
        "divisions called compute instances, and those are not planned "
        "here. The panel counts SM slices, the units of compute, but "
        "does not track where on the GPU they sit. Nothing is ever "
        "removed here, so you will not see free space break up over "
        "time. And the start positions are the ones NVIDIA's guide "
        "prints for an A100, an older GPU. NVIDIA prints no such list "
        "for the H100 drawn here. A cloud provider, Scaleway, shows the "
        "same list taken from an H100 PCIe card."
    ),
    expert=(
        "Not modelled: compute instances, SM slice positions, destroy "
        "and fragmentation over time. Starts are NVIDIA's A100 listing; "
        "none is printed for H100 (a third party's H100 PCIe output "
        "matches)."
    ),
)

SUPPORTED_NOTE = L(
    standard=(
        f"A mix counts as supported here only if NVIDIA's H100 diagram "
        f"shows it. The diagram draws {len(SUPPORTED)} configurations by "
        "SM-slice count, and a mix passes when its counts are part of "
        "one of those rows. The diagram does not say whether a 1 is "
        "1g.10gb or 1g.20gb, so a mix holding both is marked as not "
        "shown as supported by the source the twin read, and is never "
        "drawn as valid. Treating part of a row as supported is the "
        "twin's reading: the diagram draws only complete configurations."
    ),
    novice=(
        "Not every mix that adds up is one NVIDIA supports. NVIDIA "
        f"publishes a diagram for the H100 with {len(SUPPORTED)} rows, "
        "one for each configuration it supports. Each row gives the "
        "sizes of the instances as SM-slice counts, such as 4, 2 and 1. "
        "This panel accepts a mix only when its sizes are found together "
        "in one of those rows. The diagram does not say whether a 1 "
        "means the 1g.10gb profile or the 1g.20gb profile. So when a mix "
        "has both, the panel marks it as not shown as supported by the "
        "source the twin read, and never draws it as valid. One more "
        "thing is the twin's own reading and not NVIDIA's: the diagram "
        "draws only finished configurations, and the panel treats a "
        "partly built one as supported too."
    ),
    expert=(
        f"Supported means contained in a row of NVIDIA's H100 diagram "
        f"({len(SUPPORTED)} configurations, by SM-slice count). The "
        "diagram does not distinguish 1g.10gb from 1g.20gb; a mix of "
        "both is marked not shown as supported. Sub-rows are the twin's "
        "reading."
    ),
)

SOURCES = [
    SourceLink(
        label="NVIDIA MIG User Guide: H100 profile diagram (the supported configurations, by SM slice)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/_images/h100-profiles-v1.png",
    ),
    SourceLink(
        label="NVIDIA MIG User Guide: supported MIG profiles (H100 80 GB table; the diagram's page)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-mig-profiles.html",
    ),
    SourceLink(
        label="NVIDIA MIG User Guide: getting started (placements listing on an A100; the driver chooses the placement; an order that fails)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html",
    ),
    SourceLink(
        label="NVIDIA MIG User Guide: concepts (fragmentation as instances are created and destroyed)",
        url="https://docs.nvidia.com/datacenter/tesla/mig-user-guide/concepts.html",
    ),
]

#: The worked cases the panel offers. The first is the headline.
EXAMPLES = [
    ("small-then-large", "1g.10gb, then 4g.40gb", ["1g.10gb", "4g.40gb"]),
    ("two-then-four", "2g.20gb, then 4g.40gb", ["2g.20gb", "4g.40gb"]),
    ("fits-either-way", "Two 1g.20gb, then 3g.40gb", ["1g.20gb", "1g.20gb", "3g.40gb"]),
    ("no-room", "1g.10gb, then two 3g.40gb", ["1g.10gb", "3g.40gb", "3g.40gb"]),
]


def _placement(index: int, profile: str, placed: Placement | None, reason: str | None) -> PlanPlacement:
    return PlanPlacement(
        index=index,
        profile=profile,
        memory_slices=PROFILES[profile]["mem"],
        sm_slices=PROFILES[profile]["sm"],
        start=placed[1] if placed else None,
        refusal=reason,
        refusal_text=REFUSAL_TEXT[reason] if reason else "",
        outline_start=None if placed else min(PLACEMENTS[profile]),
    )


def _stranded(layout: list[Placement]) -> PlanStranded:
    left = stranded(layout)
    return PlanStranded(
        free_memory_slices=left["free_memory_slices"],
        free_memory_positions=left["free_memory_positions"],
        free_sm_slices=left["free_sm_slices"],
        creatable=left["creatable"],
        refused=[
            PlanRefusedProfile(
                profile=r["profile"],
                reason=r["reason"],
                reason_text=REFUSAL_TEXT[r["reason"]],
            )
            for r in left["refused"]
        ],
        blocked_by_placement=left["blocked_by_placement"],
    )


def _side(requests: list[str], result: list[Placement | None]) -> PlanSide:
    """One allocator's answer. A refusal's reason is judged against what was
    in place when the request was made."""
    layout: list[Placement] = []
    rows: list[PlanPlacement] = []
    for index, (profile, placed) in enumerate(zip(requests, result)):
        reason = None if placed else refusal(layout, profile)
        rows.append(_placement(index, profile, placed, reason))
        if placed:
            layout.append(placed)
    return PlanSide(
        placements=rows,
        placed=len(layout),
        refused=len(rows) - len(layout),
        memory_slices_used=sum(PROFILES[p]["mem"] for p, _ in layout),
        sm_slices_used=sum(PROFILES[p]["sm"] for p, _ in layout),
        stranded=_stranded(layout),
    )


def plan_response(requests: list[str]) -> PlanResponse:
    """The same requests through first-fit and through the exact search.
    ``requests`` must already be validated (known profiles, at most
    ``MAX_INSTANCES``)."""
    naive = first_fit(requests)
    exact = plan(requests)
    if all(p is not None for p in naive):
        verdict = "fits"
    elif exact is not None:
        verdict = "order"
    else:
        verdict = "cannot"
    reason = why_not(requests) if exact is None else None
    return PlanResponse(
        requests=list(requests),
        memory_slices=MEMORY_SLICES,
        sm_slices=SM_SLICES,
        verdict=verdict,
        verdict_title=VERDICT_TITLE[verdict],
        verdict_text=VERDICT_TEXT[verdict],
        first_fit=_side(requests, naive),
        planner=_side(requests, list(exact)) if exact is not None else None,
        cannot_reason=reason,
        cannot_text=CANNOT_TEXT[reason] if reason else "",
    )


def build_options() -> PlanOptions:
    return PlanOptions(
        title=TITLE,
        intro=INTRO,
        naive_note=NAIVE_NOTE,
        scope=SCOPE,
        supported_note=SUPPORTED_NOTE,
        memory_slices=MEMORY_SLICES,
        sm_slices=SM_SLICES,
        max_requests=MAX_INSTANCES,
        supported_configurations=len(SUPPORTED),
        profiles=[
            PlanProfile(
                name=name,
                sm_slices=p["sm"],
                memory_slices=p["mem"],
                memory_gb=p["gb"],
                starts=list(PLACEMENTS[name]),
            )
            for name, p in PROFILES.items()
        ],
        examples=[
            PlanExample(id=eid, label=label, requests=reqs, result=plan_response(reqs))
            for eid, label, reqs in EXAMPLES
        ],
        sources=SOURCES,
    )


PLAN_OPTIONS = build_options()

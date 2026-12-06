"""A MIG placement planner: which GPU-instance mixes fit on one H100 80 GB.

Pure functions over the anatomy's tables (AST-checked in
``tests/test_planner.py``, the same rule as ``engine.py``). Nothing here is
in the trace: ``engine.py`` does not import this module and its output is
unchanged.

A layout is a list of ``(profile, start)`` pairs, ``start`` being a memory
slice position 0..7. It ``fits`` when all four rules hold:

1. every start is one ``anatomy.PLACEMENTS`` lists for that profile;
2. the memory spans ``[start, start + mem)`` are disjoint and inside the
   GPU's eight memory slices;
3. the SM slices add up to no more than seven;
4. the mix is shown as supported by NVIDIA's H100 diagram
   (``anatomy.SUPPORTED``): its SM-slice counts are contained in one row of
   the diagram, and it does not hold both ``1g.10gb`` and ``1g.20gb``,
   because the diagram draws a "1" without saying which it is and so cannot
   show the two together.

Scope, stated wherever this is shown: the planner stops at GPU instances. It
does not model compute instances inside them, where SM slices sit, or what
the NVIDIA driver does. ``first_fit`` is a naive allocator, an illustration.
NVIDIA's guide says the driver chooses the placement for a mixed request,
and its A100 example shows the driver putting a 1g instance at position 6,
which is not what first-fit does.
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

Placement = tuple[str, int]  # (profile, start memory slice)

#: Why something is refused, most basic rule first.
UNKNOWN = "unknown"          # not a profile in the table
START = "start"              # a start position the profile is not listed at
OVERLAP = "overlap"          # two memory spans collide, or one leaves the GPU
MEMORY = "memory"            # more memory slices than are free
SM = "sm"                    # more SM slices than are free
PLACEMENT = "placement"      # the slices are free; no listed start is clear
UNSUPPORTED = "unsupported"  # not shown as supported by the source read

_ONE_G = tuple(sorted(p for p, v in PROFILES.items() if v["sm"] == 1))


def _contained(shape: list[int], row: tuple[int, ...]) -> bool:
    """Is the multiset ``shape`` contained in the multiset ``row``?"""
    left = list(row)
    for size in shape:
        if size not in left:
            return False
        left.remove(size)
    return True


def shown_supported(profiles: list[str]) -> bool:
    """Rule 4: the mix is one NVIDIA's H100 diagram shows, or part of one.

    The diagram gives SM-slice counts only, so that is what is compared. A
    mix holding more than one kind of 1g profile is refused: no row can show
    it, since a "1" is drawn the same for both.
    """
    kinds = {p for p in profiles if p in _ONE_G}
    if len(kinds) > 1:
        return False
    shape = [PROFILES[p]["sm"] for p in profiles]
    return any(_contained(shape, row) for row in SUPPORTED)


def check(layout: list[Placement]) -> str | None:
    """The first rule ``layout`` breaks, or ``None`` when it fits."""
    taken: set[int] = set()
    for profile, start in layout:
        if profile not in PROFILES:
            return UNKNOWN
        if start not in PLACEMENTS[profile]:
            return START
        span = set(range(start, start + PROFILES[profile]["mem"]))
        if span & taken or max(span) >= MEMORY_SLICES:
            return OVERLAP
        taken |= span
    if sum(PROFILES[p]["sm"] for p, _ in layout) > SM_SLICES:
        return SM
    if not shown_supported([p for p, _ in layout]):
        return UNSUPPORTED
    return None


def fits(layout: list[Placement]) -> bool:
    return check(layout) is None


def free_slices(layout: list[Placement]) -> tuple[list[int], int]:
    """The free memory-slice positions and the number of free SM slices."""
    taken = {
        pos
        for profile, start in layout
        for pos in range(start, start + PROFILES[profile]["mem"])
    }
    free_mem = [pos for pos in range(MEMORY_SLICES) if pos not in taken]
    free_sm = SM_SLICES - sum(PROFILES[p]["sm"] for p, _ in layout)
    return free_mem, free_sm


def lowest_start(layout: list[Placement], profile: str) -> int | None:
    """The lowest listed start at which ``profile`` can join ``layout``."""
    for start in sorted(PLACEMENTS[profile]):
        if fits([*layout, (profile, start)]):
            return start
    return None


def refusal(layout: list[Placement], profile: str) -> str | None:
    """Why ``profile`` cannot join ``layout``; ``None`` when it can."""
    if lowest_start(layout, profile) is not None:
        return None
    free_mem, free_sm = free_slices(layout)
    if PROFILES[profile]["mem"] > len(free_mem):
        return MEMORY
    if PROFILES[profile]["sm"] > free_sm:
        return SM
    if not shown_supported([*(p for p, _ in layout), profile]):
        return UNSUPPORTED
    return PLACEMENT


def first_fit(requests: list[str]) -> list[Placement | None]:
    """The naive rule: each request, in order, takes the lowest listed start
    that still fits. A request that cannot be placed is ``None`` and the
    ones after it are still tried."""
    placed: list[Placement] = []
    out: list[Placement | None] = []
    for profile in requests:
        start = lowest_start(placed, profile)
        if start is None:
            out.append(None)
        else:
            placed.append((profile, start))
            out.append((profile, start))
    return out


def _search_order(requests: list[str]) -> list[int]:
    """Request indices, largest profile first (memory, then SM slices)."""
    return sorted(
        range(len(requests)),
        key=lambda i: (
            -PROFILES[requests[i]]["mem"],
            -PROFILES[requests[i]]["sm"],
            requests[i],
            i,
        ),
    )


def _starts(profile: str) -> list[int]:
    """The order the search tries a profile's starts in. Profiles of half
    the GPU or more go low; smaller ones go high, which keeps the low
    positions clear for the profiles that can start nowhere else. The search
    is exhaustive either way; the order only decides which fitting layout is
    found first."""
    starts = sorted(PLACEMENTS[profile])
    if PROFILES[profile]["mem"] * 2 >= MEMORY_SLICES:
        return starts
    return starts[::-1]


def plan(requests: list[str]) -> list[Placement] | None:
    """A layout that holds every request, in request order, or ``None`` when
    no arrangement of this mix fits. Exact: a depth-first search over every
    listed start of every request, largest profile first."""
    if len(requests) > MAX_INSTANCES or any(p not in PROFILES for p in requests):
        return None
    order = _search_order(requests)
    chosen: dict[int, int] = {}

    def place(depth: int) -> bool:
        if depth == len(order):
            return True
        index = order[depth]
        profile = requests[index]
        so_far = [(requests[i], chosen[i]) for i in order[:depth]]
        for start in _starts(profile):
            if fits([*so_far, (profile, start)]):
                chosen[index] = start
                if place(depth + 1):
                    return True
                del chosen[index]
        return False

    if not place(0):
        return None
    return [(requests[i], chosen[i]) for i in range(len(requests))]


def why_not(requests: list[str]) -> str | None:
    """Why no arrangement of ``requests`` fits; ``None`` when one does."""
    if any(p not in PROFILES for p in requests):
        return UNKNOWN
    if plan(requests) is not None:
        return None
    if sum(PROFILES[p]["mem"] for p in requests) > MEMORY_SLICES:
        return MEMORY
    if sum(PROFILES[p]["sm"] for p in requests) > SM_SLICES:
        return SM
    if not shown_supported(requests):
        return UNSUPPORTED
    return PLACEMENT


def stranded(layout: list[Placement]) -> dict:
    """What is left after ``layout``: the free slices, the profiles that can
    still be created, and the ones that cannot with the reason for each.
    ``blocked_by_placement`` is the stranding itself: profiles whose slices
    are free and which are still refused."""
    free_mem, free_sm = free_slices(layout)
    creatable: list[str] = []
    refused: list[dict] = []
    for profile in PROFILES:
        reason = refusal(layout, profile)
        if reason is None:
            creatable.append(profile)
        else:
            refused.append({"profile": profile, "reason": reason})
    return {
        "free_memory_slices": len(free_mem),
        "free_memory_positions": free_mem,
        "free_sm_slices": free_sm,
        "creatable": creatable,
        "refused": refused,
        "blocked_by_placement": [
            r["profile"] for r in refused if r["reason"] == PLACEMENT
        ],
    }

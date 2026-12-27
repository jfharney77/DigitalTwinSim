"""What a canary group can and cannot catch (TI-051). Pure.

A canary of ``n`` servers drawn from a fleet of ``N``, of which ``K`` carry a
defect, catches a bad package only if two things both happen:

* **it contains an affected server**, the hypergeometric
  ``1 - C(N-K, n) / C(N, n)``;
* **the fault shows before the soak ends**, ``1 - exp(-soak / mean)`` for a
  time to show with mean ``mean`` days (``mean = 0``: it shows at once).

Detection is the product. That treats the affected servers inside the canary as
one trial, showing the fault together or not at all. If each showed on its own
clock, ``m`` of them would give ``m`` chances; that figure,
``sum_m P(m) (1 - (1 - s)^m)``, is served beside it and is never the lower one.

If the defect follows a hardware variant and the variants are known, one server
of each variant is certain to include it. A random canary of the same size is
not. Here the ``K`` affected servers are one variant and the rest are split
evenly over the others.

There is no Dell figure for defect rates or for the time a fault takes to show:
the fleet, the affected count and both times are the reader's. The one dated
example is Dell KB 000412381 (catalog 26.01.05, read 2026-12-12), where servers
restarted right after the update job finished, a fault that shows at once.

https://www.dell.com/support/kbdoc/en-bb/000412381/urgent-openmanage-enterprise-latest-update-catalog-carries-unsupported-firmware-that-can-cause-unintentional-server-restart?lang=en
"""

from __future__ import annotations

import math

from .leveling import L
from .models import Canary, CanaryCell, CanarySize, CanaryVariants

#: The reader's inputs; these defaults are illustrative.
FLEET = 48
AFFECTED = 3
SIZE = 2
SOAK_DAYS = 1.0
MEAN_DAYS_TO_SHOW = 7.0
VARIANTS = 3
DRAW = 1

TABLE_SIZES = (2, 4, 8, 14)


def contains_probability(fleet: int, affected: int, size: int) -> float:
    """Chance a random canary holds at least one affected server."""
    return 1.0 - math.comb(fleet - affected, size) / math.comb(fleet, size)


def shows_probability(soak_days: float, mean_days_to_show: float) -> float:
    """Chance the fault has shown by the end of the soak."""
    if mean_days_to_show <= 0:
        return 1.0
    return -math.expm1(-soak_days / mean_days_to_show)


def _held(fleet: int, affected: int, size: int) -> list[tuple[int, float]]:
    """(m, P(the canary holds exactly m affected servers))."""
    total = math.comb(fleet, size)
    return [
        (m, math.comb(affected, m) * math.comb(fleet - affected, size - m) / total)
        for m in range(min(affected, size) + 1)
    ]


def independent_detection(fleet: int, affected: int, size: int, shows: float) -> float:
    """The same chance if each affected server showed on its own clock."""
    return sum(p * (1.0 - (1.0 - shows) ** m) for m, p in _held(fleet, affected, size))


def affected_exposed_if_missed(fleet: int, affected: int, size: int, shows: float) -> float:
    """Expected affected servers still to receive the package, given a miss."""
    weights = [(m, p * (1.0 if m == 0 else 1.0 - shows)) for m, p in _held(fleet, affected, size)]
    missed = sum(w for _, w in weights)
    if missed <= 0:
        return 0.0
    return sum(w * (affected - m) for m, w in weights) / missed


def _shuffled(count: int, seed: int) -> list[int]:
    """A repeatable example draw (xorshift32 and Fisher-Yates)."""
    x = (seed * 2654435761 + 51) & 0xFFFFFFFF or 1
    order = list(range(count))
    for i in range(count - 1, 0, -1):
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        order[i], order[x % (i + 1)] = order[x % (i + 1)], order[i]
    return order


def example_cells(fleet: int, affected: int, size: int, variants: int, draw: int) -> list[CanaryCell]:
    """One placement of the affected servers and one canary of each kind.

    Variant 0 is the affected one. ``variant`` and ``in_variant_canary`` are
    left empty when the fleet is too small to hold that many variants."""
    order = _shuffled(fleet, draw)
    hit = set(order[:affected])
    canary = set(_shuffled(fleet, draw + 7919)[:size])
    variant: dict[int, int] = {}
    one_each: set[int] = set()
    if fleet - affected >= variants - 1:
        variant = {i: 0 for i in hit}
        for k, i in enumerate(order[affected:]):
            variant[i] = 1 + k % (variants - 1)
        for v in range(variants):
            one_each.add(min(i for i, of in variant.items() if of == v))
    return [
        CanaryCell(
            affected=i in hit,
            in_canary=i in canary,
            variant=variant.get(i),
            in_variant_canary=i in one_each,
        )
        for i in range(fleet)
    ]


PLACEMENT = L(
    standard=(
        "The affected servers are placed at random here, which is rarely true: "
        "a bad package usually follows a model, a part revision or a "
        "configuration. The fleet, the affected count and the time to show are "
        "yours to set; this twin has no Dell figure for any of them."
    ),
    novice=(
        "This sum scatters the servers that have the problem at random over the "
        "fleet. Real problems are rarely scattered like that. They usually "
        "follow one model of server, one version of a part, or one way of "
        "setting a server up. How many servers there are, how many have the "
        "problem and how long it takes to appear are numbers you choose. Dell "
        "does not publish them."
    ),
    plain=(
        "Here the servers with the problem are picked at random. In real fleets "
        "a bad update tends to hit one model or one kind of part. All three "
        "inputs are your own guesses, not Dell figures."
    ),
    technical=(
        "Affected servers are placed uniformly at random, seldom true of real "
        "defects. N, K and mean time to show are reader inputs; none is a Dell "
        "figure."
    ),
    expert="Uniform placement assumed. N, K, mean: your inputs, no Dell data.",
)

SOAK = L(
    standard=(
        "An inventory confirms versions, not that a server still behaves. The "
        "soak is the time somebody watches the canary before the fleet follows; "
        "a fault that takes weeks to show passes a one-hour check almost always."
    ),
    novice=(
        "Checking the list of installed versions only shows that the update "
        "went on. It does not show that the server still works properly. The "
        "soak is how long somebody keeps watching the first few servers before "
        "updating the rest. A problem that takes weeks to appear will almost "
        "never appear during a check that lasts one hour."
    ),
    plain=(
        "A version check shows the update installed, not that the server is "
        "healthy. The soak is how long you watch before going on. Slow faults "
        "slip past short soaks."
    ),
    technical=(
        "Inventory verifies versions only. Detection needs observation over the "
        "soak; with mean time to show well above it, P(shows) is about soak/mean."
    ),
    expert="Inventory is not a health check. P(shows) = 1 - exp(-soak/mean).",
)

TIMING = L(
    standard=(
        "Detection treats the affected servers inside the canary as showing the "
        "fault together. If each showed on its own clock, two of them would give "
        "two chances; that figure is shown beside it."
    ),
    novice=(
        "If the first few servers include two that have the problem, the main "
        "figure assumes both show it at the same moment, so they count as one "
        "chance to notice. If instead each could show it at its own time, there "
        "would be two chances. The second figure counts it that way."
    ),
    plain=(
        "The main figure counts several affected canary servers as one chance "
        "to notice. The second counts each separately."
    ),
    technical=(
        "Headline: P(contains) x P(shows), affected canary members perfectly "
        "correlated. Second figure: independent times to show."
    ),
    expert="Headline assumes correlated onset; second figure independent.",
)

PROCEDURE = L(
    standard=(
        "A canary also rehearses the procedure: the job, the window and the way "
        "back. None of that benefit is in this number."
    ),
    novice=(
        "Updating a few servers first is also a practice run. The team finds out "
        "whether the update job works, whether the time set aside is long enough "
        "and how to undo the change. Those are real benefits, and the chance "
        "shown here does not count any of them."
    ),
    plain=(
        "A canary is also a practice run of the update steps. This number does "
        "not count that."
    ),
    technical="The figure excludes the canary's value as a rehearsal of job, window and rollback.",
    expert="Excludes procedural rehearsal value.",
)

VARIANT_NOTE = L(
    standard=(
        "If the fault follows a hardware variant, and you know the variants, one "
        "server of each is certain to include it, which a random canary of the "
        "same size is not. The fault still has to show within the soak."
    ),
    novice=(
        "Sometimes a problem belongs to one kind of server, for example those "
        "with a particular part. If you know which kinds you own, update one "
        "server of each kind first. One of them is then sure to be the kind with "
        "the problem. Picking the same number of servers at random can easily "
        "miss that kind. You still have to watch long enough for the problem to "
        "appear."
    ),
    plain=(
        "When a fault belongs to one kind of hardware, trying one of each kind "
        "is sure to include it. A random pick of the same size may not. Watching "
        "long enough still matters."
    ),
    technical=(
        "Variant-bound defect, known strata: one per variant gives P(contains) "
        "= 1, at or above any random canary of that size. P(shows) is unchanged."
    ),
    expert="Stratified, variant-bound defect: P(contains) = 1; P(shows) unchanged.",
)

IMMEDIATE_EXAMPLE = L(
    standard=(
        "A fault that shows at once does happen. Dell KB 000412381 records "
        "catalog 26.01.05 of January 2026 restarting servers right after the "
        "update job finished. Set the mean to 0 for that case: the soak then "
        "stops mattering, and the canary still has to hold an affected server."
    ),
    novice=(
        "Some problems appear straight away. In January 2026 one of Dell's "
        "update lists made servers restart as soon as the update job ended, and "
        "Dell wrote it up in a support article numbered 000412381. Set the time "
        "to show to zero to see that case. Waiting longer then makes no "
        "difference, but the first few servers still have to include one that "
        "has the problem."
    ),
    plain=(
        "Some faults show at once, like the January 2026 catalog that restarted "
        "servers (Dell KB 000412381). Set the mean to 0 for that."
    ),
    technical=(
        "Immediate-onset example: KB 000412381, catalog 26.01.05, restart on "
        "job completion. Mean 0 reduces detection to P(contains)."
    ),
    expert="Mean 0: KB 000412381 case; detection = P(contains).",
)


def build(
    *,
    fleet: int = FLEET,
    affected: int = AFFECTED,
    size: int = SIZE,
    soak_days: float = SOAK_DAYS,
    mean_days_to_show: float = MEAN_DAYS_TO_SHOW,
    variants: int = VARIANTS,
    draw: int = DRAW,
) -> Canary:
    if not (1 <= affected <= fleet and 1 <= size <= fleet and variants >= 2):
        raise ValueError("affected and size must lie between 1 and the fleet; variants from 2")
    shows = shows_probability(soak_days, mean_days_to_show)
    contains = contains_probability(fleet, affected, size)
    by_variant = None
    if fleet - affected >= variants - 1:
        same = contains_probability(fleet, affected, variants)
        by_variant = CanaryVariants(
            variants=variants,
            random_contains=same,
            random_detection=same * shows,
            stratified_contains=1.0,
            stratified_detection=shows,
        )
    return Canary(
        fleet=fleet,
        affected=affected,
        size=size,
        soak_days=soak_days,
        mean_days_to_show=mean_days_to_show,
        contains=contains,
        shows=shows,
        detection=contains * shows,
        detection_independent=independent_detection(fleet, affected, size, shows),
        servers_after_canary=fleet - size,
        affected_exposed_if_missed=affected_exposed_if_missed(fleet, affected, size, shows),
        days_added=soak_days,
        table=[
            CanarySize(
                size=n,
                contains=contains_probability(fleet, affected, n),
                detection=contains_probability(fleet, affected, n) * shows,
            )
            for n in sorted({s for s in TABLE_SIZES if s <= fleet} | {size})
        ],
        by_variant=by_variant,
        cells=example_cells(fleet, affected, size, variants, draw),
        placement_note=PLACEMENT,
        soak_note=SOAK,
        timing_note=TIMING,
        procedure_note=PROCEDURE,
        variant_note=VARIANT_NOTE,
        example_note=IMMEDIATE_EXAMPLE,
    )
